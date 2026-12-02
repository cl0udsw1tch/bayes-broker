"""End-of-day option chains from the options-dataset-hist Parquet files.

A plain-function data vendor: ``feed`` streams ``ChainSnapshot``s out of Parquet
with DuckDB, with no vendor API involved. The files mirror a public dataset (SPY
and IWM 2008 to 2025, QQQ 2011 to 2025; github.com/anahatsingh-ui/options-dataset-hist)
and are laid out under ``root`` (an ``s3://`` URI or a local directory) as::

    {root}/{ticker}/options_{year}.parquet
    {root}/{ticker}/underlying_prices.parquet

One row per contract per trading day, snapshotted at the 4:00 PM ET close, with
bid/ask, IV and greeks. IV and greeks are the dataset's raw values and include
outliers (e.g. IV above 300% on deep in-the-money contracts).
"""

import asyncio
from collections.abc import AsyncIterator, Callable, Sequence
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, date, datetime, time, timedelta
from functools import partial
from typing import Final, NamedTuple
from zoneinfo import ZoneInfo

from duckdb import DuckDBPyConnection

from bayes_broker.algorithms.market import (
    Greeks,
    OptionChain,
    OptionContract,
    OptionQuote,
    OptionRight,
)

from .types import ChainRequest, ChainSnapshot, Coverage

NAME: Final = "Options dataset (daily)"

# What has been uploaded to storage so far, not the whole dataset. Widen this as
# more tickers and years are loaded.
COVERAGE: Final = Coverage(
    underlyings=frozenset({"SPY"}),
    start=date(2024, 1, 2),
    end=date(2025, 12, 12),
    interval=timedelta(days=1),
    quotes=True,
    greeks=True,
)

_NEW_YORK: Final = ZoneInfo("America/New_York")
_CLOSE: Final = time(16)
_BATCH_ROWS: Final = 20_000
# A coarse filter so far-away strikes never leave DuckDB. The engine applies the
# algorithm's exact strike window afterwards.
_STRIKE_BAND: Final = 0.25

# Dates are stored as ISO strings, so the date range compares lexicographically.
# Strikes are compared with the unadjusted close: they're quoted in unadjusted dollars.
# The inner join on underlying prices also drops snapshots the dataset carries for
# market holidays (e.g. 2024-01-15, MLK Day), which have no underlying close.
_QUERY: Final = """
    SELECT o.date, o.expiration, o.strike, o.type, o.bid, o.ask,
           o.implied_volatility, o.delta, o.gamma, o.theta, o.vega, u.close
    FROM read_parquet($files) AS o
    JOIN read_parquet($underlying) AS u ON u.date = o.date
    WHERE o.date BETWEEN $start AND $end
      AND date_diff('day', CAST(o.date AS DATE), CAST(o.expiration AS DATE))
          BETWEEN $min_dte AND $max_dte
      AND o.strike BETWEEN u.close * (1 - $band) AND u.close * (1 + $band)
      AND o.ask > 0
    ORDER BY o.date, o.expiration, o.strike, o.type
"""


class _Row(NamedTuple):
    date: str
    expiration: str
    strike: float
    right: str
    bid: float
    ask: float
    implied_volatility: float | None
    delta: float | None
    gamma: float | None
    theta: float | None
    vega: float | None
    underlying_price: float


async def feed(
    connect: Callable[[], DuckDBPyConnection], root: str, request: ChainRequest
) -> AsyncIterator[ChainSnapshot]:
    ticker = request.underlying.lower()
    parameters = {
        "files": [
            f"{root}/{ticker}/options_{year}.parquet"
            for year in range(request.start.year, request.end.year + 1)
        ],
        "underlying": f"{root}/{ticker}/underlying_prices.parquet",
        "start": request.start.isoformat(),
        "end": request.end.isoformat(),
        "min_dte": request.min_dte,
        "max_dte": request.max_dte,
        "band": _STRIKE_BAND,
    }
    loop = asyncio.get_running_loop()
    # DuckDB connections aren't thread-safe, so every call is pinned to one thread.
    with ThreadPoolExecutor(max_workers=1, thread_name_prefix="options-dataset") as worker:
        connection = await loop.run_in_executor(worker, connect)
        try:
            await loop.run_in_executor(worker, partial(connection.execute, _QUERY, parameters))
            day: list[_Row] = []
            while batch := await loop.run_in_executor(worker, connection.fetchmany, _BATCH_ROWS):
                for raw in batch:
                    row = _Row(*raw)
                    if day and row.date != day[0].date:
                        yield _snapshot(request.underlying, day)
                        day = []
                    day.append(row)
            if day:
                yield _snapshot(request.underlying, day)
        finally:
            await loop.run_in_executor(worker, connection.close)


def _snapshot(underlying: str, rows: Sequence[_Row]) -> ChainSnapshot:
    close = datetime.combine(date.fromisoformat(rows[0].date), _CLOSE, _NEW_YORK)
    chain = OptionChain(
        underlying, rows[0].underlying_price, tuple(_quote(underlying, row) for row in rows)
    )
    return ChainSnapshot(close.astimezone(UTC), chain)


def _quote(underlying: str, row: _Row) -> OptionQuote:
    contract = OptionContract(
        underlying, date.fromisoformat(row.expiration), row.strike, OptionRight(row.right)
    )
    greeks = (
        Greeks(row.delta, row.gamma, row.theta, row.vega)
        if row.delta is not None
        and row.gamma is not None
        and row.theta is not None
        and row.vega is not None
        else None
    )
    return OptionQuote(contract, row.bid, row.ask, row.implied_volatility, greeks)

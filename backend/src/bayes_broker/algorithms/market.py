"""Option market value types shared by every algorithm and execution engine.

The ``algorithms`` package is uploaded verbatim into vendor runtimes such as
QuantConnect's cloud, so it must stay standard-library only and run on
Python 3.11.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from enum import StrEnum


class OptionRight(StrEnum):
    CALL = "call"
    PUT = "put"


@dataclass(frozen=True, slots=True)
class OptionContract:
    underlying: str
    expiry: date
    strike: float
    right: OptionRight


@dataclass(frozen=True, slots=True)
class Greeks:
    delta: float
    gamma: float
    theta: float
    vega: float


@dataclass(frozen=True, slots=True)
class OptionQuote:
    contract: OptionContract
    bid: float
    ask: float
    implied_volatility: float | None = None
    greeks: Greeks | None = None

    @property
    def mid(self) -> float:
        return (self.bid + self.ask) / 2


@dataclass(frozen=True, slots=True)
class OptionChain:
    """Snapshot of one underlying's listed options at a point in time."""

    underlying: str
    underlying_price: float
    quotes: tuple[OptionQuote, ...]

    def quote(self, contract: OptionContract) -> OptionQuote | None:
        return next((q for q in self.quotes if q.contract == contract), None)

    def expiries(self) -> list[date]:
        return sorted({q.contract.expiry for q in self.quotes})

    def nearest_expiry(self, today: date, target_dte: int) -> date | None:
        return min(
            self.expiries(),
            key=lambda expiry: abs((expiry - today).days - target_dte),
            default=None,
        )

    def side(self, expiry: date, right: OptionRight) -> list[OptionQuote]:
        """Quotes for one expiry and right, ordered by strike."""
        return sorted(
            (q for q in self.quotes if q.contract.expiry == expiry and q.contract.right is right),
            key=lambda q: q.contract.strike,
        )

    def closest_to_delta(
        self, expiry: date, right: OptionRight, target: float
    ) -> OptionQuote | None:
        """Quote whose absolute delta is nearest ``target`` (e.g. 0.16 for a 16-delta leg)."""
        candidates = [(q, q.greeks.delta) for q in self.side(expiry, right) if q.greeks is not None]
        best = min(candidates, key=lambda pair: abs(abs(pair[1]) - target), default=None)
        return None if best is None else best[0]

    def offset_strike(self, quote: OptionQuote, points: float) -> OptionQuote | None:
        """Quote on the same expiry and right whose strike is nearest ``points`` away."""
        target = quote.contract.strike + points
        others = [
            q
            for q in self.side(quote.contract.expiry, quote.contract.right)
            if q.contract != quote.contract
        ]
        return min(others, key=lambda q: abs(q.contract.strike - target), default=None)

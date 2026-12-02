from typing import override

from .errors import VendorNotImplementedError
from .ports import BacktestEngine, MarketDataProvider
from .types import BacktestProgress, BacktestResult, BacktestSpec, EngineHandle


class LocalBacktestEngine(BacktestEngine):
    """In-house backtester that replays option chains from any ``MarketDataProvider``.

    This is how data-only vendors (ThetaData, Databento, ...) become usable for
    backtests: they supply the data, this engine supplies the execution. Not built yet.
    """

    def __init__(self, market_data: MarketDataProvider) -> None:
        self._market_data = market_data

    @override
    async def submit(self, spec: BacktestSpec) -> EngineHandle:
        raise VendorNotImplementedError("The local engine", "backtesting")

    @override
    async def progress(self, handle: EngineHandle) -> BacktestProgress:
        raise VendorNotImplementedError("The local engine", "backtesting")

    @override
    async def result(self, handle: EngineHandle) -> BacktestResult:
        raise VendorNotImplementedError("The local engine", "backtesting")

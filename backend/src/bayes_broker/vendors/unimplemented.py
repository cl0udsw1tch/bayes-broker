from typing import override

from .errors import VendorNotImplementedError
from .ports import BacktestEngine
from .types import BacktestProgress, BacktestResult, BacktestSpec, EngineHandle


class UnimplementedBacktestEngine(BacktestEngine):
    """Stands in for a data vendor whose feed isn't built yet.

    Once built, the vendor becomes a ``MarketData`` source (coverage plus a feed
    function) and the catalog runs it through ``engine.LocalBacktestEngine``.
    """

    def __init__(self, vendor_name: str) -> None:
        self._vendor_name = vendor_name

    @override
    def validate(self, spec: BacktestSpec) -> None:
        raise VendorNotImplementedError(self._vendor_name, "backtest data")

    @override
    async def submit(self, spec: BacktestSpec) -> EngineHandle:
        raise VendorNotImplementedError(self._vendor_name, "backtest data")

    @override
    async def progress(self, handle: EngineHandle) -> BacktestProgress:
        raise VendorNotImplementedError(self._vendor_name, "backtest data")

    @override
    async def result(self, handle: EngineHandle) -> BacktestResult:
        raise VendorNotImplementedError(self._vendor_name, "backtest data")

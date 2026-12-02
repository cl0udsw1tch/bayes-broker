"""Brokers with paper-trading environments. All stubs for now; each graduates to its
own package (like ``quantconnect``) when implemented."""

from typing import ClassVar, override

from .errors import VendorNotImplementedError
from .ports import PaperTradingEngine
from .types import DeploymentProgress, EngineHandle, PaperTradingSpec


class _UnimplementedPaperTrading(PaperTradingEngine):
    vendor_name: ClassVar[str]

    @override
    async def deploy(self, spec: PaperTradingSpec) -> EngineHandle:
        raise VendorNotImplementedError(self.vendor_name, "paper trading")

    @override
    async def status(self, handle: EngineHandle) -> DeploymentProgress:
        raise VendorNotImplementedError(self.vendor_name, "paper trading")

    @override
    async def stop(self, handle: EngineHandle) -> None:
        raise VendorNotImplementedError(self.vendor_name, "paper trading")


class AlpacaPaperTrading(_UnimplementedPaperTrading):
    vendor_name = "Alpaca"


class InteractiveBrokersPaperTrading(_UnimplementedPaperTrading):
    vendor_name = "Interactive Brokers"


class TradierPaperTrading(_UnimplementedPaperTrading):
    vendor_name = "Tradier"


class TastytradePaperTrading(_UnimplementedPaperTrading):
    vendor_name = "tastytrade"


class QuantConnectPaperTrading(_UnimplementedPaperTrading):
    # Needs QuantConnect's paid Researcher tier plus a live node; the live
    # deployment API hasn't been verified yet.
    vendor_name = "QuantConnect"

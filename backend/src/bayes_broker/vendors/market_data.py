"""Historical options data vendors. All stubs for now; each graduates to its own
package (like ``quantconnect``) when implemented."""

from collections.abc import AsyncIterator
from datetime import datetime, timedelta
from typing import ClassVar, override

from .errors import VendorNotImplementedError
from .ports import MarketDataProvider
from .types import ChainSnapshot


class _UnimplementedMarketData(MarketDataProvider):
    vendor_name: ClassVar[str]

    @override
    def chain_history(
        self, underlying: str, start: datetime, end: datetime, interval: timedelta
    ) -> AsyncIterator[ChainSnapshot]:
        raise VendorNotImplementedError(self.vendor_name, "market data")


class ThetaDataProvider(_UnimplementedMarketData):
    vendor_name = "ThetaData"


class DatabentoProvider(_UnimplementedMarketData):
    vendor_name = "Databento"


class MassiveProvider(_UnimplementedMarketData):
    vendor_name = "Massive"


class OratsProvider(_UnimplementedMarketData):
    vendor_name = "ORATS"


class AlphaVantageProvider(_UnimplementedMarketData):
    vendor_name = "Alpha Vantage"


class DoltHubProvider(_UnimplementedMarketData):
    vendor_name = "DoltHub"


class CuteMarketsProvider(_UnimplementedMarketData):
    vendor_name = "CuteMarkets"

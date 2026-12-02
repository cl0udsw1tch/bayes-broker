"""The single entry point for choosing a vendor.

Services ask the catalog for a capability by vendor id and get back a port
(``BacktestEngine``, ``PaperTradingEngine``); no other module imports a concrete
vendor class.
"""

from collections.abc import Mapping, Sequence
from contextlib import AsyncExitStack
from dataclasses import dataclass
from enum import StrEnum
from functools import partial
from types import MappingProxyType, TracebackType
from typing import Final, Self, assert_never

from bayes_broker.engine import LocalBacktestEngine
from bayes_broker.settings import Settings

from . import options_dataset_hist
from .aws import parquet
from .brokers import (
    AlpacaPaperTrading,
    InteractiveBrokersPaperTrading,
    QuantConnectPaperTrading,
    TastytradePaperTrading,
    TradierPaperTrading,
)
from .errors import VendorConfigurationError
from .ports import BacktestEngine, MarketData, PaperTradingEngine
from .quantconnect.backtest_engine import QuantConnectBacktestEngine
from .quantconnect.client import QuantConnectClient
from .unimplemented import UnimplementedBacktestEngine


class BacktestVendor(StrEnum):
    """Where a backtest's market data comes from. QuantConnect also executes the
    backtest in its own cloud; the others are data feeds for ``engine.LocalBacktestEngine``."""

    QUANTCONNECT = "quantconnect"
    THETADATA = "thetadata"
    DATABENTO = "databento"
    MASSIVE = "massive"
    ORATS = "orats"
    ALPHA_VANTAGE = "alpha_vantage"
    DOLTHUB = "dolthub"
    CUTEMARKETS = "cutemarkets"
    OPTIONS_DATASET_HIST = "options_dataset_hist"


class PaperTradingVendor(StrEnum):
    QUANTCONNECT = "quantconnect"
    ALPACA = "alpaca"
    INTERACTIVE_BROKERS = "interactive_brokers"
    TRADIER = "tradier"
    TASTYTRADE = "tastytrade"


@dataclass(frozen=True, slots=True)
class VendorInfo[V: StrEnum]:
    id: V
    name: str
    implemented: bool


def _index[V: StrEnum](*infos: VendorInfo[V]) -> Mapping[V, VendorInfo[V]]:
    return MappingProxyType({info.id: info for info in infos})


BACKTEST_VENDORS: Final = _index(
    VendorInfo(BacktestVendor.QUANTCONNECT, "QuantConnect", implemented=True),
    VendorInfo(BacktestVendor.THETADATA, "ThetaData", implemented=False),
    VendorInfo(BacktestVendor.DATABENTO, "Databento", implemented=False),
    VendorInfo(BacktestVendor.MASSIVE, "Massive", implemented=False),
    VendorInfo(BacktestVendor.ORATS, "ORATS", implemented=False),
    VendorInfo(BacktestVendor.ALPHA_VANTAGE, "Alpha Vantage", implemented=False),
    VendorInfo(BacktestVendor.DOLTHUB, "DoltHub", implemented=False),
    VendorInfo(BacktestVendor.CUTEMARKETS, "CuteMarkets", implemented=False),
    VendorInfo(BacktestVendor.OPTIONS_DATASET_HIST, options_dataset_hist.NAME, implemented=True),
)

PAPER_TRADING_VENDORS: Final = _index(
    VendorInfo(PaperTradingVendor.QUANTCONNECT, "QuantConnect", implemented=False),
    VendorInfo(PaperTradingVendor.ALPACA, "Alpaca", implemented=False),
    VendorInfo(PaperTradingVendor.INTERACTIVE_BROKERS, "Interactive Brokers", implemented=False),
    VendorInfo(PaperTradingVendor.TRADIER, "Tradier", implemented=False),
    VendorInfo(PaperTradingVendor.TASTYTRADE, "tastytrade", implemented=False),
)


class VendorCatalog:
    """Builds and caches vendor engines, and owns their network resources.

    Use as an async context manager so HTTP clients are closed on shutdown.
    Engines are cached because some hold per-process state (e.g. QuantConnect's
    per-project upload locks) that must be shared across requests.
    """

    def __init__(self, settings: Settings) -> None:
        self._settings = settings
        self._resources = AsyncExitStack()
        self._quantconnect_client: QuantConnectClient | None = None
        self._backtest_engines: dict[BacktestVendor, BacktestEngine] = {}
        self._paper_trading_engines: dict[PaperTradingVendor, PaperTradingEngine] = {}

    async def __aenter__(self) -> Self:
        return self

    async def __aexit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        traceback: TracebackType | None,
    ) -> None:
        await self._resources.aclose()

    def backtest_vendors(self) -> Sequence[VendorInfo[BacktestVendor]]:
        return tuple(BACKTEST_VENDORS.values())

    def paper_trading_vendors(self) -> Sequence[VendorInfo[PaperTradingVendor]]:
        return tuple(PAPER_TRADING_VENDORS.values())

    def backtest_vendor(self, vendor: BacktestVendor) -> VendorInfo[BacktestVendor]:
        return BACKTEST_VENDORS[vendor]

    def paper_trading_vendor(self, vendor: PaperTradingVendor) -> VendorInfo[PaperTradingVendor]:
        return PAPER_TRADING_VENDORS[vendor]

    def backtest_engine(self, vendor: BacktestVendor) -> BacktestEngine:
        if vendor not in self._backtest_engines:
            self._backtest_engines[vendor] = self._build_backtest_engine(vendor)
        return self._backtest_engines[vendor]

    def paper_trading_engine(self, vendor: PaperTradingVendor) -> PaperTradingEngine:
        if vendor not in self._paper_trading_engines:
            self._paper_trading_engines[vendor] = self._build_paper_trading_engine(vendor)
        return self._paper_trading_engines[vendor]

    def _build_backtest_engine(self, vendor: BacktestVendor) -> BacktestEngine:
        match vendor:
            case BacktestVendor.QUANTCONNECT:
                return QuantConnectBacktestEngine(self._quantconnect())
            case BacktestVendor.OPTIONS_DATASET_HIST:
                return LocalBacktestEngine(self._options_dataset())
            case (
                BacktestVendor.THETADATA
                | BacktestVendor.DATABENTO
                | BacktestVendor.MASSIVE
                | BacktestVendor.ORATS
                | BacktestVendor.ALPHA_VANTAGE
                | BacktestVendor.DOLTHUB
                | BacktestVendor.CUTEMARKETS
            ):
                return UnimplementedBacktestEngine(BACKTEST_VENDORS[vendor].name)
            case _:
                assert_never(vendor)

    def _build_paper_trading_engine(self, vendor: PaperTradingVendor) -> PaperTradingEngine:
        match vendor:
            case PaperTradingVendor.QUANTCONNECT:
                return QuantConnectPaperTrading()
            case PaperTradingVendor.ALPACA:
                return AlpacaPaperTrading()
            case PaperTradingVendor.INTERACTIVE_BROKERS:
                return InteractiveBrokersPaperTrading()
            case PaperTradingVendor.TRADIER:
                return TradierPaperTrading()
            case PaperTradingVendor.TASTYTRADE:
                return TastytradePaperTrading()
            case _:
                assert_never(vendor)

    def _options_dataset(self) -> MarketData:
        root = self._settings.market_data_uri
        if root.startswith("s3://") and self._settings.aws is None:
            raise VendorConfigurationError(
                "Market data is on S3 but AWS credentials are not set (AWS__* in backend/.env)"
            )
        return MarketData(
            name=options_dataset_hist.NAME,
            coverage=options_dataset_hist.COVERAGE,
            feed=partial(
                options_dataset_hist.feed,
                partial(parquet.connect, self._settings.aws),
                f"{root}/options-dataset-hist",
            ),
        )

    def _quantconnect(self) -> QuantConnectClient:
        if self._quantconnect_client is None:
            settings = self._settings.quantconnect
            if settings is None:
                raise VendorConfigurationError(
                    "QuantConnect credentials are not set "
                    "(QUANTCONNECT__USER_ID and QUANTCONNECT__API_TOKEN)"
                )
            client = QuantConnectClient(settings)
            self._resources.push_async_callback(client.aclose)
            self._quantconnect_client = client
        return self._quantconnect_client

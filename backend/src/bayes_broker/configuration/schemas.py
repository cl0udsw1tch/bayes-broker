from datetime import datetime

from pydantic import BaseModel, ConfigDict, PositiveInt

from bayes_broker.users.models import UserId
from bayes_broker.vendors.catalog import BacktestVendor, PaperTradingVendor


class ConfigurationRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    backtest_vendor: BacktestVendor
    paper_trading_vendor: PaperTradingVendor | None
    default_initial_cash: int
    updated_at: datetime
    updated_by_id: UserId | None


class ConfigurationWrite(BaseModel):
    """Full replacement of the configuration (PUT semantics)."""

    model_config = ConfigDict(extra="forbid")

    backtest_vendor: BacktestVendor
    paper_trading_vendor: PaperTradingVendor | None
    default_initial_cash: PositiveInt


class VendorRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    name: str
    implemented: bool


class VendorOptionsRead(BaseModel):
    backtest: list[VendorRead]
    paper_trading: list[VendorRead]

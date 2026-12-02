from enum import StrEnum

from bayes_broker.db.unit_of_work import UnitOfWorkFactory
from bayes_broker.users.models import UserId
from bayes_broker.vendors.catalog import VendorCatalog, VendorInfo

from .errors import VendorUnavailableError
from .models import AppConfiguration
from .schemas import ConfigurationWrite, VendorOptionsRead, VendorRead


class ConfigurationService:
    def __init__(self, unit_of_work: UnitOfWorkFactory, vendors: VendorCatalog) -> None:
        self._unit_of_work = unit_of_work
        self._vendors = vendors

    async def get(self) -> AppConfiguration:
        async with self._unit_of_work() as uow:
            return await uow.configuration.get()

    async def replace(self, new: ConfigurationWrite, updated_by: UserId) -> AppConfiguration:
        _require_implemented(self._vendors.backtest_vendor(new.backtest_vendor))
        if new.paper_trading_vendor is not None:
            _require_implemented(self._vendors.paper_trading_vendor(new.paper_trading_vendor))
        async with self._unit_of_work() as uow:
            configuration = await uow.configuration.get()
            configuration.backtest_vendor = new.backtest_vendor
            configuration.paper_trading_vendor = new.paper_trading_vendor
            configuration.default_initial_cash = new.default_initial_cash
            configuration.updated_by_id = updated_by
        return configuration

    def vendor_options(self) -> VendorOptionsRead:
        return VendorOptionsRead(
            backtest=[VendorRead.model_validate(v) for v in self._vendors.backtest_vendors()],
            paper_trading=[
                VendorRead.model_validate(v) for v in self._vendors.paper_trading_vendors()
            ],
        )


def _require_implemented[V: StrEnum](vendor: VendorInfo[V]) -> None:
    # Stubbed vendors are listed so the UI can show what's coming, but selecting
    # one would make every later run fail, so reject it up front.
    if not vendor.implemented:
        raise VendorUnavailableError(f"{vendor.name} is not available yet")

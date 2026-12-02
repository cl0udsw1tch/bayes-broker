from collections.abc import Callable
from contextlib import AbstractAsyncContextManager

from sqlalchemy.ext.asyncio import AsyncSession

from bayes_broker.backtesting.repository import BacktestRepository
from bayes_broker.configuration.repository import ConfigurationRepository
from bayes_broker.health.repository import HealthRepository
from bayes_broker.paper_trading.repository import PaperTradingRepository
from bayes_broker.users.repository import UserRepository


class UnitOfWork:
    """One database transaction and the repositories bound to it.

    Services reach the database only through these repositories, so every query
    lives in a ``repository.py``.
    """

    def __init__(self, session: AsyncSession) -> None:
        self.users = UserRepository(session)
        self.configuration = ConfigurationRepository(session)
        self.backtests = BacktestRepository(session)
        self.paper_trading = PaperTradingRepository(session)
        self.health = HealthRepository(session)


type UnitOfWorkFactory = Callable[[], AbstractAsyncContextManager[UnitOfWork]]

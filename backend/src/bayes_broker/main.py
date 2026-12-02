from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI

from bayes_broker.algorithm_catalog.router import router as algorithms_router
from bayes_broker.algorithm_catalog.service import AlgorithmCatalog
from bayes_broker.api.errors import register_exception_handlers
from bayes_broker.backtesting.router import router as backtesting_router
from bayes_broker.configuration.router import router as configuration_router
from bayes_broker.container import Container
from bayes_broker.db.database import Database
from bayes_broker.health.router import router as health_router
from bayes_broker.paper_trading.router import router as paper_trading_router
from bayes_broker.settings import Settings
from bayes_broker.users.router import router as users_router
from bayes_broker.vendors.catalog import VendorCatalog


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    settings = Settings()
    database = Database(str(settings.database_url))
    try:
        async with VendorCatalog(settings) as vendors:
            app.state.container = Container(settings, database, vendors, AlgorithmCatalog())
            yield
    finally:
        await database.dispose()


def create_app() -> FastAPI:
    app = FastAPI(title="Bayes Broker", lifespan=lifespan)
    register_exception_handlers(app)
    for router in (
        health_router,
        users_router,
        configuration_router,
        algorithms_router,
        backtesting_router,
        paper_trading_router,
    ):
        app.include_router(router)
    return app

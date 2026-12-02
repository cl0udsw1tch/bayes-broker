"""Capability interfaces vendors implement. Services depend on these, never on a vendor."""

from collections.abc import AsyncIterator
from datetime import datetime, timedelta
from typing import Protocol

from .types import (
    BacktestProgress,
    BacktestResult,
    BacktestSpec,
    ChainSnapshot,
    DeploymentProgress,
    EngineHandle,
    PaperTradingSpec,
)


class BacktestEngine(Protocol):
    """Runs an algorithm over historical data."""

    async def submit(self, spec: BacktestSpec) -> EngineHandle: ...

    async def progress(self, handle: EngineHandle) -> BacktestProgress: ...

    async def result(self, handle: EngineHandle) -> BacktestResult: ...


class PaperTradingEngine(Protocol):
    """Runs an algorithm live against simulated (paper) fills."""

    async def deploy(self, spec: PaperTradingSpec) -> EngineHandle: ...

    async def status(self, handle: EngineHandle) -> DeploymentProgress: ...

    async def stop(self, handle: EngineHandle) -> None: ...


class MarketDataProvider(Protocol):
    """Historical option chains, for engines that don't bundle their own data."""

    def chain_history(
        self, underlying: str, start: datetime, end: datetime, interval: timedelta
    ) -> AsyncIterator[ChainSnapshot]: ...

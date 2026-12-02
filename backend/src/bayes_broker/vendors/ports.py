"""Contracts between the app and vendors. Services depend on these, never on a vendor."""

from collections.abc import AsyncIterator, Callable
from dataclasses import dataclass
from typing import Protocol

from .types import (
    BacktestProgress,
    BacktestResult,
    BacktestSpec,
    ChainRequest,
    ChainSnapshot,
    Coverage,
    DeploymentProgress,
    EngineHandle,
    PaperTradingSpec,
)


class BacktestEngine(Protocol):
    """Runs an algorithm over historical data."""

    def validate(self, spec: BacktestSpec) -> None:
        """Raise ``CoverageError`` if this engine can't run ``spec``."""
        ...

    async def submit(self, spec: BacktestSpec) -> EngineHandle: ...

    async def progress(self, handle: EngineHandle) -> BacktestProgress: ...

    async def result(self, handle: EngineHandle) -> BacktestResult: ...


class PaperTradingEngine(Protocol):
    """Runs an algorithm live against simulated (paper) fills."""

    async def deploy(self, spec: PaperTradingSpec) -> EngineHandle: ...

    async def status(self, handle: EngineHandle) -> DeploymentProgress: ...

    async def stop(self, handle: EngineHandle) -> None: ...


type ChainFeed = Callable[[ChainRequest], AsyncIterator[ChainSnapshot]]
"""Streams chain snapshots in time order. Any async generator function fits, so a
data vendor can be a plain module function rather than a class."""


@dataclass(frozen=True, slots=True)
class MarketData:
    """A historical options data source: what it covers, and how to stream it."""

    name: str
    coverage: Coverage
    feed: ChainFeed

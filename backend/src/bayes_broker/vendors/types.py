"""Value types exchanged between services and vendor engines."""

from collections.abc import Mapping
from dataclasses import dataclass, field
from datetime import date, datetime
from enum import StrEnum
from typing import NewType

from bayes_broker.algorithms import AlgorithmParameters
from bayes_broker.algorithms.market import OptionChain

EngineHandle = NewType("EngineHandle", str)
"""Opaque identifier for a submitted run. Only the engine that issued it interprets it."""


class EngineStatus(StrEnum):
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"


class DeploymentStatus(StrEnum):
    RUNNING = "running"
    STOPPED = "stopped"
    FAILED = "failed"


@dataclass(frozen=True, slots=True, kw_only=True)
class BacktestSpec:
    name: str
    algorithm_key: str
    parameters: AlgorithmParameters
    start: date
    end: date
    initial_cash: int


@dataclass(frozen=True, slots=True)
class BacktestProgress:
    status: EngineStatus
    progress: float  # 0.0 to 1.0
    error: str | None = None


@dataclass(frozen=True, slots=True, kw_only=True)
class Statistics:
    """Headline metrics every engine must report, plus whatever else it offers."""

    total_return: float | None
    cagr: float | None
    sharpe_ratio: float | None
    sortino_ratio: float | None
    max_drawdown: float | None
    win_rate: float | None
    total_orders: int | None
    extra: Mapping[str, str] = field(default_factory=dict)


@dataclass(frozen=True, slots=True)
class EquityPoint:
    time: datetime
    equity: float


@dataclass(frozen=True, slots=True)
class Fill:
    time: datetime
    symbol: str
    quantity: float
    price: float


@dataclass(frozen=True, slots=True)
class BacktestResult:
    statistics: Statistics
    equity_curve: tuple[EquityPoint, ...]
    fills: tuple[Fill, ...]


@dataclass(frozen=True, slots=True, kw_only=True)
class PaperTradingSpec:
    name: str
    algorithm_key: str
    parameters: AlgorithmParameters
    initial_cash: int


@dataclass(frozen=True, slots=True)
class DeploymentProgress:
    status: DeploymentStatus
    error: str | None = None


@dataclass(frozen=True, slots=True)
class ChainSnapshot:
    time: datetime
    chain: OptionChain

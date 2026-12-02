from __future__ import annotations

import uuid
from datetime import UTC, date, datetime
from enum import StrEnum
from typing import NewType, Self, TypedDict

from sqlalchemy import CheckConstraint, Float, ForeignKey, String, Text, Uuid
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from bayes_broker.db.base import Base, TimestampMixin
from bayes_broker.db.types import JsonObject, enum_column
from bayes_broker.users.models import UserId
from bayes_broker.vendors.catalog import BacktestVendor
from bayes_broker.vendors.types import BacktestResult, EngineHandle

BacktestRunId = NewType("BacktestRunId", uuid.UUID)


class BacktestStatus(StrEnum):
    QUEUED = "queued"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"


class EquityPointJson(TypedDict):
    time: str
    equity: float


class FillJson(TypedDict):
    time: str
    symbol: str
    quantity: float
    price: float


class BacktestRun(TimestampMixin, Base):
    __tablename__ = "backtest_runs"
    __table_args__ = (
        CheckConstraint("end_date > start_date", name="date_range"),
        CheckConstraint("initial_cash > 0", name="positive_initial_cash"),
        CheckConstraint("progress >= 0 AND progress <= 1", name="progress_fraction"),
    )

    id: Mapped[BacktestRunId] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    created_by_id: Mapped[UserId] = mapped_column(Uuid, ForeignKey("users.id"), index=True)
    algorithm_key: Mapped[str] = mapped_column(String(64))
    parameters: Mapped[JsonObject] = mapped_column(JSONB)
    # Snapshotted from the configuration at submission: the run must keep talking
    # to the engine that holds its handle even if the configured vendor changes.
    vendor: Mapped[BacktestVendor] = mapped_column(enum_column(BacktestVendor, "backtest_vendor"))
    engine_handle: Mapped[str | None] = mapped_column(String(255))
    status: Mapped[BacktestStatus] = mapped_column(
        enum_column(BacktestStatus, "backtest_status"), index=True
    )
    progress: Mapped[float] = mapped_column(Float, default=0.0)
    start_date: Mapped[date]
    end_date: Mapped[date]
    initial_cash: Mapped[int]
    error: Mapped[str | None] = mapped_column(Text)
    started_at: Mapped[datetime | None]
    finished_at: Mapped[datetime | None]

    result: Mapped[BacktestRunResult | None] = relationship(lazy="raise", viewonly=True)

    def mark_running(self, handle: EngineHandle) -> None:
        self.engine_handle = handle
        self.status = BacktestStatus.RUNNING
        self.started_at = datetime.now(UTC)

    def report_progress(self, progress: float) -> None:
        self.progress = min(max(progress, 0.0), 1.0)

    def mark_completed(self) -> None:
        self.status = BacktestStatus.COMPLETED
        self.progress = 1.0
        self.finished_at = datetime.now(UTC)

    def mark_failed(self, error: str) -> None:
        self.status = BacktestStatus.FAILED
        self.error = error
        self.finished_at = datetime.now(UTC)


class BacktestRunResult(Base):
    """Engine output for a completed run.

    Headline statistics are columns so runs can be sorted and compared in SQL;
    the curve and fills are immutable documents always read whole, so JSONB.
    """

    __tablename__ = "backtest_results"

    run_id: Mapped[BacktestRunId] = mapped_column(
        Uuid, ForeignKey("backtest_runs.id", ondelete="CASCADE"), primary_key=True
    )
    total_return: Mapped[float | None]
    cagr: Mapped[float | None]
    sharpe_ratio: Mapped[float | None]
    sortino_ratio: Mapped[float | None]
    max_drawdown: Mapped[float | None]
    win_rate: Mapped[float | None]
    total_orders: Mapped[int | None]
    extra_statistics: Mapped[dict[str, str]] = mapped_column(JSONB)
    equity_curve: Mapped[list[EquityPointJson]] = mapped_column(JSONB)
    fills: Mapped[list[FillJson]] = mapped_column(JSONB)

    @classmethod
    def from_result(cls, run_id: BacktestRunId, result: BacktestResult) -> Self:
        stats = result.statistics
        return cls(
            run_id=run_id,
            total_return=stats.total_return,
            cagr=stats.cagr,
            sharpe_ratio=stats.sharpe_ratio,
            sortino_ratio=stats.sortino_ratio,
            max_drawdown=stats.max_drawdown,
            win_rate=stats.win_rate,
            total_orders=stats.total_orders,
            extra_statistics=dict(stats.extra),
            equity_curve=[
                EquityPointJson(time=point.time.isoformat(), equity=point.equity)
                for point in result.equity_curve
            ],
            fills=[
                FillJson(
                    time=fill.time.isoformat(),
                    symbol=fill.symbol,
                    quantity=fill.quantity,
                    price=fill.price,
                )
                for fill in result.fills
            ],
        )

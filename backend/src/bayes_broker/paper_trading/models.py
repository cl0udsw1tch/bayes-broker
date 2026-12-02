import uuid
from datetime import UTC, datetime
from enum import StrEnum
from typing import NewType

from sqlalchemy import CheckConstraint, ForeignKey, String, Text, Uuid
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from bayes_broker.db.base import Base, TimestampMixin
from bayes_broker.db.types import JsonObject, enum_column
from bayes_broker.users.models import UserId
from bayes_broker.vendors.catalog import PaperTradingVendor
from bayes_broker.vendors.types import EngineHandle

PaperTradingSessionId = NewType("PaperTradingSessionId", uuid.UUID)


class PaperTradingStatus(StrEnum):
    PENDING = "pending"
    RUNNING = "running"
    STOPPING = "stopping"
    STOPPED = "stopped"
    FAILED = "failed"


class PaperTradingSession(TimestampMixin, Base):
    """One algorithm deployed against a broker's paper (simulated) account."""

    __tablename__ = "paper_trading_sessions"
    __table_args__ = (CheckConstraint("initial_cash > 0", name="positive_initial_cash"),)

    id: Mapped[PaperTradingSessionId] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    created_by_id: Mapped[UserId] = mapped_column(Uuid, ForeignKey("users.id"), index=True)
    algorithm_key: Mapped[str] = mapped_column(String(64))
    parameters: Mapped[JsonObject] = mapped_column(JSONB)
    # Snapshotted at creation for the same reason as BacktestRun.vendor.
    vendor: Mapped[PaperTradingVendor] = mapped_column(
        enum_column(PaperTradingVendor, "paper_trading_vendor")
    )
    engine_handle: Mapped[str | None] = mapped_column(String(255))
    status: Mapped[PaperTradingStatus] = mapped_column(
        enum_column(PaperTradingStatus, "paper_trading_status"), index=True
    )
    initial_cash: Mapped[int]
    error: Mapped[str | None] = mapped_column(Text)
    started_at: Mapped[datetime | None]
    stopped_at: Mapped[datetime | None]

    def mark_running(self, handle: EngineHandle) -> None:
        self.engine_handle = handle
        self.status = PaperTradingStatus.RUNNING
        self.started_at = datetime.now(UTC)

    def begin_stopping(self) -> EngineHandle | None:
        """Claim the stop. Returns the handle to stop, or ``None`` if not running."""
        if self.status is not PaperTradingStatus.RUNNING or self.engine_handle is None:
            return None
        self.status = PaperTradingStatus.STOPPING
        return EngineHandle(self.engine_handle)

    def abort_stopping(self, error: str) -> None:
        self.status = PaperTradingStatus.RUNNING
        self.error = error

    def mark_stopped(self) -> None:
        self.status = PaperTradingStatus.STOPPED
        self.stopped_at = datetime.now(UTC)

    def mark_failed(self, error: str) -> None:
        self.status = PaperTradingStatus.FAILED
        self.error = error
        self.stopped_at = datetime.now(UTC)

from datetime import datetime
from typing import Final

from sqlalchemy import CheckConstraint, ForeignKey, SmallInteger, Uuid, func
from sqlalchemy.orm import Mapped, mapped_column

from bayes_broker.db.base import Base
from bayes_broker.db.types import enum_column
from bayes_broker.users.models import UserId
from bayes_broker.vendors.catalog import BacktestVendor, PaperTradingVendor

SINGLETON_ID: Final = 1


class AppConfiguration(Base):
    """The app's one shared configuration row, editable by any user."""

    __tablename__ = "app_configuration"
    __table_args__ = (
        CheckConstraint(f"id = {SINGLETON_ID}", name="single_row"),
        CheckConstraint("default_initial_cash > 0", name="positive_initial_cash"),
    )
    # Fetch the server-set updated_at on UPDATE, since the row is read after commit.
    __mapper_args__ = {"eager_defaults": True}  # noqa: RUF012 - SQLAlchemy declarative hook

    id: Mapped[int] = mapped_column(SmallInteger, primary_key=True)
    backtest_vendor: Mapped[BacktestVendor] = mapped_column(
        enum_column(BacktestVendor, "backtest_vendor")
    )
    paper_trading_vendor: Mapped[PaperTradingVendor | None] = mapped_column(
        enum_column(PaperTradingVendor, "paper_trading_vendor")
    )
    default_initial_cash: Mapped[int]
    updated_at: Mapped[datetime] = mapped_column(server_default=func.now(), onupdate=func.now())
    updated_by_id: Mapped[UserId | None] = mapped_column(
        Uuid, ForeignKey("users.id", ondelete="SET NULL")
    )

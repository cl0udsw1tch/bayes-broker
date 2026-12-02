import uuid
from typing import NewType

from sqlalchemy import String, Uuid
from sqlalchemy.orm import Mapped, mapped_column

from bayes_broker.db.base import Base, TimestampMixin

UserId = NewType("UserId", uuid.UUID)


class User(TimestampMixin, Base):
    __tablename__ = "users"

    id: Mapped[UserId] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    # Stored lowercased (see UserService.register) so the unique index is case-insensitive.
    email: Mapped[str] = mapped_column(String(320), unique=True)
    display_name: Mapped[str] = mapped_column(String(120))

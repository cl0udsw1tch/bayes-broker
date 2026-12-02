from collections.abc import Sequence

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from .errors import EmailAlreadyRegisteredError
from .models import User, UserId


class UserRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def get(self, user_id: UserId) -> User | None:
        return await self._session.get(User, user_id)

    async def all(self) -> Sequence[User]:
        return (await self._session.scalars(select(User).order_by(User.created_at))).all()

    async def add(self, user: User) -> User:
        self._session.add(user)
        try:
            await self._session.flush()
        except IntegrityError as error:
            # The unique index is the only race-free duplicate check, so translate
            # its violation rather than pre-checking with a SELECT.
            raise EmailAlreadyRegisteredError(f"{user.email} is already registered") from error
        return user

from sqlalchemy.ext.asyncio import AsyncSession

from .models import SINGLETON_ID, AppConfiguration


class ConfigurationRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def get(self) -> AppConfiguration:
        configuration = await self._session.get(AppConfiguration, SINGLETON_ID)
        if configuration is None:
            # The initial migration seeds this row; its absence means an unmigrated database.
            raise RuntimeError("app_configuration row is missing; run the database migrations")
        return configuration

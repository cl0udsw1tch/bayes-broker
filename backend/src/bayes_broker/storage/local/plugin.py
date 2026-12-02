from pathlib import Path
from typing import override

from duckdb import DuckDBPyConnection
from pydantic_settings import BaseSettings, SettingsConfigDict

from bayes_broker.environment import BACKEND_ROOT, ENV_FILE
from bayes_broker.storage.interface import ObjectStore, StoragePlugin


class LocalStorageSettings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=ENV_FILE, env_prefix="LOCAL_STORAGE__", extra="ignore"
    )

    root: Path = BACKEND_ROOT / "data" / "market"


class LocalStore(ObjectStore):
    """Files under a local directory, laid out exactly as in any other store."""

    def __init__(self, root: Path) -> None:
        self._root = root.resolve()

    @override
    def location(self, key: str) -> str:
        return str(self._root / key)

    @override
    def configure(self, connection: DuckDBPyConnection) -> None:
        """Local files need no extensions or credentials."""


def _create() -> ObjectStore:
    return LocalStore(LocalStorageSettings().root)


PLUGIN = StoragePlugin(key="local", name="Local directory", factory=_create)

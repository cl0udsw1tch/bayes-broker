"""The storage contract: where market-data files live.

Engines query Parquet with DuckDB directly against the store, so a store hands out
DuckDB-readable locations and registers whatever credentials DuckDB needs to read
them. A storage plugin is a subpackage of ``storage`` exposing
``PLUGIN: StoragePlugin``.
"""

from collections.abc import Callable
from dataclasses import dataclass
from typing import Protocol

from duckdb import DuckDBPyConnection

from bayes_broker.plugins import Plugin


class ObjectStore(Protocol):
    def location(self, key: str) -> str:
        """A DuckDB-readable path for ``key``, e.g. ``s3://bucket/key`` or a file path."""
        ...

    def configure(self, connection: DuckDBPyConnection) -> None:
        """Prepare ``connection`` to read this store (extensions, credentials)."""
        ...


type StoreFactory = Callable[[], ObjectStore]


@dataclass(frozen=True, slots=True, kw_only=True)
class StoragePlugin(Plugin):
    factory: StoreFactory

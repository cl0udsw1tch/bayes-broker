from typing import override

from duckdb import DuckDBPyConnection

from bayes_broker.storage.interface import ObjectStore

from .settings import S3Settings


class S3Store(ObjectStore):
    def __init__(self, settings: S3Settings) -> None:
        self._settings = settings

    @override
    def location(self, key: str) -> str:
        return f"s3://{self._settings.bucket}/{key}"

    @override
    def configure(self, connection: DuckDBPyConnection) -> None:
        """Give DuckDB this project's credentials explicitly. Its credential chain is
        never used, because it would fall back to ~/.aws and possibly another account."""
        key_id = _literal(self._settings.access_key_id)
        secret = _literal(self._settings.secret_access_key.get_secret_value())
        region = _literal(self._settings.region)
        connection.execute("INSTALL httpfs; LOAD httpfs;")
        connection.execute(
            f"CREATE SECRET project_s3 (TYPE s3, KEY_ID {key_id}, SECRET {secret}, REGION {region})"
        )


def _literal(value: str) -> str:
    # CREATE SECRET takes no bound parameters, so values are quoted as SQL literals.
    return "'" + value.replace("'", "''") + "'"

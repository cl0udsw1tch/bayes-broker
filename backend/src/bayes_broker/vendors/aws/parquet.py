import duckdb

from .settings import AwsSettings


def connect(aws: AwsSettings | None) -> duckdb.DuckDBPyConnection:
    """An in-memory DuckDB connection that reads ``s3://`` paths as the project's AWS user.

    The S3 secret is built explicitly from ``AwsSettings``. DuckDB's credential chain
    is never used, because it would fall back to ~/.aws and possibly another account.
    Without ``aws`` the connection can still read local paths.
    """
    connection = duckdb.connect()
    if aws is not None:
        connection.execute("INSTALL httpfs; LOAD httpfs;")
        key_id = _literal(aws.access_key_id)
        secret = _literal(aws.secret_access_key.get_secret_value())
        region = _literal(aws.region)
        connection.execute(
            f"CREATE SECRET project_s3 (TYPE s3, KEY_ID {key_id}, SECRET {secret}, REGION {region})"
        )
    return connection


def _literal(value: str) -> str:
    # CREATE SECRET takes no bound parameters, so values are quoted as SQL literals.
    return "'" + value.replace("'", "''") + "'"

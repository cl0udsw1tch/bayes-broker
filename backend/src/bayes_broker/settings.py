"""Environment-level settings: secrets and infrastructure.

User-facing choices (which vendor to use, default cash, ...) live in the
database instead; see ``configuration``.
"""

from pydantic import PostgresDsn
from pydantic_settings import BaseSettings, SettingsConfigDict

from bayes_broker.vendors.aws.settings import AwsSettings
from bayes_broker.vendors.quantconnect.settings import QuantConnectSettings


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_nested_delimiter="__", extra="ignore")

    database_url: PostgresDsn
    quantconnect: QuantConnectSettings | None = None
    aws: AwsSettings | None = None
    # Root for market-data Parquet: an s3:// URI (needs aws) or a local directory.
    market_data_uri: str = "s3://bayes-broker-market-data"
    engine_poll_seconds: float = 10.0

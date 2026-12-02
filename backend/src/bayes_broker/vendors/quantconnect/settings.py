from pydantic import BaseModel, HttpUrl, SecretStr


class QuantConnectSettings(BaseModel):
    """Credentials from quantconnect.com/account. API access needs the Researcher tier."""

    user_id: str
    api_token: SecretStr
    organization_id: str | None = None
    base_url: HttpUrl = HttpUrl("https://www.quantconnect.com/api/v2/")

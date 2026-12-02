from pydantic import BaseModel, Field, SecretStr


class AwsSettings(BaseModel):
    """Credentials for this project's own AWS account, read only from backend/.env.

    Deliberately not taken from ~/.aws or exported AWS_* variables: other AWS
    accounts may be configured on the same machine, and the default credential
    chain would silently use them.
    """

    account_id: str = Field(pattern=r"^\d{12}$")
    access_key_id: str
    secret_access_key: SecretStr
    region: str = "ca-central-1"

from pydantic import BaseModel, ConfigDict, JsonValue


class AlgorithmRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    key: str
    name: str
    description: str
    parameters_schema: dict[str, JsonValue]

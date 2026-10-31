
from pydantic import BaseModel, ConfigDict, Field


class TargetConfig(BaseModel):
    model_config = ConfigDict(
        extra="forbid",
        strict=True
    )

    region: str = Field(min_length=1)
    cluster: str = Field(min_length=1)
    service: str = Field(min_length=1)


from pydantic import BaseModel, ConfigDict, Field, field_validator


class TargetConfig(BaseModel):
    model_config = ConfigDict(
        extra="forbid",
        strict=True
    )

    region: str = Field(min_length=1)
    cluster: str = Field(min_length=1)
    service: str = Field(min_length=1)

    @field_validator("region", "cluster", "service")
    @classmethod
    def reject_whitespace_only(cls, value: str) -> str:
        """Reject identifiers containing only whitespace."""
        if not value.strip():
            raise ValueError("Identifier must not contain only whitespace")
        return value
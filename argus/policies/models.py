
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
    def validate_identifier_whitespace(cls, value: str) -> str:
        """Reject empty identifiers and leading or trailing whitespace."""
        if value.strip() == "":
            raise ValueError("Identifier cannot be empty or whitespace")
        
        if value != value.strip():
            raise ValueError("Identifier cannot contain leading or trailing whitespace")
        return value
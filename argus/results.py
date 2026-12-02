from datetime import datetime, timezone
from enum import Enum
from typing import Any, Dict

from pydantic import BaseModel, ConfigDict, Field


class Status(str, Enum):
    """Outcome of a single validation.

    Inherits from str so results compare equal to plain strings
    (for example, ``result.status == "PASS"``) and serialize cleanly.
    """

    PASS = "PASS"    # Infrastructure meets the expected condition.
    FAIL = "FAIL"    # Infrastructure does not meet the expected condition.
    ERROR = "ERROR"  # ARGUS could not determine infrastructure state.
    SKIP = "SKIP"    # A prerequisite validation did not pass.


class CheckResult(BaseModel):
    """Structured, immutable result produced by every ARGUS validation."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    resource_type: str
    resource_id: str
    status: Status
    reason: str
    # Raw values the decision was based on, so results can be audited
    # and later explained without re-querying AWS.
    evidence: Dict[str, Any] = Field(default_factory=dict)
    checked_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc)
    )

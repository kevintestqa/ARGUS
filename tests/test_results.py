from datetime import timezone

import pytest
from pydantic import ValidationError

from argus.results import CheckResult, Status


def make_result(**overrides):
    data = {
        "resource_type": "ecs_cluster",
        "resource_id": "argus-dev-cluster",
        "status": "PASS",
        "reason": "ECS cluster exists and is ACTIVE",
    }
    data.update(overrides)
    return CheckResult(**data)


def test_status_compares_equal_to_plain_string():
    result = make_result()

    assert result.status is Status.PASS
    assert result.status == "PASS"


def test_unknown_status_is_rejected():
    """A typo such as PASSED must not produce a valid result."""
    with pytest.raises(ValidationError):
        make_result(status="PASSED")


def test_result_defaults_to_empty_evidence_and_utc_timestamp():
    result = make_result()

    assert result.evidence == {}
    assert result.checked_at.tzinfo == timezone.utc


def test_result_is_immutable():
    result = make_result()

    with pytest.raises(ValidationError):
        result.status = Status.FAIL


def test_result_serializes_to_json_friendly_dict():
    result = make_result(evidence={"status": "ACTIVE"})

    data = result.model_dump(mode="json")

    assert data["status"] == "PASS"
    assert data["evidence"] == {"status": "ACTIVE"}
    assert isinstance(data["checked_at"], str)

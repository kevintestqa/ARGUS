
from argus.policies.models import TargetConfig
import pytest
from pydantic import ValidationError

def test_valid_target_configuration():
    """Accept a target with all required configuration fields."""
    # Arrange: Define a valid ECS target
    target_data = {
        "region": "us-east-1",
        "cluster": "argus-dev-cluster",
        "service": "argus-dev-service"
    }

    # Act: Create the configuration model
    target = TargetConfig(**target_data)

    # Assert: Verify the values were accepted
    assert target.region == "us-east-1"
    assert target.cluster == "argus-dev-cluster"
    assert target.service == "argus-dev-service"


def test_missing_cluster_is_rejected():
    """Reject a target configuration that is missing the cluster field."""
    # Arrange: Configuration is missing the cluster
    target_data = {
        "region": "us-east-1",
        "service": "argus-dev-service"
    }
    
    # Act & Assert: Pydantic should reject the input
    with pytest.raises(ValidationError) as exc_info:
        TargetConfig(**target_data)

    errors = exc_info.value.errors()

    assert errors[0]["loc"] == ("cluster",)
    assert errors[0]["type"] == "missing"

def test_unknown_field_is_rejected():
    """Reject unknown configuration fields to catch typos early."""
    # Arrange: Configuration includes an unexpected field
    target_data = {
        "region": "us-east-1",
        "cluster": "argus-dev-cluster",
        "service": "argus-dev-service",
        "unexpected": "some-value",
    }

    # Act & Assert: Pydantic should reject the unexpected field
    with pytest.raises(ValidationError) as exc_info:
        TargetConfig(**target_data)

    errors = exc_info.value.errors()

    assert errors[0]["loc"] == ("unexpected",)
    assert errors[0]["type"] == "extra_forbidden"

def test_empty_cluster_is_rejected():
    """Reject an empty cluster identifier and identify the invalid field."""

    # Arrange: Configuration includes an empty cluster identifier
    target_data = {
        "region": "us-east-1",
        "cluster": "",
        "service": "argus-dev-service",
    }

    # Act & Assert: Pydantic should reject the empty cluster identifier
    with pytest.raises(ValidationError) as exc_info:
        TargetConfig(**target_data)

    errors = exc_info.value.errors()

    assert errors[0]["loc"] == ("cluster",)
    assert errors[0]["type"] == "string_too_short"
    
def test_numeric_cluster_is_rejected():
    """Reject a numeric cluster identifier instead of converting it to a string."""

    # Arrange: Configuration includes a number instead of a cluster name
    target_data = {
        "region": "us-east-1",
        "cluster": 123,
        "service": "argus-dev-service",
    }

    # Act & Assert: Pydantic should reject the numeric cluster identifier
    with pytest.raises(ValidationError) as exc_info:
        TargetConfig(**target_data)

    errors = exc_info.value.errors()

    assert errors[0]["loc"] == ("cluster",)
    assert errors[0]["type"] == "string_type"

@pytest.mark.parametrize("field_name", ["region", "cluster", "service"])
def test_whitespace_only_identifier_is_rejected(field_name):
    """Reject whitespace-only values in each required identifier."""

    # Arrange: One required identifier contains only whitespace
    target_data = {
        "region": "us-east-1",
        "cluster": "argus-dev-cluster",
        "service": "argus-dev-service",
    }
    target_data[field_name] = "   "

    # Act & Assert: Reject the value and identify the affected field
    with pytest.raises(ValidationError) as exc_info:
        TargetConfig(**target_data)

    errors = exc_info.value.errors()

    assert errors[0]["loc"] == (field_name,)
    assert errors[0]["type"] == "value_error"
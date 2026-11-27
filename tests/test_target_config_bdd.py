from argus.policies.models import TargetConfig
from pytest_bdd import given, scenario, then, when, parsers
import pytest
from pydantic import ValidationError


@scenario(
    "../feature/target_config.feature",
    "Accept a valid ECS target configuration",
)
def test_accept_valid_target_configuration():
    """Accept an ECS target with valid required identifiers."""


@scenario(
    "../feature/target_config.feature",
    "Reject a target configuration missing the ECS cluster",
)
def test_reject_missing_cluster():
    """Reject an ECS target missing its cluster identifier."""


@scenario(
    "../feature/target_config.feature",
    "Reject whitespace-only target identifiers",
)
def test_reject_whitespace_only_identifiers():
    """Reject target identifiers containing only whitespace."""


@scenario(
    "../feature/target_config.feature",
    "Reject identifiers with surrounding whitespace",
)
def test_reject_whitespace_position_identifiers():
    """Reject identifiers with surrounding whitespace."""


@given(
    "an ECS target with valid region, cluster, and service identifiers",
    target_fixture="target_data",
)
def valid_target_data():
    """Arrange an ECS target with all required identifiers."""
    return {
        "region": "us-east-1",
        "cluster": "argus-dev-cluster",
        "service": "argus-dev-service",
    }


@given(
    "an ECS target without a cluster identifier",
    target_fixture="target_data",
)
def invalid_target_data():
    """Arrange an ECS target missing the cluster identifier."""
    return {
        "region": "us-east-1",
        "service": "argus-dev-service",
    }


@given(
    parsers.parse("an ECS target whose {field} identifier contains only whitespace"),
    target_fixture="target_data",
)
def whitespace_only_target_data(field):
    """Arrange an ECS target with a whitespace-only identifier."""
    return {
        "region": "us-east-1",
        "cluster": "argus-dev-cluster",
        "service": "argus-dev-service",
        field: "   ",
    }


@given(
    parsers.parse("an ECS target whose {field} identifier has {position} whitespace"),
    target_fixture="target_data",
)
def whitespace_position_target_data(field, position):
    """Arrange an ECS target with leading or trailing identifier whitespace."""
    target_data = {
        "region": "us-east-1",
        "cluster": "argus-dev-cluster",
        "service": "argus-dev-service",
    }
    if position == "leading":
        target_data[field] = "   " + target_data[field]
    elif position == "trailing":
        target_data[field] = target_data[field] + "   "
    else:
        raise ValueError(f"Unknown position: {position}")
    return target_data


@when(
    "ARGUS validates the target configuration",
    target_fixture="validated_target",
)
def validate_target_configuration(target_data):
    """Act: Validate the supplied ECS target configuration."""
    return TargetConfig(**target_data)


@when(
    "ARGUS attempts to validate the invalid target configuration",
    target_fixture="validation_error",
)
def validate_incorrect_target_configuration(target_data):
    """Act: Attempt to validate the supplied ECS target configuration when it is invalid."""
    with pytest.raises(ValidationError) as exe_info:
        TargetConfig(**target_data)
    return exe_info.value


@then("the configuration should be accepted")
def configuration_is_accepted(validated_target):
    """Assert: Accept the target and preserve its supplied identifiers."""
    assert validated_target.region == "us-east-1"
    assert validated_target.cluster == "argus-dev-cluster"
    assert validated_target.service == "argus-dev-service"


@then("the configuration should be rejected")
def configuration_is_rejected(validation_error):
    """Assert: Reject the target and raise a validation error."""
    assert isinstance(validation_error, ValidationError)


@then("the missing cluster should be reported as a required-field error")
def validation_error_identifies_missing_cluster(validation_error):
    """Assert: The validation error should identify the missing cluster."""
    errors = validation_error.errors()
    assert any(
        error["loc"] == ("cluster",) and error["type"] == "missing" for error in errors
    )


@then(parsers.parse("the validation error should identify the {field}"))
def validation_error_identifies_field(validation_error, field):
    errors = validation_error.errors()
    assert any(error["loc"] == (field,) for error in errors)

def test_reject_unknown_whitespace_position():
    with pytest.raises(ValueError):
        whitespace_position_target_data("cluster", "middle")
import pytest

from argus.results import Status
from argus.validators.ecs import (
    validate_aws_ecs_cluster,
    validate_aws_ecs_service,
    validate_aws_ecs_service_task_count,
)


def cluster_response(name="argus-dev-cluster", status="ACTIVE"):
    return {"clusters": [{"clusterName": name, "status": status}], "failures": []}


def service_response(name="argus-dev-service", status="ACTIVE"):
    return {"services": [{"serviceName": name, "status": status}], "failures": []}


# --- Cluster validation -----------------------------------------------------


def test_aws_ecs_active_cluster_returns_pass():
    result = validate_aws_ecs_cluster(cluster_response(), "argus-dev-cluster")

    assert result.status == Status.PASS
    assert result.evidence == {"clusterName": "argus-dev-cluster", "status": "ACTIVE"}


def test_aws_ecs_missing_cluster_returns_fail():
    response = {
        "clusters": [],
        "failures": [{"arn": "argus-dev-cluster", "reason": "MISSING"}],
    }

    result = validate_aws_ecs_cluster(response, "argus-dev-cluster")

    assert result.status == Status.FAIL
    assert result.evidence["failures"] == response["failures"]


def test_aws_ecs_inactive_cluster_returns_fail():
    result = validate_aws_ecs_cluster(
        cluster_response(status="INACTIVE"), "argus-dev-cluster"
    )

    assert result.status == Status.FAIL
    assert "INACTIVE" in result.reason


def test_aws_ecs_mismatched_cluster_name_returns_fail():
    result = validate_aws_ecs_cluster(
        cluster_response(name="production-cluster"), "argus-dev-cluster"
    )

    assert result.status == Status.FAIL
    assert "production-cluster" in result.reason


def test_aws_ecs_cluster_non_missing_failure_returns_error():
    """A failure other than MISSING means absence cannot be confirmed."""
    response = {
        "clusters": [],
        "failures": [{"arn": "argus-dev-cluster", "reason": "INTERNAL_ERROR"}],
    }

    result = validate_aws_ecs_cluster(response, "argus-dev-cluster")

    assert result.status == Status.ERROR


@pytest.mark.parametrize(
    "response",
    [
        None,
        {},
        {"clusters": None},
        {"clusters": ["not-a-dict"]},
        {"clusters": [{"status": "ACTIVE"}]},
        {"clusters": [{"clusterName": "argus-dev-cluster"}]},
    ],
)
def test_aws_ecs_cluster_malformed_response_returns_error(response):
    result = validate_aws_ecs_cluster(response, "argus-dev-cluster")

    assert result.status == Status.ERROR
    assert result.reason.startswith("Unexpected AWS response")


# --- Service validation -----------------------------------------------------


def test_aws_ecs_active_service_returns_pass():
    result = validate_aws_ecs_service(service_response(), "argus-dev-service")

    assert result.status == Status.PASS
    assert result.resource_type == "ecs_service"


def test_aws_ecs_missing_service_returns_fail():
    response = {
        "services": [],
        "failures": [{"arn": "argus-dev-service", "reason": "MISSING"}],
    }

    result = validate_aws_ecs_service(response, "argus-dev-service")

    assert result.status == Status.FAIL
    assert result.reason == "ECS service not found"


def test_aws_ecs_mismatched_service_name_returns_fail():
    result = validate_aws_ecs_service(
        service_response(name="other-service"), "argus-dev-service"
    )

    assert result.status == Status.FAIL
    assert "other-service" in result.reason


@pytest.mark.parametrize("status", ["DRAINING", "INACTIVE"])
def test_aws_ecs_non_active_service_returns_fail(status):
    result = validate_aws_ecs_service(
        service_response(status=status), "argus-dev-service"
    )

    assert result.status == Status.FAIL
    assert status in result.reason


@pytest.mark.parametrize(
    "response",
    [
        None,
        {},
        {"services": [{"status": "ACTIVE"}]},
        {"services": [{"serviceName": "argus-dev-service"}]},
    ],
)
def test_aws_ecs_service_malformed_response_returns_error(response):
    result = validate_aws_ecs_service(response, "argus-dev-service")

    assert result.status == Status.ERROR


# --- Task count validation --------------------------------------------------


@pytest.mark.parametrize("count", [0, 1, 3])
def test_aws_ecs_matching_task_counts_return_pass(count):
    service = {"desiredCount": count, "runningCount": count}

    result = validate_aws_ecs_service_task_count(service, "argus-dev-service")

    assert result.status == Status.PASS
    assert result.evidence == {"desiredCount": count, "runningCount": count}


def test_aws_ecs_mismatched_task_counts_return_fail():
    service = {"desiredCount": 3, "runningCount": 2, "pendingCount": 1}

    result = validate_aws_ecs_service_task_count(service, "argus-dev-service")

    assert result.status == Status.FAIL
    assert result.reason == "Expected 3 running tasks but found 2"
    assert result.evidence["pendingCount"] == 1


@pytest.mark.parametrize(
    "service",
    [
        None,
        {"runningCount": 1},
        {"desiredCount": 1},
        {"desiredCount": "1", "runningCount": 1},
        {"desiredCount": True, "runningCount": 1},
    ],
)
def test_aws_ecs_task_count_malformed_service_returns_error(service):
    result = validate_aws_ecs_service_task_count(service, "argus-dev-service")

    assert result.status == Status.ERROR

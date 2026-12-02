from unittest.mock import Mock

from botocore.exceptions import ClientError, EndpointConnectionError

from argus.checks.ecs import (
    check_aws_ecs_cluster,
    check_aws_ecs_service,
    check_aws_ecs_target,
)
from argus.policies.models import TargetConfig
from argus.results import Status


def client_error(code, operation):
    return ClientError({"Error": {"Code": code, "Message": code}}, operation)


def active_cluster():
    return {
        "clusters": [{"clusterName": "argus-dev-cluster", "status": "ACTIVE"}],
        "failures": [],
    }


def active_service(desired=2, running=2):
    return {
        "services": [
            {
                "serviceName": "argus-dev-service",
                "status": "ACTIVE",
                "desiredCount": desired,
                "runningCount": running,
            }
        ],
        "failures": [],
    }


def statuses(results):
    return [(result.resource_type, result.status) for result in results]


# --- Cluster check ----------------------------------------------------------


def test_check_aws_ecs_cluster_returns_pass():
    ecs_client = Mock()
    ecs_client.describe_clusters.return_value = active_cluster()

    result = check_aws_ecs_cluster(ecs_client, "argus-dev-cluster")

    assert result.status == Status.PASS
    assert result.resource_id == "argus-dev-cluster"


def test_check_aws_ecs_cluster_returns_fail():
    ecs_client = Mock()
    ecs_client.describe_clusters.return_value = {
        "clusters": [],
        "failures": [{"arn": "argus-dev-cluster", "reason": "MISSING"}],
    }

    result = check_aws_ecs_cluster(ecs_client, "argus-dev-cluster")

    assert result.status == Status.FAIL


def test_check_aws_ecs_cluster_returns_error():
    ecs_client = Mock()
    # Mock raises this ClientError when describe_clusters() is called.
    ecs_client.describe_clusters.side_effect = client_error(
        "AccessDeniedException", "DescribeClusters"
    )

    result = check_aws_ecs_cluster(ecs_client, "argus-dev-cluster")

    # Verify that ARGUS reports an execution error,
    # not an infrastructure validation failure.
    assert result.status == Status.ERROR
    assert result.resource_id == "argus-dev-cluster"
    assert "AccessDeniedException" in result.reason
    assert result.evidence["error_code"] == "AccessDeniedException"


def test_check_aws_ecs_cluster_botocore_error_returns_error():
    ecs_client = Mock()
    ecs_client.describe_clusters.side_effect = EndpointConnectionError(
        endpoint_url="https://ecs.us-east-1.amazonaws.com"
    )

    result = check_aws_ecs_cluster(ecs_client, "argus-dev-cluster")

    assert result.status == Status.ERROR
    assert result.evidence["exception"] == "EndpointConnectionError"


def test_check_aws_ecs_cluster_malformed_response_returns_error():
    """A malformed response must not crash the check."""
    ecs_client = Mock()
    ecs_client.describe_clusters.return_value = {"failures": []}

    result = check_aws_ecs_cluster(ecs_client, "argus-dev-cluster")

    assert result.status == Status.ERROR


# --- Service check ----------------------------------------------------------


def test_check_aws_ecs_service_healthy_returns_two_passes():
    ecs_client = Mock()
    ecs_client.describe_services.return_value = active_service()

    results = check_aws_ecs_service(
        ecs_client, "argus-dev-cluster", "argus-dev-service"
    )

    assert statuses(results) == [
        ("ecs_service", Status.PASS),
        ("ecs_service_task_count", Status.PASS),
    ]


def test_check_aws_ecs_service_task_count_mismatch_is_independent():
    """An ACTIVE service can still fail task count consistency."""
    ecs_client = Mock()
    ecs_client.describe_services.return_value = active_service(desired=3, running=2)

    results = check_aws_ecs_service(
        ecs_client, "argus-dev-cluster", "argus-dev-service"
    )

    assert statuses(results) == [
        ("ecs_service", Status.PASS),
        ("ecs_service_task_count", Status.FAIL),
    ]


def test_check_aws_ecs_service_missing_skips_task_count():
    ecs_client = Mock()
    ecs_client.describe_services.return_value = {
        "services": [],
        "failures": [{"arn": "argus-dev-service", "reason": "MISSING"}],
    }

    results = check_aws_ecs_service(
        ecs_client, "argus-dev-cluster", "argus-dev-service"
    )

    assert statuses(results) == [
        ("ecs_service", Status.FAIL),
        ("ecs_service_task_count", Status.SKIP),
    ]
    assert results[1].reason == "Service validation did not pass"


def test_check_aws_ecs_service_api_error_returns_error_and_skip():
    ecs_client = Mock()
    ecs_client.describe_services.side_effect = client_error(
        "AccessDeniedException", "DescribeServices"
    )

    results = check_aws_ecs_service(
        ecs_client, "argus-dev-cluster", "argus-dev-service"
    )

    assert statuses(results) == [
        ("ecs_service", Status.ERROR),
        ("ecs_service_task_count", Status.SKIP),
    ]


def test_check_aws_ecs_service_malformed_counts_returns_error():
    """Missing task counts must not crash the check."""
    ecs_client = Mock()
    ecs_client.describe_services.return_value = {
        "services": [{"serviceName": "argus-dev-service", "status": "ACTIVE"}],
        "failures": [],
    }

    results = check_aws_ecs_service(
        ecs_client, "argus-dev-cluster", "argus-dev-service"
    )

    assert statuses(results) == [
        ("ecs_service", Status.PASS),
        ("ecs_service_task_count", Status.ERROR),
    ]


# --- Target check (cluster -> service dependency) ---------------------------


TARGET = TargetConfig(
    region="us-east-1",
    cluster="argus-dev-cluster",
    service="argus-dev-service",
)


def test_check_aws_ecs_target_healthy_runs_all_checks():
    ecs_client = Mock()
    ecs_client.describe_clusters.return_value = active_cluster()
    ecs_client.describe_services.return_value = active_service()

    results = check_aws_ecs_target(ecs_client, TARGET)

    assert statuses(results) == [
        ("ecs_cluster", Status.PASS),
        ("ecs_service", Status.PASS),
        ("ecs_service_task_count", Status.PASS),
    ]


def test_check_aws_ecs_target_missing_cluster_skips_service_checks():
    """A missing cluster is reported once, as a FAIL, not as a service ERROR."""
    ecs_client = Mock()
    ecs_client.describe_clusters.return_value = {
        "clusters": [],
        "failures": [{"arn": "argus-dev-cluster", "reason": "MISSING"}],
    }

    results = check_aws_ecs_target(ecs_client, TARGET)

    assert statuses(results) == [
        ("ecs_cluster", Status.FAIL),
        ("ecs_service", Status.SKIP),
        ("ecs_service_task_count", Status.SKIP),
    ]
    assert results[1].reason == "Cluster validation did not pass"
    ecs_client.describe_services.assert_not_called()


def test_check_aws_ecs_target_cluster_error_skips_service_checks():
    ecs_client = Mock()
    ecs_client.describe_clusters.side_effect = client_error(
        "AccessDeniedException", "DescribeClusters"
    )

    results = check_aws_ecs_target(ecs_client, TARGET)

    assert statuses(results) == [
        ("ecs_cluster", Status.ERROR),
        ("ecs_service", Status.SKIP),
        ("ecs_service_task_count", Status.SKIP),
    ]
    ecs_client.describe_services.assert_not_called()

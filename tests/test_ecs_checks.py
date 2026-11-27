from unittest.mock import Mock

from botocore.exceptions import ClientError

from argus.checks.ecs import check_aws_ecs_cluster


def test_check_aws_ecs_cluster_returns_pass():
    ecs_client = Mock()

    ecs_client.describe_clusters.return_value = {
        "clusters": [
            {
                "clusterName": "argus-dev-cluster",
                "status": "ACTIVE",
            }
        ],
        "failures": [],
    }

    result = check_aws_ecs_cluster(ecs_client, "argus-dev-cluster")

    assert result["status"] == "PASS"
    assert result["resource_id"] == "argus-dev-cluster"


def test_check_aws_ecs_cluster_returns_fail():
    ecs_client = Mock()

    ecs_client.describe_clusters.return_value = {
        "clusters": [],
        "failures": [
            {
                "arn": "argus-dev-cluster",
                "reason": "MISSING",
            }
        ],
    }

    result = check_aws_ecs_cluster(ecs_client, "argus-dev-cluster")

    assert result["status"] == "FAIL"


def test_check_aws_ecs_cluster_returns_error():
    ecs_client = Mock()

    # Simulate an AWS API exception instead of returning a response dictionary.
    # Mock raises this ClientError when describe_clusters() is called.
    ecs_client.describe_clusters.side_effect = ClientError(
        {
            "Error": {
                "Code": "AccessDeniedException",
                "Message": "Access denied",
            }
        },
        "DescribeClusters",
    )

    result = check_aws_ecs_cluster(ecs_client, "argus-dev-cluster")

    # Verify that ARGUS reports an execution error,
    # not an infrastructure validation failure.
    assert result["status"] == "ERROR"
    assert result["resource_id"] == "argus-dev-cluster"
    assert "AccessDeniedException" in result["reason"]

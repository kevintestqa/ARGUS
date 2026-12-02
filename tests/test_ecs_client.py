from unittest.mock import Mock

from argus.clients.ecs import get_aws_ecs_cluster_info, get_aws_ecs_service_info


def test_get_aws_ecs_cluster_info_returns_response():
    ecs_client = Mock()

    expected_response = {
        "clusters": [
            {
                "clusterName": "argus-dev-cluster",
                "status": "ACTIVE",
            }
        ],
        "failures": [],
    }

    ecs_client.describe_clusters.return_value = expected_response

    result = get_aws_ecs_cluster_info(ecs_client, cluster_name="argus-dev-cluster")

    assert result == expected_response

    ecs_client.describe_clusters.assert_called_once_with(clusters=["argus-dev-cluster"])


def test_get_aws_ecs_service_info_returns_response():
    ecs_client = Mock()

    expected_response = {
        "services": [
            {
                "serviceName": "argus-dev-service",
                "status": "ACTIVE",
            }
        ],
        "failures": [],
    }

    ecs_client.describe_services.return_value = expected_response

    result = get_aws_ecs_service_info(
        ecs_client,
        cluster_name="argus-dev-cluster",
        service_name="argus-dev-service",
    )

    assert result == expected_response

    # Services are scoped to a cluster and passed as a list.
    ecs_client.describe_services.assert_called_once_with(
        cluster="argus-dev-cluster",
        services=["argus-dev-service"],
    )

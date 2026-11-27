from unittest.mock import Mock
from argus.clients.ecs import get_aws_ecs_cluster_info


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

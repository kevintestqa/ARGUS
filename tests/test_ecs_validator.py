from argus.validators.ecs import validate_aws_ecs_cluster


def test_aws_ecs_active_cluster_returns_pass():
    response = {
        "clusters": [
            {
                "clusterName": "argus-dev-cluster",
                "status": "ACTIVE",
            }
        ],
        "failures": [],
    }

    result = validate_aws_ecs_cluster(response, "argus-dev-cluster")
    assert result["status"] == "PASS"


def test_aws_ecs_missing_cluster_returns_fail():
    response = {
        "clusters": [],
        "failures": [
            {
                "arn": "argus-dev-cluster",
                "reason": "MISSING",
            }
        ],
    }

    result = validate_aws_ecs_cluster(response, "argus-dev-cluster")
    assert result["status"] == "FAIL"


def test_aws_ecs_inactive_cluster_returns_fail():
    response = {
        "clusters": [
            {
                "clusterName": "argus-dev-cluster",
                "status": "INACTIVE",
            }
        ],
        "failures": [],
    }

    result = validate_aws_ecs_cluster(response, "argus-dev-cluster")
    assert result["status"] == "FAIL"


def test_aws_ecs_mismatched_cluster_name_returns_fail():
    response = {
        "clusters": [
            {
                "clusterName": "production-cluster",
                "status": "ACTIVE",
            }
        ],
        "failures": [],
    }

    result = validate_aws_ecs_cluster(response, "argus-dev-cluster")
    assert result["status"] == "FAIL"
    assert "production-cluster" in result["reason"]

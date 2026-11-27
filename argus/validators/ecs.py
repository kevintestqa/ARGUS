def validate_aws_ecs_cluster(response, cluster_name):
    if response["clusters"]:
        if response["clusters"][0]["clusterName"] == cluster_name:
            if response["clusters"][0]["status"] == "ACTIVE":
                return {
                    "resource_type": "ecs_cluster",
                    "resource_id": cluster_name,
                    "status": "PASS",
                    "reason": "ECS cluster exists and is ACTIVE",
                }
            else:
                return {
                    "resource_type": "ecs_cluster",
                    "resource_id": cluster_name,
                    "status": "FAIL",
                    "reason": f"ECS cluster exists but is not ACTIVE (actual status: {response['clusters'][0]['status']})",
                }
        else:
            return {
                "resource_type": "ecs_cluster",
                "resource_id": cluster_name,
                "status": "FAIL",
                "reason": f"Returned cluster does not match requested cluster (actual cluster: {response['clusters'][0]['clusterName']})",
            }
    else:
        return {
            "resource_type": "ecs_cluster",
            "resource_id": cluster_name,
            "status": "FAIL",
            "reason": "ECS cluster does not exist",
        }


def validate_aws_ecs_service(response, service_name):
    """Validate ECS service existence, identity, and operational status."""

    services = response.get("services", [])

    # AWS can return a successful API response even when
    # the requested service does not exist.
    if not services:
        return {
            "resource_type": "ecs_service",
            "resource_id": service_name,
            "status": "FAIL",
            "reason": "ECS service not found",
        }

    service = services[0]

    if service["serviceName"] != service_name:
        return {
            "resource_type": "ecs_service",
            "resource_id": service_name,
            "status": "FAIL",
            "reason": (
                f"Unexpected service returned. "
                f"Actual service: {service['serviceName']}"
            ),
        }

    if service["status"] != "ACTIVE":
        return {
            "resource_type": "ecs_service",
            "resource_id": service_name,
            "status": "FAIL",
            "reason": (
                f"ECS service is not ACTIVE. "
                f"Actual status: {service['status']}"
            ),
        }

    return {
        "resource_type": "ecs_service",
        "resource_id": service_name,
        "status": "PASS",
        "reason": "ECS service exists and is ACTIVE",
    }


def validate_aws_ecs_service_task_count(service, service_name):
    """Verify that the running task count matches the desired task count."""

    desired_count = service["desiredCount"]
    running_count = service["runningCount"]

    # Zero desired and zero running tasks is a valid configuration.
    # Validation is based on consistency, not a minimum task count.
    if desired_count != running_count:
        return {
            "resource_type": "ecs_service_task_count",
            "resource_id": service_name,
            "status": "FAIL",
            "reason": (
                f"Expected {desired_count} running tasks "
                f"but found {running_count}"
            ),
        }

    return {
        "resource_type": "ecs_service_task_count",
        "resource_id": service_name,
        "status": "PASS",
        "reason": (
            f"Desired and running task counts match: {desired_count}"
        ),
    }
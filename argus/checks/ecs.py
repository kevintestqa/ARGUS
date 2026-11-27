from botocore.exceptions import BotoCoreError, ClientError

from argus.clients.ecs import (
    get_aws_ecs_cluster_info,
    get_aws_ecs_service_info,
)

from argus.validators.ecs import (
    validate_aws_ecs_cluster,
    validate_aws_ecs_service,
    validate_aws_ecs_service_task_count,
)


def check_aws_ecs_cluster(ecs_client, cluster_name):
    """Retrieve and validate the state of a requested AWS ECS cluster."""

    try:
        response = get_aws_ecs_cluster_info(
            ecs_client,
            cluster_name
        )

        return validate_aws_ecs_cluster(
            response,
            cluster_name
        )

    except (ClientError, BotoCoreError) as error:
        # An AWS API exception prevents ARGUS from determining
        # infrastructure state. Report ERROR rather than FAIL.
        return {
            "resource_type": "ecs_cluster",
            "resource_id": cluster_name,
            "status": "ERROR",
            "reason": str(error),
        }


def check_aws_ecs_service(ecs_client, cluster_name, service_name):
    """Retrieve an ECS service and coordinate its independent validations."""

    results = []

    try:
        response = get_aws_ecs_service_info(
            ecs_client,
            cluster_name,
            service_name
        )

        service_result = validate_aws_ecs_service(
            response,
            service_name
        )

        results.append(service_result)

        # Task count validation depends on successful service validation.
        # Do not evaluate task counts for missing or inactive services.
        if service_result["status"] == "PASS":
            task_count_result = validate_aws_ecs_service_task_count(
                response["services"][0],
                service_name
            )

            results.append(task_count_result)

        else:
            results.append({
                "resource_type": "ecs_service_task_count",
                "resource_id": service_name,
                "status": "SKIP",
                "reason": "Service validation did not pass",
            })

    except (ClientError, BotoCoreError) as error:
        # AWS API failures prevent both service and task count validation.
        results.append({
            "resource_type": "ecs_service",
            "resource_id": service_name,
            "status": "ERROR",
            "reason": str(error),
        })

        results.append({
            "resource_type": "ecs_service_task_count",
            "resource_id": service_name,
            "status": "SKIP",
            "reason": "Unable to retrieve ECS service information",
        })

    return results
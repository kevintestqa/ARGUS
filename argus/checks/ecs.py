from botocore.exceptions import BotoCoreError, ClientError

from argus.clients.ecs import (
    get_aws_ecs_cluster_info,
    get_aws_ecs_service_info,
)
from argus.results import CheckResult, Status
from argus.validators.ecs import (
    ECS_CLUSTER,
    ECS_SERVICE,
    ECS_SERVICE_TASK_COUNT,
    validate_aws_ecs_cluster,
    validate_aws_ecs_service,
    validate_aws_ecs_service_task_count,
)

AWS_API_ERRORS = (ClientError, BotoCoreError)


def _api_error(resource_type, resource_id, error):
    """An AWS API exception prevents ARGUS from determining state: ERROR, not FAIL."""
    evidence = {"exception": type(error).__name__}
    if isinstance(error, ClientError):
        evidence["error_code"] = error.response.get("Error", {}).get("Code")

    return CheckResult(
        resource_type=resource_type,
        resource_id=resource_id,
        status=Status.ERROR,
        reason=str(error),
        evidence=evidence,
    )


def _skipped(resource_type, resource_id, reason):
    return CheckResult(
        resource_type=resource_type,
        resource_id=resource_id,
        status=Status.SKIP,
        reason=reason,
    )


def check_aws_ecs_cluster(ecs_client, cluster_name):
    """Retrieve and validate the state of a requested AWS ECS cluster."""

    try:
        response = get_aws_ecs_cluster_info(ecs_client, cluster_name)
    except AWS_API_ERRORS as error:
        return _api_error(ECS_CLUSTER, cluster_name, error)

    return validate_aws_ecs_cluster(response, cluster_name)


def check_aws_ecs_service(ecs_client, cluster_name, service_name):
    """Retrieve an ECS service and coordinate its independent validations."""

    try:
        response = get_aws_ecs_service_info(ecs_client, cluster_name, service_name)
    except AWS_API_ERRORS as error:
        # AWS API failures prevent both service and task count validation.
        return [
            _api_error(ECS_SERVICE, service_name, error),
            _skipped(
                ECS_SERVICE_TASK_COUNT,
                service_name,
                "Unable to retrieve ECS service information",
            ),
        ]

    service_result = validate_aws_ecs_service(response, service_name)

    # Task count validation depends on successful service validation.
    # Do not evaluate task counts for missing or inactive services.
    if service_result.status != Status.PASS:
        return [
            service_result,
            _skipped(
                ECS_SERVICE_TASK_COUNT,
                service_name,
                "Service validation did not pass",
            ),
        ]

    task_count_result = validate_aws_ecs_service_task_count(
        response["services"][0], service_name
    )
    return [service_result, task_count_result]


def check_aws_ecs_target(ecs_client, target):
    """Validate an ECS target: cluster first, then its service and task count.

    Services are scoped to a cluster, so service checks are skipped when the
    cluster check does not pass. This reports a missing cluster once, as a
    cluster FAIL, instead of as a confusing service ERROR.

    ``target`` is an ``argus.policies.models.TargetConfig``.
    """

    cluster_result = check_aws_ecs_cluster(ecs_client, target.cluster)

    if cluster_result.status != Status.PASS:
        reason = "Cluster validation did not pass"
        return [
            cluster_result,
            _skipped(ECS_SERVICE, target.service, reason),
            _skipped(ECS_SERVICE_TASK_COUNT, target.service, reason),
        ]

    return [
        cluster_result,
        *check_aws_ecs_service(ecs_client, target.cluster, target.service),
    ]

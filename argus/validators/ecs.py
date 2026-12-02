from argus.results import CheckResult, Status

ECS_CLUSTER = "ecs_cluster"
ECS_SERVICE = "ecs_service"
ECS_SERVICE_TASK_COUNT = "ecs_service_task_count"


def _result(resource_type, resource_id, status, reason, evidence=None):
    """Build a CheckResult with optional evidence."""
    return CheckResult(
        resource_type=resource_type,
        resource_id=resource_id,
        status=status,
        reason=reason,
        evidence=evidence or {},
    )


def _malformed(resource_type, resource_id, field):
    """Report an AWS response ARGUS cannot interpret.

    A response missing expected fields means ARGUS cannot determine
    infrastructure state, so this is an ERROR rather than a FAIL.
    """
    return _result(
        resource_type,
        resource_id,
        Status.ERROR,
        f"Unexpected AWS response: missing or invalid '{field}'",
        {"invalid_field": field},
    )


def _first_resource(response, list_key, resource_type, resource_id):
    """Return (resource, failures, error_result) from a Describe* response.

    resource is None when AWS returned no matching resource.
    error_result is set when the response cannot be interpreted.
    """
    if not isinstance(response, dict) or not isinstance(response.get(list_key), list):
        return None, [], _malformed(resource_type, resource_id, list_key)

    failures = response.get("failures") or []
    resources = response[list_key]

    if not resources:
        # AWS reports a missing resource as a failure with reason MISSING.
        # Any other failure reason means ARGUS cannot confirm absence.
        unexpected = [
            failure for failure in failures
            if isinstance(failure, dict) and failure.get("reason") != "MISSING"
        ]
        if unexpected:
            return None, failures, _result(
                resource_type,
                resource_id,
                Status.ERROR,
                "AWS reported a failure other than MISSING",
                {"failures": failures},
            )
        return None, failures, None

    if not isinstance(resources[0], dict):
        return None, failures, _malformed(resource_type, resource_id, f"{list_key}[0]")

    return resources[0], failures, None


def validate_aws_ecs_cluster(response, cluster_name):
    """Validate ECS cluster existence, identity, and status."""

    cluster, failures, error = _first_resource(
        response, "clusters", ECS_CLUSTER, cluster_name
    )
    if error:
        return error

    # AWS can return a successful API response even when
    # the requested cluster does not exist.
    if cluster is None:
        return _result(
            ECS_CLUSTER,
            cluster_name,
            Status.FAIL,
            "ECS cluster does not exist",
            {"failures": failures},
        )

    actual_name = cluster.get("clusterName")
    actual_status = cluster.get("status")

    if actual_name is None:
        return _malformed(ECS_CLUSTER, cluster_name, "clusterName")
    if actual_status is None:
        return _malformed(ECS_CLUSTER, cluster_name, "status")

    evidence = {"clusterName": actual_name, "status": actual_status}

    if actual_name != cluster_name:
        return _result(
            ECS_CLUSTER,
            cluster_name,
            Status.FAIL,
            f"Returned cluster does not match requested cluster "
            f"(actual cluster: {actual_name})",
            evidence,
        )

    if actual_status != "ACTIVE":
        return _result(
            ECS_CLUSTER,
            cluster_name,
            Status.FAIL,
            f"ECS cluster exists but is not ACTIVE (actual status: {actual_status})",
            evidence,
        )

    return _result(
        ECS_CLUSTER,
        cluster_name,
        Status.PASS,
        "ECS cluster exists and is ACTIVE",
        evidence,
    )


def validate_aws_ecs_service(response, service_name):
    """Validate ECS service existence, identity, and operational status."""

    service, failures, error = _first_resource(
        response, "services", ECS_SERVICE, service_name
    )
    if error:
        return error

    # AWS can return a successful API response even when
    # the requested service does not exist.
    if service is None:
        return _result(
            ECS_SERVICE,
            service_name,
            Status.FAIL,
            "ECS service not found",
            {"failures": failures},
        )

    actual_name = service.get("serviceName")
    actual_status = service.get("status")

    if actual_name is None:
        return _malformed(ECS_SERVICE, service_name, "serviceName")
    if actual_status is None:
        return _malformed(ECS_SERVICE, service_name, "status")

    evidence = {"serviceName": actual_name, "status": actual_status}

    if actual_name != service_name:
        return _result(
            ECS_SERVICE,
            service_name,
            Status.FAIL,
            f"Unexpected service returned. Actual service: {actual_name}",
            evidence,
        )

    if actual_status != "ACTIVE":
        return _result(
            ECS_SERVICE,
            service_name,
            Status.FAIL,
            f"ECS service is not ACTIVE. Actual status: {actual_status}",
            evidence,
        )

    return _result(
        ECS_SERVICE,
        service_name,
        Status.PASS,
        "ECS service exists and is ACTIVE",
        evidence,
    )


def validate_aws_ecs_service_task_count(service, service_name):
    """Verify that the running task count matches the desired task count."""

    if not isinstance(service, dict):
        return _malformed(ECS_SERVICE_TASK_COUNT, service_name, "service")

    desired_count = service.get("desiredCount")
    running_count = service.get("runningCount")

    # bool is a subclass of int, so exclude it explicitly.
    for field, value in (("desiredCount", desired_count), ("runningCount", running_count)):
        if not isinstance(value, int) or isinstance(value, bool):
            return _malformed(ECS_SERVICE_TASK_COUNT, service_name, field)

    evidence = {"desiredCount": desired_count, "runningCount": running_count}
    if "pendingCount" in service:
        evidence["pendingCount"] = service["pendingCount"]

    # Zero desired and zero running tasks is a valid configuration.
    # Validation is based on consistency, not a minimum task count.
    if desired_count != running_count:
        return _result(
            ECS_SERVICE_TASK_COUNT,
            service_name,
            Status.FAIL,
            f"Expected {desired_count} running tasks but found {running_count}",
            evidence,
        )

    return _result(
        ECS_SERVICE_TASK_COUNT,
        service_name,
        Status.PASS,
        f"Desired and running task counts match: {desired_count}",
        evidence,
    )

def get_aws_ecs_cluster_info(ecs_client, cluster_name):
    """Retrieve cluster information using an injected AWS ECS client."""

    # AWS expects a list of cluster identifiers, even for a single cluster.
    response = ecs_client.describe_clusters(clusters=[cluster_name])

    return response


def get_aws_ecs_service_info(ecs_client, cluster_name, service_name):
    """Retrieve information about an ECS service within a specified cluster."""

    # ECS services are scoped to a cluster.
    # AWS expects service identifiers to be provided as a list.
    response = ecs_client.describe_services(
        cluster=cluster_name,
        services=[service_name]
    )

    return response
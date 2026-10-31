
from argus.policies.models import TargetConfig


def test_valid_target_configuration():
    # Arrange: Define a valid ECS target
    target_data = {
        "region": "us-east-1",
        "cluster": "argus-dev-cluster",
        "service": "argus-dev-service"
    }

    # Act: Create the configuration model
    target = TargetConfig(**target_data)

    # Assert: Verify the values were accepted
    assert target.region == "us-east-1"
    assert target.cluster == "argus-dev-cluster"
    assert target.service == "argus-dev-service"

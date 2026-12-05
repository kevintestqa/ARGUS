import pytest
from pydantic import ValidationError

from argus.policies.loader import TargetFileError, build_target, load_target_file

VALID_YAML = "region: us-east-1\ncluster: prod\nservice: api\n"


def write(tmp_path, text):
    path = tmp_path / "target.yaml"
    path.write_text(text)
    return path


def test_load_valid_target_file(tmp_path):
    data = load_target_file(write(tmp_path, VALID_YAML))

    assert data == {"region": "us-east-1", "cluster": "prod", "service": "api"}


def test_missing_file_is_rejected(tmp_path):
    with pytest.raises(TargetFileError, match="Cannot read"):
        load_target_file(tmp_path / "missing.yaml")


def test_invalid_yaml_is_rejected(tmp_path):
    with pytest.raises(TargetFileError, match="Invalid YAML"):
        load_target_file(write(tmp_path, "region: [unclosed\n"))


@pytest.mark.parametrize(
    "text, loaded_type",
    [("", "NoneType"), ("- prod\n- api\n", "list"), ("prod\n", "str")],
)
def test_non_mapping_file_is_rejected(tmp_path, text, loaded_type):
    with pytest.raises(TargetFileError, match=f"got {loaded_type}"):
        load_target_file(write(tmp_path, text))


def test_unsafe_yaml_tag_is_rejected(tmp_path):
    text = "region: !!python/object/apply:os.system ['echo pwned']\n"

    with pytest.raises(TargetFileError, match="Invalid YAML"):
        load_target_file(write(tmp_path, text))


def test_file_values_used_when_no_overrides():
    file_data = {"region": "us-east-1", "cluster": "prod", "service": "api"}

    target, sources = build_target(
        file_data, {"region": None, "cluster": None, "service": None}
    )

    assert target.region == "us-east-1"
    assert sources == {"region": "file", "cluster": "file", "service": "file"}


def test_flag_overrides_file_value():
    file_data = {"region": "us-east-1", "cluster": "prod", "service": "api"}

    target, sources = build_target(file_data, {"region": "us-west-2"})

    assert target.region == "us-west-2"
    assert target.cluster == "prod"
    assert sources["region"] == "flag"
    assert sources["cluster"] == "file"


def test_flags_only_without_file():
    overrides = {"region": "us-east-1", "cluster": "prod", "service": "api"}

    target, sources = build_target({}, overrides)

    assert target.service == "api"
    assert set(sources.values()) == {"flag"}


def test_missing_field_fails_validation():
    with pytest.raises(ValidationError):
        build_target({"region": "us-east-1", "cluster": "prod"}, {})


def test_merged_values_are_validated():
    # A whitespace-only flag must be rejected, not silently accepted.
    file_data = {"region": "us-east-1", "cluster": "prod", "service": "api"}

    with pytest.raises(ValidationError):
        build_target(file_data, {"cluster": "   "})


def test_yaml_number_is_rejected_by_strict_model():
    # YAML loads `cluster: 123` as an int; strict mode refuses to coerce it.
    with pytest.raises(ValidationError):
        build_target({"region": "us-east-1", "cluster": 123, "service": "api"}, {})

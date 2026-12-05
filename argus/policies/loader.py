from pathlib import Path

import yaml

from argus.policies.models import TargetConfig


class TargetFileError(ValueError):
    """A target file could not be read or does not contain a mapping."""


def load_target_file(path):
    """Read a YAML target file and return its top-level mapping."""

    try:
        text = Path(path).read_text()
    except OSError as error:
        raise TargetFileError(f"Cannot read target file {path}: {error}") from error

    try:
        # safe_load only builds plain types; yaml.load can construct objects.
        data = yaml.safe_load(text)
    except yaml.YAMLError as error:
        raise TargetFileError(f"Invalid YAML in {path}: {error}") from error

    if not isinstance(data, dict):
        raise TargetFileError(
            f"Target file {path} must contain key/value pairs, "
            f"got {type(data).__name__}"
        )

    return data


def build_target(file_data, overrides):
    """Merge file values with flag overrides, then validate once.

    Only overrides that were actually passed (not None) replace file values.
    Returns the validated TargetConfig and where each field came from.
    """

    merged = dict(file_data)
    sources = {key: "file" for key in file_data}

    for key, value in overrides.items():
        if value is not None:
            merged[key] = value
            sources[key] = "flag"

    return TargetConfig(**merged), sources

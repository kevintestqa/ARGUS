from click.testing import CliRunner

from argus.cli import cli


def test_help_exits_successfully():
    result = CliRunner().invoke(cli, ["--help"])

    assert result.exit_code == 0
    assert "ARGUS" in result.output


def test_version_reports_package_version():
    result = CliRunner().invoke(cli, ["--version"])

    assert result.exit_code == 0
    assert "0.1.0" in result.output


def test_unknown_command_is_a_usage_error():
    result = CliRunner().invoke(cli, ["bogus"])

    # Exit code 2 is reserved for usage errors (bad flags, bad input).
    assert result.exit_code == 2

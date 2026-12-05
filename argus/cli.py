import click


@click.group()
@click.version_option(package_name="argus")
def cli():
    """ARGUS: read-only AWS infrastructure assurance checks."""

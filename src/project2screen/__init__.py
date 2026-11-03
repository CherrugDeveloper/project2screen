"""Fedora wireless display tooling."""

from importlib.metadata import version


def get_version() -> str:
    """Read installed metadata; fails if the package has not been installed."""
    return version("project2screen")

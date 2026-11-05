"""Extract exactly one released CHANGELOG section; fail before publication if it is missing."""

import re
import sys
from pathlib import Path


def release_notes(changelog: str, version: str) -> str:
    """Require a nonempty matching version section, excluding Unreleased and adjacent versions."""
    match = re.search(
        rf"^## (?:{re.escape(version)}|\[{re.escape(version)}\]"
        r"(?: - \d{4}-\d{2}-\d{2})?)[ \t]*\n"
        r"(.*?)(?=^## |\Z)",
        changelog,
        flags=re.MULTILINE | re.DOTALL,
    )
    if not match or not match[1].strip():
        raise ValueError(f"No release notes for {version}")
    return match[1].strip() + "\n"


if __name__ == "__main__":
    print(release_notes(Path("CHANGELOG.md").read_text(), sys.argv[1]), end="")

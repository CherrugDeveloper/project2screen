import runpy
from pathlib import Path

import pytest

release_notes = runpy.run_path(str(Path(__file__).parents[1] / "packaging" / "release-notes.py"))[
    "release_notes"
]


def test_release_notes_selects_only_requested_version():
    assert (
        release_notes("## Unreleased\nnext\n## 1.2.3\n- shipped\n## 1.2.2\nold\n", "1.2.3")
        == "- shipped\n"
    )


def test_release_notes_missing_version_blocks_publication():
    with pytest.raises(ValueError, match="No release notes"):
        release_notes("## Unreleased\n- future\n", "1.2.3")


def test_release_notes_empty_section_blocks_publication():
    with pytest.raises(ValueError, match="No release notes"):
        release_notes("## 1.2.3\n\n## 1.2.2\nold", "1.2.3")


def test_release_notes_accepts_bracketed_version_with_date():
    assert release_notes("## [0.2.0] - 2026-11-05\n- GUI\n", "0.2.0") == "- GUI\n"

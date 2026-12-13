"""Tests for the __init__ module covering i18n and version functionality."""

import gettext
from unittest.mock import Mock, patch

import project2screen
from project2screen import (
    get_version,
    gettext_wrapper,
    ngettext_wrapper,
    setup_translations,
)


def test_gettext_wrapper_calls_gettext():
    """Test that gettext_wrapper calls the _ function."""
    with patch.object(project2screen, "_", return_value="translated") as mock_gettext:
        result = gettext_wrapper("message")
        mock_gettext.assert_called_once_with("message")
        assert result == "translated"


def test_ngettext_wrapper_calls_ngettext():
    """Test that ngettext_wrapper calls the translation's ngettext method."""
    mock_translations = Mock()
    mock_translations.ngettext.return_value = "selected"

    with patch.object(project2screen, "_translations", mock_translations):
        result = ngettext_wrapper("singular", "plural", 2)
        mock_translations.ngettext.assert_called_once_with("singular", "plural", 2)
        assert result == "selected"


def test_setup_translations_returns_null_when_no_locale():
    """Test that setup_translations returns NullTranslations when no locale found."""
    with patch("project2screen._find_localedir", return_value=None):
        result = setup_translations()
        assert isinstance(result, gettext.NullTranslations)


def test_setup_translations_returns_translation_when_found():
    """Test that setup_translations returns actual translation when found."""
    mock_translation = Mock()
    mock_translation.gettext = Mock(return_value="translated")

    with patch("project2screen._find_localedir", return_value=mock_translation):
        result = setup_translations()
        assert result is mock_translation


def test_get_version_reads_installed_metadata():
    """Test that get_version reads the version from package metadata."""
    with patch("project2screen.version", return_value="1.2.3") as mock_version:
        result = get_version()
        mock_version.assert_called_once_with("project2screen")
        assert result == "1.2.3"


def test_find_localedir_returns_none_when_file_not_found(monkeypatch):
    """Test that _find_localedir returns None when translation file is missing."""
    # Mock os.path.isdir to return True (directory exists)
    monkeypatch.setattr("project2screen.os.path.isdir", lambda x: True)
    # Mock gettext.translation to raise FileNotFoundError
    monkeypatch.setattr(
        "project2screen.gettext.translation", Mock(side_effect=FileNotFoundError("No such file"))
    )

    result = project2screen._find_localedir("project2screen")
    assert result is None


def test_gettext_wrapper_with_no_translations():
    """Test that gettext_wrapper works when no translations are loaded."""
    # When no translations are available, _ should be NullTranslations().gettext
    from gettext import NullTranslations

    mock_null = NullTranslations()

    with patch.object(project2screen, "_translations", mock_null):
        result = gettext_wrapper("test message")
        assert result == "test message"

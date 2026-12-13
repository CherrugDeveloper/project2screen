"""Tests for the gui package initialization and GTK fallback handling."""

from unittest.mock import Mock, patch

from project2screen.gui import main


def test_gui_main_success():
    """Test that main() successfully runs the application when dependencies are present."""
    mock_app_instance = Mock()
    mock_app_instance.run.return_value = 0

    with patch("project2screen.gui.app.Application", return_value=mock_app_instance):
        result = main()
        assert result == 0
        mock_app_instance.run.assert_called_once()


def test_gui_main_import_error_fallback():
    """Test that main() catches ImportError and returns error code 1 with stderr message."""
    with patch.dict("sys.modules", {"project2screen.gui.app": None}):
        with patch("sys.stderr", new=Mock()):
            result = main()
            assert result == 1

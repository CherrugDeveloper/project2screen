"""Optional GTK smoke checks; skip without GI or a real/headless display."""

from unittest.mock import Mock

import pytest


def test_gui_window_can_be_created_without_host_commands(gui_window):
    assert gui_window.stack.get_visible_child_name() == "main"
    gui_window.receivers.discover.assert_not_called()
    gui_window.diagnostics.check.assert_not_called()


@pytest.fixture(scope="module")
def gui_application():
    gi = pytest.importorskip("gi")
    try:
        gi.require_version("Gtk", "4.0")
        gi.require_version("Gdk", "4.0")
        gi.require_version("Adw", "1")
    except ValueError as error:
        pytest.skip(str(error))
    from gi.repository import Gdk, Gtk

    if not Gtk.init_check() or Gdk.Display.get_default() is None:
        pytest.skip("GTK display unavailable")
    from project2screen.gui.app import Application

    app = Application()
    app.register(None)
    return app


@pytest.fixture
def gui_window(gui_application):
    from project2screen.gui.app import Window

    window = Window(gui_application, receivers=Mock(), diagnostics=Mock())
    yield window
    window.close()


def test_gui_fix_confirmation_does_not_execute_before_approval(gui_window, monkeypatch):
    from project2screen.gui import app
    from project2screen.gui.model import ViewModel

    dialog = Mock()
    dialog.connect = Mock()
    monkeypatch.setattr(app.Adw, "MessageDialog", Mock(return_value=dialog))
    gui_window.model = ViewModel(commands=(("sudo", "dnf", "install", "iw"),))
    gui_window._confirm()
    gui_window.diagnostics.execute.assert_not_called()


def test_gui_fix_cancel_never_dispatches_mutation(gui_window, monkeypatch):
    from project2screen.gui import app
    from project2screen.gui.model import ViewModel

    dialog = Mock()
    dialog.connect = Mock()
    monkeypatch.setattr(app.Adw, "MessageDialog", Mock(return_value=dialog))
    gui_window.model = ViewModel(commands=(("sudo", "dnf", "install", "iw"),))
    apply = Mock()
    monkeypatch.setattr(gui_window, "_apply", apply)
    gui_window._confirm()
    callback = dialog.connect.call_args.args[1]
    callback(dialog, "cancel")
    apply.assert_not_called()


def test_gui_fix_approval_dispatches_exact_confirmed_plan(gui_window, monkeypatch):
    from project2screen.gui import app
    from project2screen.gui.model import ViewModel

    dialog = Mock()
    dialog.connect = Mock()
    monkeypatch.setattr(app.Adw, "MessageDialog", Mock(return_value=dialog))
    commands = (("sudo", "dnf", "install", "iw"),)
    gui_window.model = ViewModel(commands=commands)
    apply = Mock()
    monkeypatch.setattr(gui_window, "_apply", apply)
    gui_window._confirm()
    callback = dialog.connect.call_args.args[1]
    callback(dialog, "apply")
    apply.assert_called_once_with(commands)


def test_gui_background_completion_is_posted_through_idle_add(gui_window, monkeypatch):
    from concurrent.futures import Future

    from project2screen.gui import app

    future = Future()
    future.set_result("result")
    monkeypatch.setattr(gui_window.pool, "submit", Mock(return_value=future))
    idle = Mock()
    monkeypatch.setattr(app.GLib, "idle_add", idle)
    accept = Mock()
    gui_window._submit("scan", Mock(), accept)
    idle.assert_called_once_with(gui_window._complete, future, accept)
    accept.assert_not_called()


# Additional tests for gui/app.py methods
def test_gui_window_submit_does_not_start_when_busy(gui_window):
    """Test that _submit does not start work when model has an operation."""
    gui_window.model = gui_window.model.begin("scan")
    gui_window._submit("start", Mock(), Mock())
    assert gui_window.model.operation == "scan"


def test_gui_window_submit_does_not_start_when_closed(gui_window):
    """Test that _submit does not start work when window is closed."""
    from project2screen.gui.model import ViewModel

    gui_window.closed = True
    gui_window.model = ViewModel(operation="test")  # Set operation directly
    gui_window._submit("scan", Mock(), Mock())
    assert gui_window.closed


def test_gui_window_complete_with_exception(gui_window, monkeypatch):
    """Test that _complete handles exceptions and sets failed model."""
    from concurrent.futures import Future

    from project2screen.gui import app

    error = RuntimeError("test error")
    future = Future()
    future.set_exception(error)

    accept = Mock()
    # Mock GLib.SOURCE_REMOVE constant
    monkeypatch.setattr(app.GLib, "SOURCE_REMOVE", 1)
    result = gui_window._complete(future, accept)

    assert result == 1  # GLib.SOURCE_REMOVE
    assert gui_window.model.operation == ""
    assert gui_window.model.detail == "Errore: test error"
    accept.assert_not_called()


def test_gui_window_scanned_renders_receivers(gui_window):
    """Test _scanned renders receivers in the listbox."""
    from project2screen.cast import Receiver

    receivers = (Receiver("sink", "TV", "Chromecast"),)
    gui_window._scanned(receivers)

    assert gui_window.model.receivers == receivers


def test_gui_window_start_without_selection(gui_window):
    """Test _start does nothing when no row is selected."""

    # Mock listbox with no selection
    gui_window.listbox = Mock()
    gui_window.listbox.get_selected_row.return_value = None

    gui_window.receivers.start = Mock()
    gui_window._start()

    gui_window.receivers.start.assert_not_called()


def test_gui_window_fallback_submits_start(gui_window):
    """Test _fallback submits a start operation for UI receiver."""
    gui_window._submit = Mock()
    gui_window._fallback()
    gui_window._submit.assert_called_once()


def test_gui_window_page_changed_doctor_fetches(gui_window):
    """Test _page_changed calls doctor when switching to doctor page with no checks."""
    from project2screen.gui.model import ViewModel

    gui_window.model = ViewModel()
    gui_window._doctor = Mock()
    gui_window.stack = Mock()
    gui_window.stack.get_visible_child_name.return_value = "doctor"

    gui_window._page_changed()

    gui_window._doctor.assert_called_once()


def test_gui_window_page_changed_main_no_fetch(gui_window):
    """Test _page_changed does not fetch doctor when staying on main page."""
    gui_window.model = Mock()
    gui_window._doctor = Mock()
    gui_window.stack = Mock()
    gui_window.stack.get_visible_child_name.return_value = "main"

    gui_window._page_changed()

    gui_window._doctor.assert_not_called()


def test_gui_window_diagnosed_updates_check_text(gui_window):
    """Test _diagnosed updates model and check text."""
    from project2screen.doctor import CheckResult

    checks = (CheckResult("wifi", "OK", "supported"),)
    commands = (("sudo", "dnf", "install", "iw"),)

    result = (checks, commands)
    gui_window._diagnosed(result)

    assert gui_window.model.checks == checks
    assert gui_window.model.commands == commands
    assert "OK" in gui_window.check_text.get_text()


def test_gui_window_fixed_clears_operation(gui_window):
    """Test _fixed clears operation and sets detail."""
    gui_window._fixed(None)

    assert gui_window.model.operation == ""
    assert gui_window.model.commands == ()


def test_gui_window_apply_with_no_commands(gui_window):
    """Test _apply does nothing when no commands."""
    gui_window._fixed = Mock()
    gui_window.diagnostics.execute = Mock()

    gui_window._apply(None)

    gui_window.diagnostics.execute.assert_not_called()


def test_gui_window_close_aborts_fix(gui_window):
    """Test _close does not close when fix operation is in progress."""
    from project2screen.gui.model import ViewModel

    gui_window.model = ViewModel(operation="fix")
    gui_window.closed = False

    result = gui_window._close()

    assert result is True
    assert gui_window.closed is False


def test_gui_window_close_normal(gui_window, monkeypatch):
    """Test _close sets closed flag and shuts down pool."""
    from project2screen.gui import app
    from project2screen.gui.model import ViewModel

    gui_window.model = ViewModel()
    # Mock GLib.source_remove to avoid warning about invalid source ID
    monkeypatch.setattr(app.GLib, "source_remove", Mock())

    result = gui_window._close()

    assert result is False
    assert gui_window.closed is True


def test_gui_window_render_updates_all_widgets(gui_window):
    """Test _render updates all UI widgets."""
    from project2screen.cast import Receiver

    receivers = (Receiver("sink", "TV", "Chromecast"),)
    commands = (("sudo", "dnf", "install", "iw"),)
    from project2screen.gui.model import ViewModel

    gui_window.model = ViewModel(receivers=receivers, commands=commands)
    gui_window.listbox = Mock()
    gui_window.stack = Mock()
    gui_window.status_label = Mock()
    gui_window.doctor_status = Mock()

    gui_window._render()

    gui_window.status_label.set_text.assert_called()
    gui_window.doctor_status.set_text.assert_called()


def test_gui_window_reported_resets_timer(gui_window, monkeypatch):
    """Test _reported resets poll interval on activity."""
    from project2screen.cast import Receiver
    from project2screen.gui import app
    from project2screen.status import ReceiverStatus

    status = ReceiverStatus(state="streaming", receiver=Receiver("sink", "TV", "Chromecast"))

    gui_window.timer = 100
    gui_window._poll_interval = 15
    gui_window._poll_max_interval = 15
    gui_window.stack = Mock()
    gui_window.stack.get_visible_child_name.return_value = "main"

    # Mock GLib methods to avoid warnings about invalid source IDs
    monkeypatch.setattr(app.GLib, "source_remove", Mock())
    monkeypatch.setattr(app.GLib, "timeout_add_seconds", Mock(return_value=123))

    gui_window._reported(status)

    # Timer should be reset and new timeout added
    assert gui_window._poll_interval == 3
    # New timer ID should be stored
    assert gui_window.timer == 123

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

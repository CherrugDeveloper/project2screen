"""GTK views. All host I/O runs in a serialized worker, results return through idle_add."""

import shlex
import traceback
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from typing import Callable

import gi

gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
from gi.repository import Adw, GLib, Gtk  # noqa: E402

from .. import _  # noqa: E402
from ..cast import Receiver  # noqa: E402
from ..runner import SystemRunner, privileged_command  # noqa: E402
from ..service import DiagnosticsService, default_receivers  # noqa: E402
from .model import ViewModel  # noqa: E402

APP_ID = "io.github.CherrugDeveloper.Project2Screen"


class Window(Adw.ApplicationWindow):
    """Render immutable snapshots; background callbacks never read or change GTK widgets."""

    def __init__(self, application, receivers=None, diagnostics=None):
        """Inject services for UI tests; widget construction performs no host I/O."""
        super().__init__(application=application, title=_("Project2Screen · Wireless Display"))
        self.set_default_size(760, 640)
        runner = SystemRunner()
        self.receivers = receivers or default_receivers(runner)
        self.diagnostics = diagnostics or DiagnosticsService(runner)
        self.model = ViewModel()
        self.pool = ThreadPoolExecutor(max_workers=1, thread_name_prefix="p2s-io")
        self.closed = False
        self.timer = 0
        self._build()
        self.connect("close-request", self._close)

    def _build(self):
        root = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        root.append(Adw.HeaderBar())
        self.stack = Gtk.Stack(vexpand=True)
        switcher = Gtk.StackSwitcher(stack=self.stack, halign=Gtk.Align.CENTER)
        root.append(switcher)
        root.append(self.stack)
        self.set_content(root)
        self._build_main()
        self._build_doctor()
        self.stack.connect("notify::visible-child-name", self._page_changed)
        self._render()

    def _build_main(self):
        page = self._page()
        page.append(Gtk.Label(label=_("Select Receiver"), xalign=0, css_classes=["title-1"]))
        page.append(
            Gtk.Label(
                label=_("TV must have Miracast or Chromecast receiver mode enabled."),
                xalign=0,
            )
        )
        self.listbox = Gtk.ListBox(selection_mode=Gtk.SelectionMode.SINGLE, vexpand=True)
        self.listbox.connect("row-selected", lambda *args: self._render())
        scroll = Gtk.ScrolledWindow(vexpand=True, child=self.listbox)
        self.receiver_view = Gtk.Stack(vexpand=True)
        self.receiver_view.add_named(scroll, "receivers")
        self.empty_page = Adw.StatusPage(
            title=_("No receivers found"), icon_name="video-display-symbolic"
        )
        self.receiver_view.add_named(self.empty_page, "empty")
        page.append(self.receiver_view)
        actions = Gtk.Box(spacing=12)
        self.scan = self._button(_("Rescan"), self._scan, actions)
        self.connect_button = self._button(_("Connect"), self._start, actions)
        self.disconnect = self._button(_("Disconnect"), self._stop, actions)
        page.append(actions)
        self.fallback = Gtk.Button(label=_("Open GNOME Network Displays"))
        self.fallback.connect("clicked", self._fallback)
        page.append(self.fallback)
        self.status_label = Gtk.Label(xalign=0, wrap=True, selectable=True)
        page.append(self.status_label)
        self.stack.add_titled(page, "main", _("Wireless Display"))

    def _build_doctor(self):
        doctor = self._page()
        doctor.append(Gtk.Label(label=_("Environment Check"), xalign=0, css_classes=["title-1"]))
        self.check_text = Gtk.Label(
            label=_("Press check to get environment information."),
            xalign=0,
            yalign=0,
            wrap=True,
            selectable=True,
        )
        doctor.append(Gtk.ScrolledWindow(vexpand=True, child=self.check_text))
        actions = Gtk.Box(spacing=12)
        self.check_button = self._button(_("Re-check"), self._doctor, actions)
        self.fix_button = self._button(_("One-click Fix"), self._confirm, actions)
        doctor.append(actions)
        self.doctor_status = Gtk.Label(xalign=0, wrap=True)
        doctor.append(self.doctor_status)
        self.stack.add_titled(doctor, "doctor", _("Environment Check"))

    @staticmethod
    def _page():
        return Gtk.Box(
            orientation=Gtk.Orientation.VERTICAL,
            spacing=16,
            margin_start=24,
            margin_end=24,
            margin_top=24,
            margin_bottom=24,
        )

    @staticmethod
    def _button(label, callback, parent):
        button = Gtk.Button(label=label)
        button.connect("clicked", callback)
        parent.append(button)
        return button

    def start(self):
        """Begin async discovery after presentation; run polling only on the main page."""
        self._scan()
        # Initial poll interval of 3 seconds, with adaptive backoff up to 15 seconds.
        self._poll_interval = 3
        self._poll_max_interval = 15
        self.timer = GLib.timeout_add_seconds(self._poll_interval, self._poll)

    def _submit(self, operation: str, work: Callable, accept: Callable[[], None]) -> None:
        """Submit async work and update model; ignore if already busy or closed."""
        if self.model.operation or self.closed:
            return
        self.model = self.model.begin(operation)
        self._render()
        future = self.pool.submit(work)
        future.add_done_callback(lambda f: GLib.idle_add(self._complete, f, accept))

    def _complete(self, future, accept):
        """Handle async result on main thread; update model or show error."""
        if self.closed:
            return GLib.SOURCE_REMOVE
        try:
            accept(future.result())
        except Exception as error:
            traceback.print_exc()
            self.model = self.model.failed(str(error))
        self._render()
        return GLib.SOURCE_REMOVE

    def _scan(self, *args):
        self._submit("scan", lambda: tuple(self.receivers.discover()), self._scanned)

    def _scanned(self, receivers):
        self.model = self.model.discovered(receivers)
        while child := self.listbox.get_first_child():
            self.listbox.remove(child)
        for receiver in self.model.receivers:
            label = Gtk.Label(
                label=f"{receiver.name}  ·  {receiver.protocol}",
                xalign=0,
                margin_start=12,
                margin_end=12,
                margin_top=16,
                margin_bottom=16,
            )
            self.listbox.append(label)
        if self.model.receivers:
            self.listbox.select_row(self.listbox.get_row_at_index(0))

    def _start(self, *args):
        row = self.listbox.get_selected_row()
        if row is None:
            return
        receiver = self.model.receivers[row.get_index()]
        self._submit("start", lambda: self.receivers.start(receiver), self._started)

    def _started(self, _):
        self.model = replace(
            self.model,
            operation="",
            state="connecting",
            detail=_("Connection request sent, waiting for receiver and sharing authorization…"),
        )

    def _stop(self, *args):
        self._submit("stop", self.receivers.stop, self._stopped)

    def _stopped(self, _):
        self.model = replace(
            self.model,
            operation="",
            detail=_("Stop request sent, waiting for status confirmation…"),
        )

    def _fallback(self, *args):
        receiver = Receiver("ui", "GNOME Network Displays", "Miracast / Chromecast")
        self._submit("start", lambda: self.receivers.start(receiver), self._opened)

    def _opened(self, _):
        self.model = replace(
            self.model,
            operation="",
            detail=_("Scan and stop casting in GNOME Network Displays"),
        )

    def _poll(self):
        if self.closed:
            return GLib.SOURCE_REMOVE
        if not self.get_mapped() or not self.is_active():
            return GLib.SOURCE_CONTINUE
        if (
            not self.model.operation
            and not self.model.legacy
            and self.stack.get_visible_child_name() == "main"
        ):
            self._submit("status", self.receivers.status, self._reported)
        return GLib.SOURCE_CONTINUE

    def _reported(self, status):
        # Adaptive polling: reset interval on activity, backoff when idle.
        if status.state != "idle":
            self._poll_interval = 3
        else:
            self._poll_interval = min(self._poll_interval + 3, self._poll_max_interval)

        # Update the timer with the new interval.
        if self.timer:
            GLib.source_remove(self.timer)
        self.timer = GLib.timeout_add_seconds(self._poll_interval, self._poll)

        self.model = self.model.reported(status)

    def _page_changed(self, *args):
        if self.stack.get_visible_child_name() == "doctor" and not self.model.checks:
            self._doctor()

    def _doctor(self, *args):
        self._submit("doctor", self._fetch_diagnostics, self._diagnosed)

    def _fetch_diagnostics(self):
        checks = tuple(self.diagnostics.check())
        commands = tuple(tuple(command) for command in self.diagnostics.plan(list(checks)))
        return checks, commands

    def _diagnosed(self, result):
        self.model = self.model.diagnosed(*result)
        self.check_text.set_text(
            "\n\n".join(
                f"[{c.status}] {c.name}\n{c.detail}"
                + (f"\n{_('Fix reference')}: {c.fix_command}" if c.fix_command else "")
                for c in self.model.checks
            )
        )

    def _confirm(self, *args):
        commands = tuple(tuple(c) for c in self.model.commands)
        if not commands or self.model.operation:
            return
        # Display exactly the argv that the graphical runner will execute, not the CLI sudo plan.
        text = "\n".join(shlex.join(privileged_command(list(c[1:]))) for c in commands)
        dialog = Adw.MessageDialog(
            transient_for=self,
            heading=_("Confirm environment fix?"),
            body=text
            + _(
                "\n\nAdministrator authorization will be required. Failures will stop immediately."
            ),
        )
        dialog.add_response("cancel", _("Cancel"))
        dialog.add_response("apply", _("Apply fix"))
        dialog.set_default_response("cancel")
        dialog.set_close_response("cancel")
        dialog.connect(
            "response",
            lambda _, response: self._apply(commands) if response == "apply" else None,
        )
        dialog.present()

    def _apply(self, commands):
        diagnostics = self.diagnostics
        self._submit(
            "fix",
            lambda: diagnostics.execute([list(c) for c in commands], graphical=True),
            self._fixed,
        )

    def _fixed(self, *args):
        self.model = replace(
            self.model,
            operation="",
            commands=(),
            detail=_("Fix completed, please re-check"),
        )

    def _render(self):
        self.empty_page.set_description(self.model.empty_description)
        self.receiver_view.set_visible_child_name("receivers" if self.model.receivers else "empty")
        busy = bool(self.model.operation)
        self.scan.set_sensitive(not busy)
        self.connect_button.set_sensitive(not busy and self.listbox.get_selected_row() is not None)
        self.disconnect.set_sensitive(not busy and not self.model.legacy)
        self.fallback.set_visible(self.model.legacy)
        self.fallback.set_sensitive(not busy)
        self.check_button.set_sensitive(not busy)
        self.fix_button.set_sensitive(not busy and bool(self.model.commands))
        self.status_label.set_text(self.model.detail)
        self.doctor_status.set_text(self.model.detail)

    def _close(self, *args):
        if self.model.operation == "fix":
            return True  # Do not abandon privileged setup while it is still running.
        self.closed = True
        if self.timer:
            GLib.source_remove(self.timer)
        self.pool.shutdown(wait=False, cancel_futures=True)
        return False


class Application(Adw.Application):
    """Use the stable ID shared with the shell extension and desktop launcher."""

    def __init__(self):
        """Build the application without performing host I/O or requiring root."""
        super().__init__(application_id=APP_ID)

    def do_activate(self):
        """Present one window and start background discovery on first activation."""
        window = self.get_active_window()
        if window is None:
            window = Window(self)
            window.present()
            window.start()
        else:
            window.present()

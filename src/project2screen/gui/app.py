"""GTK views. All host I/O runs in a serialized worker, results return through idle_add."""

import shlex
import traceback
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace

import gi

gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
from gi.repository import Adw, GLib, Gtk  # noqa: E402

from ..cast import Receiver  # noqa: E402
from ..runner import SystemRunner, privileged_command  # noqa: E402
from ..service import DiagnosticsService, default_receivers  # noqa: E402
from .model import ViewModel  # noqa: E402

APP_ID = "io.github.aquilawei.Project2Screen"


class Window(Adw.ApplicationWindow):
    """Render immutable snapshots; background callbacks never read or change GTK widgets."""

    def __init__(self, application, receivers=None, diagnostics=None):
        """Inject services for UI tests; widget construction performs no host I/O."""
        super().__init__(application=application, title="Project2Screen · 投影螢幕")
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
        page.append(Gtk.Label(label="選擇接收端", xalign=0, css_classes=["title-1"]))
        page.append(Gtk.Label(label="電視須開啟 Miracast 或 Chromecast 接收模式。", xalign=0))
        self.listbox = Gtk.ListBox(selection_mode=Gtk.SelectionMode.SINGLE, vexpand=True)
        self.listbox.connect("row-selected", lambda *_: self._render())
        scroll = Gtk.ScrolledWindow(vexpand=True, child=self.listbox)
        self.receiver_view = Gtk.Stack(vexpand=True)
        self.receiver_view.add_named(scroll, "receivers")
        self.empty_page = Adw.StatusPage(title="尚未發現接收端", icon_name="video-display-symbolic")
        self.receiver_view.add_named(self.empty_page, "empty")
        page.append(self.receiver_view)
        actions = Gtk.Box(spacing=12)
        self.scan = self._button("重新掃描", self._scan, actions)
        self.connect_button = self._button("連線", self._start, actions)
        self.disconnect = self._button("中斷", self._stop, actions)
        page.append(actions)
        self.fallback = Gtk.Button(label="開啟 GNOME Network Displays")
        self.fallback.connect("clicked", self._fallback)
        page.append(self.fallback)
        self.status_label = Gtk.Label(xalign=0, wrap=True, selectable=True)
        page.append(self.status_label)
        self.stack.add_titled(page, "main", "投影螢幕")

    def _build_doctor(self):
        doctor = self._page()
        doctor.append(Gtk.Label(label="環境檢查", xalign=0, css_classes=["title-1"]))
        self.check_text = Gtk.Label(
            label="按下檢查以取得環境資訊。", xalign=0, yalign=0, wrap=True, selectable=True
        )
        doctor.append(Gtk.ScrolledWindow(vexpand=True, child=self.check_text))
        actions = Gtk.Box(spacing=12)
        self.check_button = self._button("重新檢查", self._doctor, actions)
        self.fix_button = self._button("一鍵修正", self._confirm, actions)
        doctor.append(actions)
        self.doctor_status = Gtk.Label(xalign=0, wrap=True)
        doctor.append(self.doctor_status)
        self.stack.add_titled(doctor, "doctor", "環境檢查")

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
        """Begin asynchronous discovery after presentation; run polling only on the main page."""
        self._scan()
        self.timer = GLib.timeout_add_seconds(3, self._poll)

    def _submit(self, operation, work, accept):
        if self.model.operation or self.closed:
            return
        self.model = self.model.begin(operation)
        self._render()
        future = self.pool.submit(work)
        future.add_done_callback(lambda done: GLib.idle_add(self._complete, done, accept))

    def _complete(self, future, accept):
        if self.closed:
            return GLib.SOURCE_REMOVE
        try:
            accept(future.result())
        except Exception as error:
            # Retain traceback at the terminal UI boundary for unexpected failures.
            traceback.print_exc()
            self.model = self.model.failed(str(error))
        self._render()
        return GLib.SOURCE_REMOVE

    def _scan(self, *_):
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

    def _start(self, *_):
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
            detail="已送出連線要求，等待接收端與分享授權…",
        )

    def _stop(self, *_):
        self._submit("stop", self.receivers.stop, self._stopped)

    def _stopped(self, _):
        self.model = replace(self.model, operation="", detail="已送出停止要求，等待狀態確認…")

    def _fallback(self, *_):
        receiver = Receiver("ui", "GNOME Network Displays", "Miracast / Chromecast")
        self._submit("start", lambda: self.receivers.start(receiver), self._opened)

    def _opened(self, _):
        self.model = replace(
            self.model, operation="", detail="請在 GNOME Network Displays 掃描與停止投影"
        )

    def _poll(self):
        if self.closed:
            return GLib.SOURCE_REMOVE
        if (
            not self.model.operation
            and not self.model.legacy
            and self.stack.get_visible_child_name() == "main"
        ):
            self._submit("status", self.receivers.status, self._reported)
        return GLib.SOURCE_CONTINUE

    def _reported(self, status):
        self.model = self.model.reported(status)

    def _page_changed(self, *_):
        if self.stack.get_visible_child_name() == "doctor" and not self.model.checks:
            self._doctor()

    def _doctor(self, *_):
        diagnostics = self.diagnostics

        def check():
            checks = tuple(diagnostics.check())
            commands = tuple(tuple(command) for command in diagnostics.plan(list(checks)))
            return checks, commands

        self._submit("doctor", check, self._diagnosed)

    def _diagnosed(self, result):
        self.model = self.model.diagnosed(*result)
        self.check_text.set_text(
            "\n\n".join(
                f"[{c.status}] {c.name}\n{c.detail}"
                + (f"\n修正參考：{c.fix_command}" if c.fix_command else "")
                for c in self.model.checks
            )
        )

    def _confirm(self, *_):
        commands = tuple(tuple(c) for c in self.model.commands)
        if not commands or self.model.operation:
            return
        # Display exactly the argv that the graphical runner will execute, not the CLI sudo plan.
        text = "\n".join(shlex.join(privileged_command(list(c[1:]))) for c in commands)
        dialog = Adw.MessageDialog(
            transient_for=self,
            heading="確認修正環境？",
            body=text + "\n\n會要求管理員授權，失敗時立即停止。",
        )
        dialog.add_response("cancel", "取消")
        dialog.add_response("apply", "執行修正")
        dialog.set_default_response("cancel")
        dialog.set_close_response("cancel")
        dialog.connect(
            "response", lambda _, response: self._apply(commands) if response == "apply" else None
        )
        dialog.present()

    def _apply(self, commands):
        diagnostics = self.diagnostics
        self._submit(
            "fix",
            lambda: diagnostics.execute([list(c) for c in commands], graphical=True),
            self._fixed,
        )

    def _fixed(self, _):
        self.model = replace(self.model, operation="", commands=(), detail="修正完成，請重新檢查")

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

    def _close(self, *_):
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

#!/usr/bin/env python3
"""Switch p2s-gui to the doctor (Environment Check) tab."""

import os
import sys

# Set up environment
os.environ["GDK_BACKEND"] = "x11"
os.environ["LANG"] = "it_IT.UTF-8"
os.environ["LC_ALL"] = "it_IT.UTF-8"
os.environ["LANGUAGE"] = "it"

# Add src to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

gi = __import__("gi")
gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
from gi.repository import Adw  # noqa: E402, I001

APP_ID = "io.github.CherrugDeveloper.Project2Screen"


class SwitchApp(Adw.Application):
    def __init__(self):
        super().__init__(application_id=APP_ID)
        self.do_command = False

    def do_activate(self):
        window = self.get_active_window()
        if window:
            stack = window.stack
            stack.set_visible_child_name("doctor")
            # Trigger the doctor check
            if hasattr(window, "_doctor"):
                window._doctor()


if __name__ == "__main__":
    app = SwitchApp()
    app.run(None)

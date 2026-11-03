"""Optional GTK entry point; CLI users do not need PyGObject installed."""

import sys


def main() -> int:
    """Launch the desktop app; missing Fedora GUI dependencies produce a clear error."""
    try:
        from .app import Application
    except (ImportError, ValueError) as error:
        print(f"p2s-gui: 請安裝 python3-gobject gtk4 libadwaita：{error}", file=sys.stderr)
        return 1
    return Application().run(sys.argv)

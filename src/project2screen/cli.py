"""Console boundary for clear errors and deliberate privileged execution."""

import argparse
import json
import shlex
import sys
from dataclasses import asdict

from . import _, get_version
from .cast import CastBackend, GnomeBackend
from .doctor import doctor
from .runner import Runner, SystemRunner
from .service import DiagnosticsService, ReceiverService


def cast_flow(backend: CastBackend, stop: bool) -> None:
    """Ask for a receiver once; invalid selections fail without starting a stream."""
    if stop:
        backend.stop()
        print(
            _("Stop request sent. Older UI version requires manual stop in GNOME Network Displays")
        )
        return
    receivers = backend.discover()
    if not receivers:
        raise RuntimeError(_("No receivers found; please check TV display mode and try again"))
    for index, receiver in enumerate(receivers, 1):
        print(f"{index}. {receiver.name} [{receiver.protocol}]")
    try:
        selected = int(input(_("Select receiver number: ")))
    except ValueError as error:
        raise ValueError(_("Please enter a valid receiver number")) from error
    if not 1 <= selected <= len(receivers):
        raise ValueError(_("Receiver number out of range"))
    receiver = receivers[selected - 1]
    if receiver.uuid == "ui":
        print(
            _(
                "This version does not have a Manager control interface available; "
                "opening UI, please scan, select, and stop in the window."
            )
        )
    backend.start(receiver)
    print(_("Start request sent. Verify successful streaming on receiver and display."))


def main(
    argv: list[str] | None = None,
    *,
    runner: Runner | None = None,
    backend: CastBackend | None = None,
) -> int:
    """Convert operational failures to nonzero exit status without hiding their messages."""
    parser = argparse.ArgumentParser(
        prog="p2s", description=_("Fedora wireless display diagnostics and launcher")
    )
    parser.add_argument("--version", action="version", version=get_version())
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("doctor").add_argument("--json", action="store_true")
    setup = commands.add_parser("setup", description=_("Plan package and firewall changes"))
    setup.add_argument(
        "--dry-run", action="store_true", help=_("Show what would be done without executing")
    )
    setup.add_argument("--yes", action="store_true", help=_("Execute without prompting"))
    cast_parser = commands.add_parser("cast", description=_("Cast to a discovered receiver"))
    cast_parser.add_argument("--stop", action="store_true", help=_("Stop the current cast"))
    args = parser.parse_args(argv)
    host = runner or SystemRunner()
    try:
        return dispatch(args, host, backend)
    except (RuntimeError, ValueError, EOFError, OSError) as error:
        print(f"p2s: {error}", file=sys.stderr)
        return 1


def dispatch(args, runner: Runner, backend: CastBackend | None) -> int:
    """Keep presentation separate from the injectable checks and command plan."""
    if args.command == "cast":
        cast_flow(ReceiverService(backend or GnomeBackend(runner)), args.stop)
        return 0
    diagnostics = DiagnosticsService(runner, checker=doctor)
    checks = diagnostics.check()
    if args.command == "doctor":
        if args.json:
            print(json.dumps([asdict(c) for c in checks], ensure_ascii=False, indent=2))
        else:
            for check in checks:
                print(f"[{check.status}] {check.name}: {check.detail}")
                if check.fix_command:
                    print(f"  {_('Fix reference')}: {check.fix_command}")
        return int(any(c.status == "FAIL" for c in checks))
    commands = diagnostics.plan(checks)
    for command in commands:
        print(shlex.join(command))
    if not commands:
        print(_("No changes to apply automatically"))
    if args.dry_run:
        return 0
    if commands and (
        args.yes or input(_("Execute the above setup? [y/N] ").strip().lower() == "y")
    ):
        diagnostics.execute(commands)
    return 0

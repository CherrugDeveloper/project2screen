"""Console boundary for clear errors and deliberate privileged execution."""

import argparse
import json
import shlex
import sys
from dataclasses import asdict

from . import get_version
from .cast import CastBackend, GnomeBackend
from .doctor import doctor
from .runner import Runner, SystemRunner
from .service import DiagnosticsService, ReceiverService


def cast_flow(backend: CastBackend, stop: bool) -> None:
    """Ask for a receiver once; invalid selections fail without starting a stream."""
    if stop:
        backend.stop()
        print("停止要求已送出。舊版 UI 請在 GNOME Network Displays 手動停止。")
        return
    receivers = backend.discover()
    if not receivers:
        raise RuntimeError("未發現接收端；請確認電視投影模式與網路後重試")
    for index, receiver in enumerate(receivers, 1):
        print(f"{index}. {receiver.name} [{receiver.protocol}]")
    try:
        selected = int(input("選擇接收端編號："))
    except ValueError as error:
        raise ValueError("請輸入接收端編號") from error
    if not 1 <= selected <= len(receivers):
        raise ValueError("接收端編號超出範圍")
    receiver = receivers[selected - 1]
    if receiver.uuid == "ui":
        print("此版本尚無可用的 Manager 控制介面；將開啟 UI，請在視窗掃描、選擇與停止。")
    backend.start(receiver)
    print("已送出啟動要求；是否成功投影須在接收端與畫面確認。")


def main(
    argv: list[str] | None = None,
    *,
    runner: Runner | None = None,
    backend: CastBackend | None = None,
) -> int:
    """Convert operational failures to nonzero exit status without hiding their messages."""
    parser = argparse.ArgumentParser(prog="p2s")
    parser.add_argument("--version", action="version", version=get_version())
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("doctor").add_argument("--json", action="store_true")
    setup = commands.add_parser("setup")
    setup.add_argument("--dry-run", action="store_true")
    setup.add_argument("--yes", action="store_true")
    commands.add_parser("cast").add_argument("--stop", action="store_true")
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
                    print(f"  修正參考：{check.fix_command}")
        return int(any(c.status == "FAIL" for c in checks))
    commands = diagnostics.plan(checks)
    for command in commands:
        print(shlex.join(command))
    if not commands:
        print("沒有可自動執行的變更。")
    if args.dry_run:
        return 0
    if commands and (args.yes or input("執行以上設定？[y/N] ").strip().lower() == "y"):
        diagnostics.execute(commands)
    return 0

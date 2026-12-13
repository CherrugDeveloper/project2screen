"""Plan only package and firewall changes; user consent belongs in the CLI."""

import shlex

from . import _
from .doctor import CheckResult
from .runner import Runner


def plan(checks: list[CheckResult], runner: Runner | None = None) -> list[list[str]]:
    """Deduplicate satisfied-state remediation; manual hints never become privileged actions."""
    commands_seen: set[tuple[str, ...]] = set()
    commands: list[list[str]] = []
    for check in checks:
        args = shlex.split(check.fix_command)
        if check.status != "OK" and args[:2] in (["sudo", "dnf"], ["sudo", "firewall-cmd"]):
            if runner is not None and args[:3] == ["sudo", "dnf", "install"]:
                missing = [p for p in args[3:] if runner.run(["rpm", "-q", p]).returncode != 0]
                if not missing:
                    continue
                args = [*args[:3], *missing]
            args_tuple = tuple(args)
            if args_tuple not in commands_seen:
                commands_seen.add(args_tuple)
                commands.append(args)
    return commands


def execute(commands: list[list[str]], runner: Runner) -> None:
    """Stop at the first failed mutation so partial setup remains visible."""
    for command in commands:
        code = runner.run_interactive(command)
        if code:
            raise RuntimeError(
                _("Setup failed (exit code {code}): {command}").format(
                    code=code, command=shlex.join(command)
                )
            )

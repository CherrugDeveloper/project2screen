"""Shared synchronous APIs; graphical callers must run them off the UI thread."""

from typing import Callable

from . import _
from .cast import CastBackend, GnomeBackend, Receiver
from .doctor import CheckResult, doctor
from .runner import Runner
from .setup import execute, plan
from .status import ReceiverStatus


class ReceiverService:
    """Expose one casting API to CLI and GUI; backend failures propagate unchanged."""

    def __init__(self, backend: CastBackend):
        """Accept an injected backend to avoid system access in tests."""
        self.backend = backend

    def discover(self) -> list[Receiver]:
        """Return a scan snapshot; a receiver with UUID 'ui' requires manual UI control."""
        return self.backend.discover()

    def start(self, receiver: Receiver) -> None:
        """Request connection; portal consent and actual streaming may still fail later."""
        self.backend.start(receiver)

    def stop(self) -> None:
        """Disconnect managed streams; legacy backends may require manual UI action."""
        self.backend.stop()

    def status(self) -> ReceiverStatus:
        """Read current Manager state; unavailable or malformed replies raise RuntimeError."""
        return self.backend.status()


class DiagnosticsService:
    """Share checks and explicit setup plans without performing implicit privileged writes."""

    def __init__(self, runner: Runner, checker: Callable = doctor):
        """Inject host access and optionally the diagnostic source for presentation tests."""
        self.runner = runner
        self.checker = checker

    def check(self) -> list[CheckResult]:
        """Collect read-only evidence; failures appear in individual CheckResults."""
        return self.checker(self.runner)

    def plan(self, checks: list[CheckResult]) -> list[list[str]]:
        """Return idempotent commands; read-only package probes can fail on restricted hosts."""
        return plan(checks, self.runner)

    def execute(self, commands: list[list[str]], *, graphical: bool = False) -> None:
        """Execute only after caller consent; stop and raise on the first failed command."""
        if not graphical:
            execute(commands, self.runner)
            return
        for command in commands:
            code = self.runner.run_privileged(command[1:])
            if code:
                raise RuntimeError(
                    _("Setup failed (exit code {code}): {command}").format(
                        code=code, command=" ".join(command)
                    )
                )


def default_receivers(runner: Runner) -> ReceiverService:
    """Construct the production backend; no commands run until a service method is called."""
    return ReceiverService(GnomeBackend(runner))

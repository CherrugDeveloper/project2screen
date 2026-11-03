"""All host commands cross this injectable boundary."""

import shlex
import subprocess
from dataclasses import dataclass
from typing import Protocol


@dataclass(frozen=True)
class Result:
    """Preserve failures so diagnostics can distinguish absence from success."""

    returncode: int
    stdout: str = ""
    stderr: str = ""


class Runner(Protocol):
    """Allow fake host responses without invoking the operating system."""

    def run(self, args: list[str]) -> Result:
        """Run bounded commands; callers interpret nonzero status."""
        ...

    def run_interactive(self, args: list[str]) -> int:
        """Inherit terminal streams with no deadline; OS launch failures raise RuntimeError."""
        ...


class SystemRunner:
    """Execute argv without a shell; missing tools become diagnostic evidence."""

    def run(self, args: list[str]) -> Result:
        """Bound waits to 20 seconds; translate OS errors to failed results."""
        try:
            proc = subprocess.run(args, capture_output=True, text=True, timeout=20)
            return Result(proc.returncode, proc.stdout, proc.stderr)
        except (OSError, subprocess.TimeoutExpired) as error:
            return Result(127, stderr=str(error))

    def run_interactive(self, args: list[str]) -> int:
        """Keep sudo/dnf prompts visible and allow downloads to finish without a timeout."""
        try:
            return subprocess.run(args).returncode
        except OSError as error:
            raise RuntimeError(f"無法執行指令 {shlex.join(args)}: {error}") from error

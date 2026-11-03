"""All host commands cross this injectable boundary."""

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


class SystemRunner:
    """Execute argv without a shell; missing tools become diagnostic evidence."""

    def run(self, args: list[str]) -> Result:
        """Bound waits to 20 seconds; translate OS errors to failed results."""
        try:
            proc = subprocess.run(args, capture_output=True, text=True, timeout=20)
            return Result(proc.returncode, proc.stdout, proc.stderr)
        except (OSError, subprocess.TimeoutExpired) as error:
            return Result(127, stderr=str(error))

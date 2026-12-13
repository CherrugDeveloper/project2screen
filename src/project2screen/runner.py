"""All host commands cross this injectable boundary."""

import logging
import shlex
import subprocess
from dataclasses import dataclass
from typing import Protocol

from . import _

# Configure logger for this module; messages go to stderr by default.
_logger = logging.getLogger(__name__)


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

    def run_privileged(self, args: list[str]) -> int:
        """Authorize a graphical setup command with pkexec; failures raise RuntimeError."""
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
            raise RuntimeError(
                _("Cannot execute command {args}: {error}").format(
                    args=shlex.join(args), error=error
                )
            ) from error

    def _log_command_error(
        self,
        command: list[str],
        returncode: int,
        stdout: str,
        stderr: str,
    ) -> None:
        """Log error details for failed privileged command."""
        _logger.error(
            "run_privileged: command failed with returncode=%s, stdout=%s, stderr=%s",
            returncode,
            stdout,
            stderr,
        )

    def _build_setup_error(self, command: list[str], returncode: int, output: str) -> RuntimeError:
        """Build a formatted RuntimeError for setup command failures."""
        return RuntimeError(
            _("Setup failed (exit code {code}): {args}\n{output}").format(
                code=returncode,
                args=shlex.join(command),
                output=output,
            )
        )

    def _raise_os_error(self, command: list[str], error: OSError) -> RuntimeError:
        """Build a RuntimeError for OSError during command execution."""
        return RuntimeError(
            _("Cannot execute command {args}: {error}").format(
                args=shlex.join(command), error=error
            )
        )

    def run_privileged(self, args: list[str]) -> int:
        """Authorize without a shell; capture errors with no download deadline."""
        command = privileged_command(args)
        _logger.debug("run_privileged: executing command: %s", shlex.join(command))
        try:
            result = subprocess.run(command, capture_output=True, text=True)
        except OSError as error:
            _logger.error("run_privileged: OSError executing command: %s", error)
            raise self._raise_os_error(command, error) from error
        if result.returncode:
            output = result.stderr or result.stdout
            self._log_command_error(command, result.returncode, result.stdout, result.stderr)
            raise self._build_setup_error(command, result.returncode, output)
        _logger.debug("run_privileged: command succeeded, returncode=%s", result.returncode)
        return result.returncode


def privileged_command(args: list[str]) -> list[str]:
    """Build the exact graphical argv for preview/execution; reject unrelated operations."""
    if args[:2] == ["dnf", "install"] and len(args) > 2:
        command = ["pkexec", "/usr/bin/dnf", "-y", *args[1:]]
    elif (
        args
        and args[0] == "firewall-cmd"
        and all(arg == "--permanent" or arg.startswith("--add-port=") for arg in args[1:])
    ):
        command = ["pkexec", "/usr/bin/firewall-cmd", *args[1:]]
    else:
        raise ValueError(
            _("GUI only allows package installation and firewall port opening commands")
        )
    return command

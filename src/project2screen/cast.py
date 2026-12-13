"""Capability-detected GNOME Network Displays integration."""

import json
import logging
import sys
from dataclasses import dataclass
from typing import Protocol

from . import _
from .doctor import installed
from .runner import Runner
from .status import ReceiverStatus

# Configure logger for this module; messages go to stderr by default.
_logger = logging.getLogger(__name__)

# GNOME upstream da8f4de src/nd-sink.h:36-42, explicit states (not a numeric range).
CONNECTING_STATES = frozenset({0x50, 0x100, 0x110, 0x120})
STREAMING_STATE = 0x1000
ERROR_STATE = 0x10000
ACTIVE_STATES = CONNECTING_STATES | {STREAMING_STATE}

BUS = "org.gnome.NetworkDisplays.Manager"
PATH = "/org/gnome/NetworkDisplays/Manager"


@dataclass(frozen=True)
class Receiver:
    """Keep stable sink UUID separate from the user-facing label."""

    uuid: str
    name: str
    protocol: str


class CastBackend(Protocol):
    """Backends propagate operational errors to the CLI."""

    def discover(self) -> list[Receiver]:
        """List receivers or return an explicit UI handoff entry."""
        ...

    def start(self, receiver: Receiver) -> None:
        """Request casting; completion still requires portal and receiver consent."""
        ...

    def stop(self) -> None:
        """Stop active streams, raising if only manual UI control exists."""
        ...

    def status(self) -> ReceiverStatus:
        """Read actual connection state; unsupported managers raise RuntimeError."""
        ...


class GnomeBackend:
    """Use the upstream Manager when available, otherwise hand control to the UI."""

    def __init__(self, runner: Runner):
        """Inject all host interactions for deterministic tests."""
        self.runner = runner

    def _property(self) -> list[dict]:
        result = self.runner.run(
            ["busctl", "--user", "--json=short", "get-property", BUS, PATH, BUS, "Displays"]
        )
        if result.returncode:
            _logger.error(
                "D-Bus get-property failed: returncode=%s, stdout=%s, stderr=%s",
                result.returncode,
                result.stdout,
                result.stderr,
            )
            raise RuntimeError(result.stderr or "Manager D-Bus unavailable")
        try:
            displays = json.loads(result.stdout)["data"]
            if not isinstance(displays, list):
                raise TypeError("Displays must be an array")
            for display in displays:
                for field, expected in (
                    ("uuid", str),
                    ("display-name", str),
                    ("protocol", int),
                    ("state", int),
                ):
                    if type(display[field]["data"]) is not expected:
                        raise TypeError(f"Displays.{field} type error")
            _logger.debug("D-Bus get-property success: %d display(s) found", len(displays))
            return displays
        except (KeyError, TypeError, json.JSONDecodeError) as error:
            _logger.error(
                "D-Bus Manager response parse error: raw_output=%s, error=%s",
                result.stdout,
                error,
            )
            raise RuntimeError(
                _("D-Bus Manager response analysis error: {error}").format(error=error)
            ) from error

    def discover(self) -> list[Receiver]:
        """Probe interface first; only absence uses UI fallback, malformed replies fail."""
        result = self.runner.run(
            ["gdbus", "introspect", "--session", "--dest", BUS, "--object-path", PATH]
        )
        if result.returncode or "StartStream" not in result.stdout:
            return [
                Receiver(
                    "ui",
                    _("GNOME Network Displays UI (in window scan and select)"),
                    "Miracast / Chromecast",
                )
            ]
        displays = self._property()
        try:
            return [
                Receiver(
                    d["uuid"]["data"],
                    d["display-name"]["data"],
                    {1: "Miracast P2P", 2: "Miracast MICE", 3: "Chromecast"}.get(
                        d["protocol"]["data"], "Unknown"
                    ),
                )
                for d in displays
            ]
        except (KeyError, TypeError, json.JSONDecodeError) as error:
            raise RuntimeError(
                _("D-Bus Manager response analysis error: {error}").format(error=error)
            ) from error

    def _call(self, method: str, value: str) -> None:
        result = self.runner.run(["busctl", "--user", "call", BUS, PATH, BUS, method, "s", value])
        if result.returncode:
            raise RuntimeError(result.stderr or result.stdout or f"{method} failed")

    def start(self, receiver: Receiver) -> None:
        """Activate the desktop entry; later GUI failures remain visible in its UI."""
        if receiver.uuid != "ui":
            self._call("StartStream", receiver.uuid)
            return
        rpm = installed(self.runner.run(["rpm", "-q", "gnome-network-displays"]))
        flatpak = installed(self.runner.run(["flatpak", "info", "org.gnome.NetworkDisplays"]))
        if not (rpm or flatpak):
            raise RuntimeError(
                _("GNOME Network Displays not installed; run 'p2s setup --dry-run' first")
            )
        # Desktop activation returns immediately; later GUI failures remain visible in the UI.
        result = self.runner.run(["gtk-launch", "org.gnome.NetworkDisplays"])
        if result.returncode:
            raise RuntimeError(result.stderr or _("Cannot launch projection UI"))

    def stop(self) -> None:
        """Stop upstream transient stream units; older UI builds require manual disconnect."""
        displays = self._property()
        active = [d for d in displays if d["state"]["data"] in ACTIVE_STATES]
        for display in active:
            self._call(
                "StopStream",
                f"gnome-network-displays-stream-{display['uuid']['data']}.service",
            )

    def status(self) -> ReceiverStatus:
        """Prefer streaming, then connecting, then errors when multiple sinks are present."""
        displays = self._property()
        for states, label in (
            ({STREAMING_STATE}, "streaming"),
            (CONNECTING_STATES, "connecting"),
            ({ERROR_STATE}, "error"),
        ):
            for display in displays:
                if display["state"]["data"] in states:
                    return ReceiverStatus(
                        label,
                        Receiver(
                            display["uuid"]["data"],
                            display["display-name"]["data"],
                            {1: "Miracast P2P", 2: "Miracast MICE", 3: "Chromecast"}.get(
                                display["protocol"]["data"], "Unknown"
                            ),
                        ),
                    )
        if any(d["state"]["data"] not in {0, *ACTIVE_STATES, ERROR_STATE} for d in displays):
            raise RuntimeError(_("Unknown receiver state returned by Manager"))
        return ReceiverStatus()

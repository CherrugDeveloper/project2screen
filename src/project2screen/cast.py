"""Capability-detected GNOME Network Displays integration."""

import json
import logging
import time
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

# Cache configuration: 1 second TTL for D-Bus queries to reduce process spawning overhead.
_CACHE_TTL = 1.0

# Cache for package installation status (rpm/flatpak checks).
# Longer TTL since package installation status rarely changes during a session.
_PACKAGE_CACHE_TTL = 60.0

# Mapping of protocol IDs to human-readable names.
PROTOCOL_NAMES = {
    1: "Miracast P2P",
    2: "Miracast MICE",
    3: "Chromecast",
}


def protocol_name(protocol_id: int) -> str:
    """Convert protocol ID to human-readable name."""
    return PROTOCOL_NAMES.get(protocol_id, "Unknown")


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


def _validate_display_field(display: dict, field: str, expected_type: type) -> None:
    """Validate that a display field has the expected type.

    Raises:
        KeyError: If the field is missing from the display.
        TypeError: If the field structure is malformed or has wrong type.
    """
    if field not in display:
        raise KeyError(field)
    if not isinstance(display[field], dict) or "data" not in display[field]:
        raise TypeError(f"Display.{field} missing data field")
    if type(display[field]["data"]) is not expected_type:
        raise TypeError(f"Display.{field} type error: expected {expected_type.__name__}")


def _validate_displays(displays: list) -> None:
    """Validate the structure of a displays list from D-Bus.

    Raises:
        TypeError: If displays structure is invalid.
    """
    if not isinstance(displays, list):
        raise TypeError("Displays must be an array")

    for display_idx, display in enumerate(displays):
        for field, expected_type in (
            ("uuid", str),
            ("display-name", str),
            ("protocol", int),
            ("state", int),
        ):
            try:
                _validate_display_field(display, field, expected_type)
            except (KeyError, TypeError) as e:
                raise type(e)(f"Display {display_idx}: {e}") from e


def _create_receiver_from_display(display: dict) -> Receiver:
    """Create a Receiver object from a D-Bus display dictionary."""
    return Receiver(
        display["uuid"]["data"],
        display["display-name"]["data"],
        protocol_name(display["protocol"]["data"]),
    )


class GnomeBackend:
    """Use the upstream Manager when available, otherwise hand control to the UI."""

    def __init__(self, runner: Runner):
        """Inject all host interactions for deterministic tests."""
        self.runner = runner
        # Cache for D-Bus property queries to reduce subprocess spawning overhead.
        self._displays_cache: list[dict] | None = None
        self._cache_time: float = 0.0
        # Cache for package installation checks (rpm/flatpak).
        self._package_cache: dict[tuple[str, ...], bool] = {}
        self._package_cache_time: float = 0.0

    def _check_package(self, package_cmd: list[str]) -> bool:
        """Check if a package is installed with caching."""
        cache_key = tuple(package_cmd)
        now = time.time()
        cache_age = now - self._package_cache_time

        if cache_key in self._package_cache and cache_age < _PACKAGE_CACHE_TTL:
            _logger.debug("Package cache hit for %s", package_cmd)
            return self._package_cache[cache_key]

        result = installed(self.runner.run(list(package_cmd)))
        self._package_cache[cache_key] = result
        self._package_cache_time = now
        _logger.debug("Package cache miss for %s, result: %s", package_cmd, result)
        return result

    def _cached_property(self, cache: list[dict] | None, cache_time: float, ttl: float) -> bool:
        """Check if cache is still valid."""
        if cache is None:
            return False
        now = time.time()
        return (now - cache_time) < ttl

    def _property(self) -> list[dict]:
        """Query D-Bus for displays with caching."""
        # Check cache first to avoid unnecessary subprocess calls.
        if self._cached_property(self._displays_cache, self._cache_time, _CACHE_TTL):
            _logger.debug("D-Bus cache hit, returning cached displays")
            return self._displays_cache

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
            _validate_displays(displays)
            _logger.debug("D-Bus get-property success: %d display(s) found", len(displays))
            # Update cache with fresh data.
            self._displays_cache = displays
            self._cache_time = time.time()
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
            return [_create_receiver_from_display(d) for d in displays]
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
        # Use cached package checks instead of re-running rpm/flatpak commands.
        rpm = self._check_package(["rpm", "-q", "gnome-network-displays"])
        flatpak = self._check_package(["flatpak", "info", "org.gnome.NetworkDisplays"])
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
        status_mapping = [
            ({STREAMING_STATE}, "streaming"),
            (CONNECTING_STATES, "connecting"),
            ({ERROR_STATE}, "error"),
        ]

        for states, label in status_mapping:
            for display in displays:
                if display["state"]["data"] in states:
                    return ReceiverStatus(
                        label,
                        _create_receiver_from_display(display),
                    )

        valid_states = {0, *ACTIVE_STATES, ERROR_STATE}
        if any(display["state"]["data"] not in valid_states for display in displays):
            raise RuntimeError(_("Unknown receiver state returned by Manager"))
        return ReceiverStatus()

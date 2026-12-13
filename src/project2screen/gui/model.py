"""Pure immutable presentation state: no GTK, threads or system access."""

from dataclasses import dataclass, replace

from .. import _
from ..cast import Receiver
from ..doctor import CheckResult
from ..status import ReceiverStatus


class OperationDetail:
    """Centralized operation detail messages to avoid duplication."""

    @staticmethod
    def get(operation: str, current_detail: str = "") -> str:
        """Get the detail text for a given operation."""
        details = {
            "scan": _("Scanning…"),
            "start": _("Connecting…"),
            "stop": _("Disconnecting…"),
            "doctor": _("Checking…"),
            "fix": _("Waiting for authorization and fix completion…"),
            "status": current_detail,
        }
        return details[operation]

    @staticmethod
    def get_status(state: str, receiver_name: str | None = None) -> str:
        """Get the status detail text for a given state."""
        details = {
            "idle": _("Disconnected"),
            "connecting": _("Connecting"),
            "streaming": _("Streaming"),
            "error": _("Error"),
        }
        result = details[state]
        if receiver_name:
            result += f": {receiver_name}"
        return result

    @staticmethod
    def get_legacy_detail(has_receivers: bool) -> str:
        """Get the detail message for legacy manager unavailability."""
        if has_receivers:
            return _("NetworkManager interface unavailable, open GNOME Network Displays")
        return _("Receiver not found, please rescan")

    @staticmethod
    def get_disconnected_message() -> str:
        """Get the default disconnected message."""
        return _("Disconnected")


def _get_discovered_detail(is_legacy: bool, has_receivers: bool) -> str:
    """Get the detail message for discovered receivers."""
    if is_legacy:
        return OperationDetail.get_legacy_detail(has_receivers)
    if has_receivers:
        return _("Please select a receiver")
    return _("Receiver not found, please rescan")


@dataclass(frozen=True)
class ViewModel:
    """Replace snapshots on the UI thread instead of sharing mutable worker state."""

    receivers: tuple[Receiver, ...] = ()
    checks: tuple[CheckResult, ...] = ()
    commands: tuple[tuple[str, ...], ...] = ()
    operation: str = ""
    state: str = "idle"
    detail: str = OperationDetail.get_disconnected_message()
    legacy: bool = False

    @property
    def empty_description(self) -> str:
        """Explain how to retry empty discovery instead of leaving an unexplained blank list."""
        return "" if self.receivers else _("No receivers found, enable TV display mode and rescan")

    def begin(self, operation: str) -> "ViewModel":
        """Disable overlapping operations; the caller must wait for the current result."""
        if self.operation:
            raise RuntimeError(_("Operation still in progress"))
        detail = OperationDetail.get(operation, self.detail)
        return replace(self, operation=operation, detail=detail)

    def discovered(self, receivers: tuple[Receiver, ...]) -> "ViewModel":
        """Separate the explicit legacy UI handoff from actual discovered receivers."""
        is_legacy = any(r.uuid == "ui" for r in receivers)
        visible_receivers = tuple(r for r in receivers if r.uuid != "ui")
        has_receivers = bool(visible_receivers)
        detail = _get_discovered_detail(is_legacy, has_receivers)
        return replace(
            self,
            operation="",
            receivers=visible_receivers,
            legacy=is_legacy,
            state="idle",
            detail=detail,
        )

    def diagnosed(
        self, checks: tuple[CheckResult, ...], commands: tuple[tuple[str, ...], ...]
    ) -> "ViewModel":
        """Only a completed diagnostic result enables remediation confirmation."""
        return replace(
            self, operation="", checks=checks, commands=commands, detail=_("Check completed")
        )

    def reported(self, status: ReceiverStatus) -> "ViewModel":
        """Use backend evidence for streaming, never optimistic local state."""
        name = status.receiver.name if status.receiver else None
        detail = OperationDetail.get_status(status.state, name)
        return replace(self, operation="", state=status.state, detail=detail)

    def failed(self, message: str) -> "ViewModel":
        """Expose errors while re-enabling retry; no backend exception disappears silently."""
        return replace(
            self, operation="", state="error", detail=_("Error: {message}").format(message=message)
        )

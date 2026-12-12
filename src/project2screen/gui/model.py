"""Pure immutable presentation state: no GTK, threads or system access."""

from dataclasses import dataclass, replace

from .. import _
from ..cast import Receiver
from ..doctor import CheckResult
from ..status import ReceiverStatus


@dataclass(frozen=True)
class ViewModel:
    """Replace snapshots on the UI thread instead of sharing mutable worker state."""

    receivers: tuple[Receiver, ...] = ()
    checks: tuple[CheckResult, ...] = ()
    commands: tuple[tuple[str, ...], ...] = ()
    operation: str = ""
    state: str = "idle"
    detail: str = _("Non connesso")
    legacy: bool = False

    @property
    def empty_description(self) -> str:
        """Explain how to retry empty discovery instead of leaving an unexplained blank list."""
        return "" if self.receivers else _("Nessun ricevitore trovato, abilitare la modalità display della TV e ripetere la scansione")

    def begin(self, operation: str) -> "ViewModel":
        """Disable overlapping operations; the caller must wait for the current result."""
        if self.operation:
            raise RuntimeError(_("Operazione ancora in corso"))
        text = {
            "scan": _("Scansione in corso…"),
            "start": _("Connessione in corso…"),
            "stop": _("Disconnessione in corso…"),
            "doctor": _("Controllo in corso…"),
            "fix": _("Attesa autorizzazione e completamento correzione…"),
            "status": self.detail,
        }
        return replace(self, operation=operation, detail=text[operation])

    def discovered(self, receivers: tuple[Receiver, ...]) -> "ViewModel":
        """Separate the explicit legacy UI handoff from actual discovered receivers."""
        legacy = any(r.uuid == "ui" for r in receivers)
        return replace(
            self,
            operation="",
            receivers=tuple(r for r in receivers if r.uuid != "ui"),
            legacy=legacy,
            state="idle",
            detail=_(
                "Legacy o Manager non disponibile, aprire operazione GND"
            )
            if legacy
            else _("Seleziona un ricevitore")
            if receivers
            else _("Ricevitore non trovato, ripeti la scansione"),
        )

    def diagnosed(
        self, checks: tuple[CheckResult, ...], commands: tuple[tuple[str, ...], ...]
    ) -> "ViewModel":
        """Only a completed diagnostic result enables remediation confirmation."""
        return replace(self, operation="", checks=checks, commands=commands, detail=_("Controllo completato"))

    def reported(self, status: ReceiverStatus) -> "ViewModel":
        """Use backend evidence for streaming, never optimistic local state."""
        text = {
            "idle": _("Non connesso"),
            "connecting": _("Connessione"),
            "streaming": _("Streaming"),
            "error": _("Errore"),
        }
        detail = text[status.state]
        if status.receiver:
            detail += f": {status.receiver.name}"
        return replace(self, operation="", state=status.state, detail=detail)

    def failed(self, message: str) -> "ViewModel":
        """Expose errors while re-enabling retry; no backend exception disappears silently."""
        return replace(self, operation="", state="error", detail=f"Errore: {message}")
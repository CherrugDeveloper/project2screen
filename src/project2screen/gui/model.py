"""Pure immutable presentation state: no GTK, threads or system access."""

from dataclasses import dataclass, replace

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
    detail: str = "尚未連線"
    legacy: bool = False

    @property
    def empty_description(self) -> str:
        """Explain how to retry empty discovery instead of leaving an unexplained blank list."""
        return "" if self.receivers else "尚未發現接收端，請確認電視已開啟投影模式並按重新掃描"

    def begin(self, operation: str) -> "ViewModel":
        """Disable overlapping operations; the caller must wait for the current result."""
        if self.operation:
            raise RuntimeError("目前操作尚未完成")
        text = {
            "scan": "掃描中…",
            "start": "連線中…",
            "stop": "中斷中…",
            "doctor": "檢查中…",
            "fix": "等待授權與修正完成…",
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
            detail="舊版或 Manager 不可用，請開啟 GND 操作"
            if legacy
            else "請選擇接收端"
            if receivers
            else "尚未找到接收端，請重新掃描",
        )

    def diagnosed(
        self, checks: tuple[CheckResult, ...], commands: tuple[tuple[str, ...], ...]
    ) -> "ViewModel":
        """Only a completed diagnostic result enables remediation confirmation."""
        return replace(self, operation="", checks=checks, commands=commands, detail="環境檢查完成")

    def reported(self, status: ReceiverStatus) -> "ViewModel":
        """Use backend evidence for streaming, never optimistic local state."""
        text = {"idle": "尚未連線", "connecting": "連線中", "streaming": "投影中", "error": "錯誤"}
        detail = text[status.state]
        if status.receiver:
            detail += f"：{status.receiver.name}"
        return replace(self, operation="", state=status.state, detail=detail)

    def failed(self, message: str) -> "ViewModel":
        """Expose errors while re-enabling retry; no backend exception disappears silently."""
        return replace(self, operation="", state="error", detail=f"錯誤：{message}")

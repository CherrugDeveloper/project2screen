"""Immutable casting status shared by backends and presentation layers."""

from dataclasses import dataclass
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .cast import Receiver


@dataclass(frozen=True)
class ReceiverStatus:
    """Report Manager evidence, never infer successful streaming from a start request."""

    state: str = "idle"
    receiver: "Receiver | None" = None

import pytest

from project2screen.cast import Receiver
from project2screen.doctor import CheckResult
from project2screen.gui.model import ViewModel
from project2screen.status import ReceiverStatus


def test_scan_begin_displays_scanning_state():
    assert ViewModel().begin("scan").detail == "Scansione in corso…"


def test_model_prevents_overlapping_background_operations():
    with pytest.raises(RuntimeError, match="Operazione ancora in corso"):
        ViewModel(operation="scan").begin("doctor")


def test_discovered_legacy_entry_is_not_presented_as_receiver():
    assert ViewModel().discovered((Receiver("ui", "GND", "Miracast"),)).receivers == ()


def test_discovered_legacy_entry_enables_handoff_prompt():
    assert ViewModel().discovered((Receiver("ui", "GND", "Miracast"),)).legacy


def test_successful_rescan_clears_legacy_mode():
    assert not ViewModel(legacy=True).discovered((Receiver("tv", "TV", "Chromecast"),)).legacy


def test_diagnostics_result_retains_confirmation_plan():
    checks = (CheckResult("GND", "FAIL", ""),)
    commands = (("sudo", "dnf", "install", "gnome-network-displays"),)
    assert ViewModel(operation="doctor").diagnosed(checks, commands).commands == commands




def test_failed_operation_releases_busy_state_for_retry():
    assert ViewModel(operation="start").failed("denied").operation == ""


def test_failed_operation_preserves_error_message():
    assert ViewModel().failed("denied").detail == "Errore: denied"


def test_start_request_alone_does_not_claim_streaming():
    assert ViewModel().begin("start").state != "streaming"


def test_empty_receiver_list_provides_actionable_discovery_hint():
    assert ViewModel().discovered(()).empty_description == (
        "Nessun ricevitore trovato, abilitare la modalità display della TV e ripetere la scansione"
    )


def test_populated_receiver_list_hides_empty_state():
    assert ViewModel().discovered((Receiver("tv", "TV", "Chromecast"),)).empty_description == ""

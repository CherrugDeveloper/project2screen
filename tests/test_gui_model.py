import pytest

from project2screen.cast import Receiver
from project2screen.doctor import CheckResult
from project2screen.gui.model import OperationDetail, ViewModel


def test_scan_begin_displays_scanning_state():
    assert ViewModel().begin("scan").detail == "Scansione…"


def test_model_prevents_overlapping_background_operations():
    with pytest.raises(RuntimeError, match="Operazione in corso"):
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
        "Nessun ricevitore trovato: abilita la modalità schermo TV e ripeti la scansione"
    )


def test_populated_receiver_list_hides_empty_state():
    assert ViewModel().discovered((Receiver("tv", "TV", "Chromecast"),)).empty_description == ""


# Tests for OperationDetail.get_status() - lines 30-39 missing in coverage
@pytest.mark.parametrize(
    "state,expected",
    [
        ("idle", "Sconnesso"),
        ("connecting", "Connessione in corso"),
        ("streaming", "Streaming in corso"),
        ("error", "Errore"),
    ],
)
def test_operation_detail_get_status_returns_correct_detail(state, expected):
    assert OperationDetail.get_status(state) == expected


def test_operation_detail_get_status_with_receiver_name():
    result = OperationDetail.get_status("idle", "Televisore")
    assert result == "Sconnesso: Televisore"


def test_operation_detail_get_status_connecting_with_name():
    result = OperationDetail.get_status("connecting", "TV")
    assert result == "Connessione in corso: TV"


def test_operation_detail_get_status_streaming_with_name():
    result = OperationDetail.get_status("streaming", "Proiettore")
    assert result == "Streaming in corso: Proiettore"


def test_operation_detail_get_status_error_with_name():
    result = OperationDetail.get_status("error", "Receiver")
    assert result == "Errore: Receiver"


# Tests for OperationDetail.get_legacy_detail() - line 45 missing in coverage
def test_legacy_detail_returns_message_when_receivers_available():
    assert OperationDetail.get_legacy_detail(True) == (
        "Interfaccia NetworkManager non disponibile, apri GNOME Network Displays"
    )


def test_legacy_detail_returns_hint_when_no_receivers():
    assert OperationDetail.get_legacy_detail(False) == "Ricevitore non trovato: ripeti la scansione"


# Tests for ViewModel.reported() - lines 112-114 missing in coverage
def test_reported_updates_state_and_detail_for_idle():
    from project2screen.status import ReceiverStatus

    receiver = Receiver("tv", "TV", "Miracast")
    status = ReceiverStatus(state="idle", receiver=receiver)
    model = ViewModel().reported(status)
    assert model.state == "idle"
    assert model.detail == "Sconnesso: TV"


def test_reported_updates_state_for_connecting():
    from project2screen.status import ReceiverStatus

    receiver = Receiver("tv", "TV", "Miracast")
    status = ReceiverStatus(state="connecting", receiver=receiver)
    model = ViewModel().reported(status)
    assert model.state == "connecting"
    assert model.detail == "Connessione in corso: TV"


def test_reported_updates_state_for_streaming():
    from project2screen.status import ReceiverStatus

    receiver = Receiver("tv", "TV", "Miracast")
    status = ReceiverStatus(state="streaming", receiver=receiver)
    model = ViewModel().reported(status)
    assert model.state == "streaming"
    assert model.detail == "Streaming in corso: TV"


def test_reported_updates_state_for_error():
    from project2screen.status import ReceiverStatus

    receiver = Receiver("tv", "TV", "Miracast")
    status = ReceiverStatus(state="error", receiver=receiver)
    model = ViewModel().reported(status)
    assert model.state == "error"
    assert model.detail == "Errore: TV"


def test_reported_without_receiver_shows_idle():
    from project2screen.status import ReceiverStatus

    status = ReceiverStatus(state="idle", receiver=None)
    model = ViewModel().reported(status)
    assert model.state == "idle"
    assert model.detail == "Sconnesso"


def test_reported_without_receiver_shows_connecting():
    from project2screen.status import ReceiverStatus

    status = ReceiverStatus(state="connecting", receiver=None)
    model = ViewModel().reported(status)
    assert model.state == "connecting"
    assert model.detail == "Connessione in corso"

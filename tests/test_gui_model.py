import pytest

from project2screen.cast import Receiver
from project2screen.doctor import CheckResult
from project2screen.gui.model import ViewModel
from project2screen.status import ReceiverStatus


def test_scan_begin_displays_scanning_state():
    assert ViewModel().begin("scan").detail == "掃描中…"


def test_model_prevents_overlapping_background_operations():
    with pytest.raises(RuntimeError, match="尚未完成"):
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


@pytest.mark.parametrize(
    "state, text",
    [
        ("idle", "尚未連線"),
        ("connecting", "連線中"),
        ("streaming", "投影中"),
        ("error", "錯誤"),
    ],
)
def test_backend_evidence_drives_status_label(state, text):
    assert ViewModel().reported(ReceiverStatus(state)).detail == text


def test_backend_status_names_current_receiver():
    assert (
        ViewModel().reported(ReceiverStatus("streaming", Receiver("sink", "TV", "Miracast"))).detail
        == "投影中：TV"
    )


def test_failed_operation_releases_busy_state_for_retry():
    assert ViewModel(operation="start").failed("denied").operation == ""


def test_failed_operation_preserves_error_message():
    assert ViewModel().failed("denied").detail == "錯誤：denied"


def test_start_request_alone_does_not_claim_streaming():
    assert ViewModel().begin("start").state != "streaming"


def test_empty_receiver_list_provides_actionable_discovery_hint():
    assert ViewModel().discovered(()).empty_description == (
        "尚未發現接收端，請確認電視已開啟投影模式並按重新掃描"
    )


def test_populated_receiver_list_hides_empty_state():
    assert ViewModel().discovered((Receiver("tv", "TV", "Chromecast"),)).empty_description == ""

from unittest.mock import Mock

import pytest

from project2screen.doctor import (
    CheckResult,
    doctor,
    has_p2p_device,
    installed,
    port_allowed,
    probe,
    supports_p2p,
)
from project2screen.runner import Result
from project2screen.setup import execute, plan


@pytest.mark.parametrize(
    "output, expected",
    [
        ("Supported interface modes:\n\t * managed\n\t * P2P-client\n", True),
        ("Supported interface modes:\n * P2P-GO\n", True),
        ("Supported interface modes:\n * managed\nOther: P2P-client", False),
    ],
)
def test_iw_modes_report_only_actual_p2p_support(output, expected):
    assert supports_p2p(output) is expected


@pytest.mark.parametrize("output, expected", [("wifi\nwifi-p2p\n", True), ("wifi\n", False)])
def test_nmcli_types_identify_p2p_device(output, expected):
    assert has_p2p_device(output) is expected


@pytest.mark.parametrize(
    "result, expected",
    [
        (Result(0, "gnome-network-displays-1"), True),
        (Result(0, "ID: org.gnome.NetworkDisplays"), True),
        (Result(0, "Factory Details: x264enc"), True),
        (Result(1, "not installed"), False),
        (Result(127, stderr="missing"), False),
        (Result(0), False),
    ],
)
def test_package_and_gstreamer_availability_requires_successful_output(result, expected):
    assert installed(result) is expected


@pytest.mark.parametrize(
    "output, expected",
    [
        ("7236/tcp 7250/tcp", True),
        ("7200-7300/tcp", True),
        ("7236/udp", False),
        ("17236/tcp", False),
        ("", False),
    ],
)
def test_firewalld_port_parser_respects_protocol_and_ranges(output, expected):
    assert port_allowed(output, "7236/tcp") is expected


@pytest.mark.parametrize(
    "result, severity, expected",
    [
        (Result(0, "yes"), "FAIL", "OK"),
        (Result(0, "no"), "FAIL", "FAIL"),
        (Result(1, stderr="denied"), "WARN", "WARN"),
    ],
)
def test_probe_classifies_evidence_and_command_failure(result, severity, expected):
    runner = Mock()
    runner.run.return_value = result
    assert probe(runner, "test", ["tool"], "yes".__eq__, "fix", severity).status == expected


def test_setup_satisfied_system_has_empty_plan():
    assert plan([CheckResult("installed", "OK", "", "sudo dnf install iw")]) == []


def test_setup_deduplicates_package_remediation():
    assert plan(
        [
            CheckResult("a", "FAIL", "", "sudo dnf install iw"),
            CheckResult("b", "WARN", "", "sudo dnf install iw"),
        ]
    ) == [["sudo", "dnf", "install", "iw"]]


def test_setup_excludes_manual_service_hints():
    assert plan([CheckResult("a", "FAIL", "", "sudo systemctl start NetworkManager")]) == []


def test_setup_executes_mutations_only_through_interactive_runner():
    runner = Mock()
    runner.run.return_value = Result(0)
    runner.run_interactive.return_value = 0
    execute([["sudo", "dnf", "install", "iw"]], runner)
    assert runner.method_calls == [("run_interactive", (["sudo", "dnf", "install", "iw"],), {})]


def test_setup_interactive_failure_reports_exit_code_and_command():
    runner = Mock()
    runner.run.return_value = Result(0)
    runner.run_interactive.return_value = 42
    with pytest.raises(RuntimeError, match="codice di uscita 42.*sudo dnf install iw"):
        execute([["sudo", "dnf", "install", "iw"]], runner)


def test_doctor_missing_tools_reports_required_checks_as_failures():
    runner = Mock()
    runner.run.return_value = Result(127, stderr="missing")
    assert [c.status for c in doctor(runner, "x11")] == [
        "FAIL",
        "FAIL",
        "FAIL",
        "FAIL",
        "FAIL",
        "FAIL",
        "FAIL",
        "FAIL",
        "WARN",
        "WARN",
        "WARN",
        "WARN",
        "WARN",
        "WARN",
        "FAIL",
    ]


def test_doctor_supported_host_reports_required_checks_ok():
    runner = Mock()
    runner.run.side_effect = [
        Result(0, "Supported interface modes:\n * P2P-client\n"),
        Result(0, "wifi-p2p"),
        Result(0, "connected"),
        Result(0, "(['p2p'],)"),
        Result(0, "gnome-network-displays"),
        Result(1),
        Result(0, "Factory Details"),
        Result(1),
        Result(1),
        Result(1),
        Result(0, "Factory Details"),
        Result(0, "Factory Details"),
        Result(0, "7236/tcp 7250/tcp"),
        Result(0, "7236/tcp 7250/tcp"),
        Result(0, "org.freedesktop.portal.ScreenCast"),
    ]
    assert [c.status for c in doctor(runner, "wayland")] == [
        "OK",
        "OK",
        "OK",
        "OK",
        "OK",
        "OK",
        "OK",
        "OK",
        "OK",
        "OK",
        "OK",
        "OK",
        "WARN",
        "OK",
        "OK",
    ]


def test_setup_fully_satisfied_doctor_produces_no_commands():
    assert plan([CheckResult("a", "OK", ""), CheckResult("RTP UDP", "WARN", "negotiated")]) == []


def test_setup_does_not_reinstall_present_packages_for_capability_failure():
    runner = Mock()
    runner.run.return_value = Result(0, "iw-installed")
    assert plan([CheckResult("P2P", "FAIL", "unsupported", "sudo dnf install iw")], runner) == []


def test_denied_supplicant_probe_warns_instead_of_claiming_unsupported():
    runner = Mock()
    runner.run.return_value = Result(1, stderr="AccessDenied")
    assert probe(runner, "P2P", ["gdbus"], bool, "sudo dnf install wpa_supplicant").status == "WARN"

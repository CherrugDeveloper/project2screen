import json
from unittest.mock import Mock

import pytest

from project2screen.cast import GnomeBackend, Receiver
from project2screen.doctor import CheckResult
from project2screen.runner import Result
from project2screen.service import DiagnosticsService, ReceiverService
from project2screen.status import ReceiverStatus


@pytest.mark.parametrize(
    "raw, expected",
    [
        (0, "idle"),
        (0x50, "connecting"),
        (0x100, "connecting"),
        (0x110, "connecting"),
        (0x120, "connecting"),
        (0x1000, "streaming"),
        (0x10000, "error"),
    ],
)
def test_manager_status_maps_documented_sink_states(raw, expected):
    runner = Mock()
    runner.run.return_value = Result(
        0,
        json.dumps(
            {
                "data": [
                    {
                        "uuid": {"data": "sink"},
                        "display-name": {"data": "TV"},
                        "protocol": {"data": 3},
                        "state": {"data": raw},
                    }
                ]
            }
        ),
    )
    assert ReceiverService(GnomeBackend(runner)).status().state == expected


def test_service_status_includes_current_receiver():
    backend = Mock()
    backend.status.return_value = ReceiverStatus("streaming", Receiver("sink", "TV", "Chromecast"))
    assert ReceiverService(backend).status().receiver == Receiver("sink", "TV", "Chromecast")


def test_service_discover_delegates_to_backend():
    backend = Mock()
    backend.discover.return_value = []
    assert ReceiverService(backend).discover() == []


def test_service_start_delegates_to_backend():
    backend = Mock()
    receiver = Receiver("sink", "TV", "Miracast")
    ReceiverService(backend).start(receiver)
    backend.start.assert_called_once_with(receiver)


def test_service_stop_delegates_to_backend():
    backend = Mock()
    ReceiverService(backend).stop()
    backend.stop.assert_called_once_with()


def test_service_status_does_not_hide_backend_errors():
    backend = Mock()
    backend.status.side_effect = RuntimeError("unavailable")
    with pytest.raises(RuntimeError, match="unavailable"):
        ReceiverService(backend).status()


def test_diagnostics_check_uses_injected_source():
    runner = Mock()
    checks = [CheckResult("test", "OK", "")]
    service = DiagnosticsService(runner, checker=Mock(return_value=checks))
    assert service.check() == checks


def test_diagnostics_plan_skips_satisfied_checks():
    assert DiagnosticsService(Mock()).plan([CheckResult("test", "OK", "")]) == []


def test_diagnostics_execute_keeps_cli_interactive_execution():
    runner = Mock()
    runner.run_interactive.return_value = 0
    DiagnosticsService(runner).execute([["sudo", "dnf", "install", "iw"]])
    runner.run_interactive.assert_called_once_with(["sudo", "dnf", "install", "iw"])


def test_gui_diagnostics_execute_uses_privileged_runner():
    runner = Mock()
    runner.run_privileged.return_value = 0
    DiagnosticsService(runner).execute([["sudo", "dnf", "install", "iw"]], graphical=True)
    assert runner.method_calls == [("run_privileged", (["dnf", "install", "iw"],), {})]


def test_gui_diagnostics_execute_stops_after_authorization_failure():
    runner = Mock()
    runner.run_privileged.return_value = 126
    with pytest.raises(RuntimeError, match="Configurazione fallita.*codice di uscita 126"):
        DiagnosticsService(runner).execute(
            [["sudo", "dnf", "install", "iw"], ["sudo", "dnf", "install", "other"]], graphical=True
        )
    runner.run_privileged.assert_called_once_with(["dnf", "install", "iw"])


def test_manager_unknown_state_is_reported_instead_of_assumed_idle():
    runner = Mock()
    runner.run.return_value = Result(
        0,
        json.dumps(
            {
                "data": [
                    {
                        "uuid": {"data": "sink"},
                        "display-name": {"data": "TV"},
                        "protocol": {"data": 3},
                        "state": {"data": 999},
                    }
                ]
            }
        ),
    )
    with pytest.raises(RuntimeError, match="Stato ricevitore sconosciuto restituito dal Manager"):
        ReceiverService(GnomeBackend(runner)).status()


def test_default_receivers():
    from project2screen.service import default_receivers

    runner = Mock()
    service = default_receivers(runner)
    assert isinstance(service, ReceiverService)

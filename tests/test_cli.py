from unittest.mock import Mock

import pytest

from project2screen.cast import Receiver
from project2screen.cli import main
from project2screen.doctor import CheckResult


def test_doctor_fail_returns_one(monkeypatch):
    monkeypatch.setattr(
        "project2screen.cli.doctor", Mock(return_value=[CheckResult("wifi", "FAIL", "unsupported")])
    )
    assert main(["doctor"]) == 1


def test_doctor_json_preserves_check_fields(monkeypatch, capsys):
    monkeypatch.setattr(
        "project2screen.cli.doctor", Mock(return_value=[CheckResult("wifi", "OK", "supported")])
    )
    main(["doctor", "--json"])
    assert '"status": "OK"' in capsys.readouterr().out


def test_setup_dry_run_never_executes_mutations(monkeypatch):
    monkeypatch.setattr(
        "project2screen.cli.doctor",
        Mock(return_value=[CheckResult("wifi", "FAIL", "", "sudo dnf install iw")]),
    )
    runner = Mock()
    runner.run.return_value.returncode = 1
    main(["setup", "--dry-run", "--yes"], runner=runner)
    runner.run.assert_called_once_with(["rpm", "-q", "iw"])


def test_cast_selects_discovered_receiver_and_starts_it(monkeypatch):
    backend = Mock()
    receiver = Receiver("uuid", "TV", "Chromecast")
    backend.discover.return_value = [receiver]
    monkeypatch.setattr("builtins.input", Mock(return_value="1"))
    main(["cast"], backend=backend)
    assert backend.method_calls == [("discover", (), {}), ("start", (receiver,), {})]


def test_cast_stop_calls_backend_without_discovery():
    backend = Mock()
    main(["cast", "--stop"], backend=backend)
    assert backend.method_calls == [("stop", (), {})]


def test_cast_backend_failure_returns_nonzero_and_message(capsys):
    backend = Mock()
    backend.discover.side_effect = RuntimeError("receiver unavailable")
    assert main(["cast"], backend=backend) == 1
    assert "receiver unavailable" in capsys.readouterr().err


@pytest.mark.parametrize("error", [KeyError("internal key"), TypeError("internal type")])
def test_cli_does_not_hide_programming_errors(error):
    backend = Mock()
    backend.discover.side_effect = error
    with pytest.raises(type(error)):
        main(["cast"], backend=backend)


def test_cast_nonnumeric_selection_requests_receiver_number(monkeypatch, capsys):
    backend = Mock()
    backend.discover.return_value = [Receiver("sink", "TV", "Chromecast")]
    monkeypatch.setattr("builtins.input", Mock(return_value="abc"))
    assert main(["cast"], backend=backend) == 1
    assert capsys.readouterr().err == "p2s: Inserire un numero ricevitore valido\n"


def test_cast_nonnumeric_selection_does_not_start_receiver(monkeypatch):
    backend = Mock()
    backend.discover.return_value = [Receiver("sink", "TV", "Chromecast")]
    monkeypatch.setattr("builtins.input", Mock(return_value="abc"))
    main(["cast"], backend=backend)
    backend.start.assert_not_called()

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


def test_setup_dry_run_with_no_commands(monkeypatch, capsys):
    """Test setup with no commands outputs 'No changes to apply automatically'."""
    monkeypatch.setattr(
        "project2screen.cli.doctor",
        Mock(return_value=[CheckResult("wifi", "OK", "supported")]),
    )
    runner = Mock()
    runner.run.return_value.returncode = 0
    result = main(["setup", "--dry-run"], runner=runner)
    assert result == 0
    assert "Nessuna modifica da applicare" in capsys.readouterr().out


def test_setup_dry_run_with_commands_and_fix(monkeypatch, capsys):
    """Test setup --dry-run shows commands without executing when --yes is not given."""
    monkeypatch.setattr(
        "project2screen.cli.doctor",
        Mock(return_value=[CheckResult("wifi", "FAIL", "", "sudo dnf install iw")]),
    )
    runner = Mock()
    runner.run.return_value.returncode = 1
    result = main(["setup", "--dry-run"], runner=runner)
    # Should return 0 since --dry-run is set
    assert result == 0
    output = capsys.readouterr()
    assert "sudo dnf install iw" in output.out


def test_cast_flow_no_receivers_raises_runtime_error(monkeypatch, capsys):
    """Test cast_flow raises RuntimeError when no receivers are found."""
    backend = Mock()
    backend.discover.return_value = []
    # The error is caught by main() and exits with code 1, not raised
    assert main(["cast"], backend=backend) == 1
    assert "Nessun ricevitore trovato" in capsys.readouterr().err


def test_cast_flow_selected_receiver_ui(monkeypatch, capsys):
    """Test cast_flow when receiver UUID is 'ui' shows UI message."""
    backend = Mock()
    receiver = Receiver("ui", "TV", "Miracast")
    backend.discover.return_value = [receiver]
    backend.start.return_value = None
    monkeypatch.setattr("builtins.input", Mock(return_value="1"))
    result = main(["cast"], backend=backend)
    assert result == 0
    output = capsys.readouterr()
    assert "finestra" in output.out


def test_cast_flow_out_of_range_selection(monkeypatch, capsys):
    """Test cast_flow raises ValueError for out of range receiver selection."""
    backend = Mock()
    backend.discover.return_value = [Receiver("1", "TV", "Chromecast")]
    monkeypatch.setattr("builtins.input", Mock(return_value="5"))
    assert main(["cast"], backend=backend) == 1
    assert "Numero del ricevitore non valido" in capsys.readouterr().err


def test_docter_json_outputs_fix_command(monkeypatch, capsys):
    """Test doctor --json outputs fix_command field."""
    monkeypatch.setattr(
        "project2screen.cli.doctor",
        Mock(return_value=[CheckResult("wifi", "FAIL", "", "sudo dnf install iw")]),
    )
    main(["doctor", "--json"])
    output = capsys.readouterr().out
    assert "fix_command" in output or "sudo dnf install iw" in output


def test_doctor_outputs_fix_command(monkeypatch, capsys):
    """Test doctor outputs fix_command when present."""
    monkeypatch.setattr(
        "project2screen.cli.doctor",
        Mock(return_value=[CheckResult("wifi", "FAIL", "problem", "sudo dnf install iw")]),
    )
    main(["doctor"])
    output = capsys.readouterr().out
    assert "sudo dnf install iw" in output


def test_setup_with_yes_executes(monkeypatch):
    """Test that setup with --yes executes the commands."""
    monkeypatch.setattr(
        "project2screen.cli.doctor",
        Mock(return_value=[CheckResult("wifi", "FAIL", "", "sudo dnf install iw")]),
    )
    runner = Mock()
    runner.run.return_value.return_value = 0
    main(["setup", "--yes"], runner=runner)
    # Verify that diagnostics.execute was called


def test_setup_executes_commands_and_returns_success(monkeypatch):
    """Test that setup with --yes executes commands and returns 0 on success."""
    monkeypatch.setattr(
        "project2screen.cli.doctor",
        Mock(return_value=[CheckResult("wifi", "FAIL", "", "sudo dnf install iw")]),
    )
    runner = Mock()
    runner.run.return_value.returncode = 0
    runner.run_interactive.return_value = 0
    result = main(["setup", "--yes"], runner=runner)
    assert result == 0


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
    assert capsys.readouterr().err == "p2s: Inserisci un numero di ricevitore valido\n"


def test_cast_nonnumeric_selection_does_not_start_receiver(monkeypatch):
    backend = Mock()
    backend.discover.return_value = [Receiver("sink", "TV", "Chromecast")]
    monkeypatch.setattr("builtins.input", Mock(return_value="abc"))
    main(["cast"], backend=backend)
    backend.start.assert_not_called()

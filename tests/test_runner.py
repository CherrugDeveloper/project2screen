from unittest.mock import Mock

import pytest

from project2screen.runner import SystemRunner


def test_interactive_execution_inherits_streams_without_timeout(monkeypatch):
    run = Mock(return_value=Mock(returncode=0))
    monkeypatch.setattr("project2screen.runner.subprocess.run", run)
    SystemRunner().run_interactive(["sudo", "dnf", "install", "iw"])
    run.assert_called_once_with(["sudo", "dnf", "install", "iw"])


def test_interactive_execution_returns_process_exit_code(monkeypatch):
    monkeypatch.setattr(
        "project2screen.runner.subprocess.run", Mock(return_value=Mock(returncode=7))
    )
    assert SystemRunner().run_interactive(["tool"]) == 7


def test_interactive_missing_command_reports_command_and_preserves_cause(monkeypatch):
    error = FileNotFoundError("No such file or directory")
    monkeypatch.setattr("project2screen.runner.subprocess.run", Mock(side_effect=error))
    with pytest.raises(RuntimeError, match="無法執行指令 missing-tool") as caught:
        SystemRunner().run_interactive(["missing-tool"])
    assert caught.value.__cause__ is error

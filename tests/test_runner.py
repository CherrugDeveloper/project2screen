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


def test_gui_package_install_uses_pkexec_noninteractive_dnf_without_deadline(monkeypatch):
    run = Mock(return_value=Mock(returncode=0))
    monkeypatch.setattr("project2screen.runner.subprocess.run", run)
    SystemRunner().run_privileged(["dnf", "install", "iw"])
    run.assert_called_once_with(
        ["pkexec", "/usr/bin/dnf", "-y", "install", "iw"], capture_output=True, text=True
    )


def test_gui_firewall_change_uses_pkexec_without_sudo(monkeypatch):
    run = Mock(return_value=Mock(returncode=0))
    monkeypatch.setattr("project2screen.runner.subprocess.run", run)
    SystemRunner().run_privileged(["firewall-cmd", "--permanent", "--add-port=7236/tcp"])
    run.assert_called_once_with(
        ["pkexec", "/usr/bin/firewall-cmd", "--permanent", "--add-port=7236/tcp"],
        capture_output=True,
        text=True,
    )


def test_gui_privileged_failure_reports_error_and_exit_code(monkeypatch):
    monkeypatch.setattr(
        "project2screen.runner.subprocess.run",
        Mock(return_value=Mock(returncode=126, stderr="authorization denied", stdout="")),
    )
    with pytest.raises(RuntimeError, match=r"exit code 126.*pkexec[\s\S]*authorization denied"):
        SystemRunner().run_privileged(["dnf", "install", "iw"])


def test_gui_privileged_runner_rejects_arbitrary_commands():
    with pytest.raises(ValueError, match="僅允許"):
        SystemRunner().run_privileged(["sh", "-c", "anything"])

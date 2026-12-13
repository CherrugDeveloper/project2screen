from unittest.mock import Mock

import pytest

from project2screen.runner import SystemRunner, privileged_command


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
    with pytest.raises(
        RuntimeError, match="Impossibile eseguire il comando missing-tool"
    ) as caught:
        SystemRunner().run_interactive(["missing-tool"])
    assert caught.value.__cause__ is error


def test_system_runner_oserror_returns_127(monkeypatch):
    """Test that OSError in run() returns returncode 127."""
    monkeypatch.setattr(
        "project2screen.runner.subprocess.run", Mock(side_effect=OSError("command not found"))
    )
    result = SystemRunner().run(["nonexistent-command"])
    assert result.returncode == 127
    assert "command not found" in result.stderr


def test_system_runner_timeout_returns_127(monkeypatch):
    """Test that TimeoutExpired in run() returns returncode 127."""
    import subprocess

    monkeypatch.setattr(
        "project2screen.runner.subprocess.run",
        Mock(side_effect=subprocess.TimeoutExpired(cmd="test", timeout=20)),
    )
    result = SystemRunner().run(["slow-command"])
    assert result.returncode == 127
    assert "timed out" in result.stderr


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
    with pytest.raises(
        RuntimeError, match=r"codice di uscita 126.*pkexec[\s\S]*authorization denied"
    ):
        SystemRunner().run_privileged(["dnf", "install", "iw"])


def test_gui_privileged_oserror_reports_cannot_execute(monkeypatch):
    """Test that OSError in run_privileged() reports cannot execute error."""

    error = FileNotFoundError("pkexec not found")
    monkeypatch.setattr(
        "project2screen.runner.subprocess.run",
        Mock(side_effect=error),
    )
    with pytest.raises(RuntimeError, match="Impossibile eseguire il comando.*pkexec") as caught:
        SystemRunner().run_privileged(["dnf", "install", "iw"])
    assert caught.value.__cause__ is error


def test_privileged_command_dnf_install():
    """Test that dnf install commands are properly transformed."""
    result = privileged_command(["dnf", "install", "iw", "gnome-network-displays"])
    assert result == ["pkexec", "/usr/bin/dnf", "-y", "install", "iw", "gnome-network-displays"]


def test_privileged_command_dnf_install_single_package():
    """Test that dnf install with single package works."""
    result = privileged_command(["dnf", "install", "iw"])
    assert result == ["pkexec", "/usr/bin/dnf", "-y", "install", "iw"]


def test_privileged_command_firewall_add_port():
    """Test that firewall-cmd --add-port commands are properly transformed."""
    result = privileged_command(["firewall-cmd", "--add-port=7236/tcp"])
    assert result == ["pkexec", "/usr/bin/firewall-cmd", "--add-port=7236/tcp"]


def test_privileged_command_firewall_permanent_add_port():
    """Test that firewall-cmd --permanent --add-port commands are properly transformed."""
    result = privileged_command(["firewall-cmd", "--permanent", "--add-port=7250/tcp"])
    assert result == ["pkexec", "/usr/bin/firewall-cmd", "--permanent", "--add-port=7250/tcp"]


def test_privileged_command_rejects_non_package_firewall_command():
    """Test that firewall-cmd without --add-port is rejected."""
    with pytest.raises(ValueError):
        privileged_command(["firewall-cmd", "--list-ports"])


def test_privileged_command_rejects_dnf_update():
    """Test that dnf update (not install) is rejected."""
    with pytest.raises(ValueError):
        privileged_command(["dnf", "update", "package"])


def test_privileged_command_rejects_unknown_command():
    """Test that unknown commands are rejected."""
    with pytest.raises(ValueError):
        privileged_command(["rm", "-rf", "/tmp"])


def test_privileged_command_rejects_dnf_without_package():
    """Test that dnf install without package name is rejected."""
    with pytest.raises(ValueError):
        privileged_command(["dnf", "install"])

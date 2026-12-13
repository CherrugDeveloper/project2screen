import json
from unittest.mock import Mock

import pytest

from project2screen.cast import GnomeBackend, Receiver
from project2screen.runner import Result


def test_missing_manager_uses_explicit_ui_handoff():
    runner = Mock()
    runner.run.return_value = Result(1, stderr="ServiceUnknown")
    assert GnomeBackend(runner).discover()[0].uuid == "ui"


def test_manager_discovery_decodes_chromecast():
    runner = Mock()
    runner.run.side_effect = [
        Result(0, "StartStream"),
        Result(
            0,
            json.dumps(
                {
                    "data": [
                        {
                            "uuid": {"data": "sink"},
                            "display-name": {"data": "TV"},
                            "protocol": {"data": 3},
                            "state": {"data": 0},
                        }
                    ]
                }
            ),
        ),
    ]
    assert GnomeBackend(runner).discover() == [Receiver("sink", "TV", "Chromecast")]


def test_start_sends_uuid_to_manager():
    runner = Mock()
    runner.run.return_value = Result(0)
    GnomeBackend(runner).start(Receiver("sink", "TV", "Miracast"))
    assert runner.run.call_args.args[0][-3:] == ["StartStream", "s", "sink"]


def test_stop_uses_upstream_transient_unit_name():
    runner = Mock()
    runner.run.side_effect = [
        Result(
            0,
            json.dumps(
                {
                    "data": [
                        {
                            "uuid": {"data": "sink"},
                            "state": {"data": 4096},
                            "display-name": {"data": "TV"},
                            "protocol": {"data": 1},
                        }
                    ]
                }
            ),
        ),
        Result(0),
    ]
    GnomeBackend(runner).stop()
    assert runner.run.call_args.args[0][-3:] == [
        "StopStream",
        "s",
        "gnome-network-displays-stream-sink.service",
    ]


def test_manager_start_error_propagates():
    runner = Mock()
    runner.run.return_value = Result(1, stderr="rejected")
    with pytest.raises(RuntimeError, match="rejected"):
        GnomeBackend(runner).start(Receiver("sink", "TV", "Miracast"))


@pytest.mark.parametrize(
    "payload, cause",
    [
        ("invalid json", json.JSONDecodeError),
        ("{}", KeyError),
        ('{"data": null}', TypeError),
        ('{"data": [{}]}', KeyError),
        ('{"data": [null]}', TypeError),
        ('{"data": [{"uuid": {"data": 42}}]}', TypeError),
    ],
)
def test_malformed_manager_property_reports_parse_error_with_original_cause(payload, cause):
    runner = Mock()
    runner.run.side_effect = [Result(0, "StartStream"), Result(0, payload)]
    with pytest.raises(RuntimeError, match="Errore analisi risposta Manager D-Bus") as caught:
        GnomeBackend(runner).discover()
    assert isinstance(caught.value.__cause__, cause)


@pytest.mark.parametrize("display, cause", [({}, KeyError), ({"uuid": None}, TypeError)])
def test_discovery_wraps_receiver_decode_errors_with_original_cause(monkeypatch, display, cause):
    runner = Mock()
    runner.run.return_value = Result(0, "StartStream")
    backend = GnomeBackend(runner)
    monkeypatch.setattr(backend, "_property", Mock(return_value=[display]))
    with pytest.raises(RuntimeError, match="Errore analisi risposta Manager D-Bus") as caught:
        backend.discover()
    assert isinstance(caught.value.__cause__, cause)


def test_gnome_backend_package_cache_hit_and_miss():
    runner = Mock()
    runner.run.return_value = Result(0, "gnome-network-displays-43-1.fc38.x86_64")
    backend = GnomeBackend(runner)
    # First call - cache miss
    assert backend._check_package(["rpm", "-q", "gnome-network-displays"]) is True
    # Second call within TTL - cache hit
    assert backend._check_package(["rpm", "-q", "gnome-network-displays"]) is True


def test_gnome_backend_property_cache_hit():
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
                        "state": {"data": 0},
                    }
                ]
            }
        ),
    )
    backend = GnomeBackend(runner)
    # First call populates cache
    displays1 = backend._property()
    # Second call hits cache
    displays2 = backend._property()
    assert displays1 == displays2


def test_gnome_backend_property_dbus_error():
    runner = Mock()
    runner.run.return_value = Result(1, stderr="D-Bus error")
    backend = GnomeBackend(runner)
    with pytest.raises(RuntimeError, match="D-Bus error"):
        backend._property()


def test_start_ui_receiver_not_installed():
    runner = Mock()
    runner.run.return_value = Result(1)  # Not installed for both rpm and flatpak
    backend = GnomeBackend(runner)
    with pytest.raises(RuntimeError, match="GNOME Network Displays non installato"):
        backend.start(Receiver("ui", "UI", "Miracast"))


def test_start_ui_receiver_installed_launch_fails():
    runner = Mock()
    # First rpm check succeeds, flatpak check fails, gtk-launch fails
    runner.run.side_effect = [
        Result(0, "gnome-network-displays"),
        Result(1),  # flatpak check fails
        Result(1, stderr="cannot launch GUI"),
    ]
    backend = GnomeBackend(runner)
    with pytest.raises(RuntimeError, match="cannot launch GUI"):
        backend.start(Receiver("ui", "UI", "Miracast"))


def test_start_ui_receiver_installed_launch_succeeds():
    runner = Mock()
    # First rpm check succeeds, flatpak check fails, gtk-launch succeeds
    runner.run.side_effect = [
        Result(0, "gnome-network-displays"),
        Result(1),  # flatpak not installed
        Result(0),
    ]
    backend = GnomeBackend(runner)
    backend.start(Receiver("ui", "UI", "Miracast"))
    assert runner.run.call_count == 3

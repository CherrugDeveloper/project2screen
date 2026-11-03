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
        Result(0, json.dumps({"data": [{"uuid": {"data": "sink"}, "state": {"data": 4096}}]})),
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

"""WebSocket protocol tests. No recognition is simulated."""

from __future__ import annotations

import base64

import pytest
from starlette.websockets import WebSocketDisconnect


def _session_id(client):
    return client.post("/api/v1/sessions", json={}).json()["session_id"]


def test_ping_config_control_and_invalid_messages(client):
    session_id = _session_id(client)
    with client.websocket_connect(f"/ws/v1/translate?session_id={session_id}") as ws:
        first = ws.receive_json()
        assert first["type"] == "status"
        assert first["status"] == "active"

        ws.send_json({"type": "ping"})
        assert ws.receive_json()["type"] == "pong"

        ws.send_json({"type": "config", "fps": 10, "jpeg_quality": 70})
        ws.send_json({"type": "control", "action": "pause"})
        paused = ws.receive_json()
        assert paused["type"] == "status"
        assert paused["status"] == "paused"

        ws.send_json({"type": "bogus"})
        error = ws.receive_json()
        assert error["type"] == "error"
        assert error["code"] == "invalid_message"


def test_frames_do_not_produce_translation_without_models(client):
    session_id = _session_id(client)
    with client.websocket_connect(f"/ws/v1/translate?session_id={session_id}") as ws:
        ws.receive_json()  # connected status
        payload = base64.b64encode(b"not-a-jpeg").decode("ascii")
        for sequence in range(60):
            ws.send_json(
                {
                    "type": "frame",
                    "sequence": sequence,
                    "encoding": "jpeg",
                    "data": payload,
                }
            )
            message = ws.receive_json()
            if message["type"] == "error":
                assert message["code"] in {"processing_unavailable", "invalid_frame"}
                break
        else:
            raise AssertionError("No error reported for unprocessable frames")
        assert message["type"] != "translation"


def test_unknown_session_is_rejected(client):
    with pytest.raises(WebSocketDisconnect) as exc_info:
        with client.websocket_connect("/ws/v1/translate?session_id=missing"):
            pass
    assert exc_info.value.code == 4404

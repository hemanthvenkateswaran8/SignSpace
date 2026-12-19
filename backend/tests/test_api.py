"""REST API tests."""

from __future__ import annotations


def test_root_branding(client):
    response = client.get("/")
    assert response.status_code == 200
    assert response.json()["name"] == "SignSpace"
    assert response.json()["tagline"] == "Breaking Communication Barriers"


def test_health_reports_honest_service_states(client):
    response = client.get("/api/v1/health")
    assert response.status_code == 200
    body = response.json()
    assert body["version"]
    assert body["status"] in {"ok", "degraded"}
    for key in (
        "database",
        "camera_processing",
        "asl_model",
        "isl_model",
        "language_identifier",
        "translator",
    ):
        assert key in body["services"]


def test_models_are_unavailable_without_checkpoints(client):
    response = client.get("/api/v1/models")
    assert response.status_code == 200
    body = response.json()
    assert body["language_identification"]["status"] == "unavailable"
    assert {item["language"] for item in body["recognizers"]} == {"ASL", "ISL"}
    assert all(item["status"] == "unavailable" for item in body["recognizers"])
    assert body["translator"]["status"] == "unavailable"


def test_session_lifecycle(client):
    created = client.post("/api/v1/sessions", json={"language_mode": "auto"})
    assert created.status_code == 201
    session = created.json()
    assert session["language_mode"] == "auto"
    assert session["status"] == "active"

    fetched = client.get(f"/api/v1/sessions/{session['session_id']}")
    assert fetched.status_code == 200
    assert fetched.json()["session_id"] == session["session_id"]

    deleted = client.delete(f"/api/v1/sessions/{session['session_id']}")
    assert deleted.status_code == 204
    assert client.get(f"/api/v1/sessions/{session['session_id']}").status_code == 404


def test_manual_language_selection_is_rejected(client):
    response = client.post("/api/v1/sessions", json={"language_mode": "ASL"})
    assert response.status_code == 403
    assert response.json()["error"] == "explicit_language_disabled"


def test_protected_endpoints_do_not_use_fake_auth(client):
    missing = client.get("/api/v1/me/settings")
    assert missing.status_code == 401
    with_token = client.get(
        "/api/v1/me/settings", headers={"Authorization": "Bearer not-a-real-token"}
    )
    assert with_token.status_code == 503
    assert with_token.json()["error"] == "auth_unavailable"


def test_history_creation_requires_real_authentication(client):
    payload = {"text": "hello", "language": "ASL", "confidence": 0.9}
    missing = client.post("/api/v1/me/history", json=payload)
    assert missing.status_code == 401
    with_token = client.post(
        "/api/v1/me/history",
        json=payload,
        headers={"Authorization": "Bearer not-a-real-token"},
    )
    assert with_token.status_code == 503


def test_tts_is_capability_only(client):
    response = client.post("/api/v1/tts", json={"text": "hello"})
    assert response.status_code == 503

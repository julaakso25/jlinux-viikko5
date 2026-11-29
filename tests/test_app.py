import pytest

from app import create_app
from app.db import StorageError
from app.model import ModelError


def test_health_reports_exact_running_commit(client):
    response = client.get("/viikko5/health")
    assert response.status_code == 200
    assert response.json == {"status": "ok", "commit": "a" * 40}
    assert "Set-Cookie" not in response.headers


@pytest.mark.parametrize("dependency,error", [("store", StorageError), ("model", ModelError)])
def test_health_fails_for_broken_dependency(app, client, monkeypatch, dependency, error):
    def fail():
        raise error("unavailable")

    monkeypatch.setattr(app.extensions[dependency], "ping", fail)
    assert client.get("/viikko5/health").status_code == 503


def test_messages_survive_page_reload_and_app_restart(app, client, csrf):
    assert (
        client.post("/viikko5/api/chat", json={"message": "Moi"}, headers=csrf).status_code == 200
    )
    client.get("/viikko5/")
    assert [m["content"] for m in client.get("/viikko5/api/messages").json["messages"]] == [
        "Moi",
        "Hei!",
    ]
    restarted = create_app(dict(app.config))
    new_client = restarted.test_client()
    cookie = client.get_cookie("jlweek5_session", path="/viikko5")
    new_client.set_cookie("jlweek5_session", cookie.value, path="/viikko5")
    assert len(new_client.get("/viikko5/api/messages").json["messages"]) == 2


def test_independent_browser_session_has_empty_history(app, client, csrf):
    client.post("/viikko5/api/chat", json={"message": "Yksityinen keskustelu"}, headers=csrf)
    other = app.test_client()
    assert other.get("/viikko5/api/messages").json["messages"] == []
    assert len(client.get("/viikko5/api/messages").json["messages"]) == 2


def test_sessions_cannot_use_another_sessions_csrf(app, csrf):
    other = app.test_client()
    other.get("/viikko5/api/messages")
    assert other.post("/viikko5/api/chat", json={"message": "Moi"}, headers=csrf).status_code == 403


def test_missing_csrf_rejects_mutation(client):
    assert client.post("/viikko5/api/chat", json={"message": "Moi"}).status_code == 403


@pytest.mark.parametrize("message", ["", "   ", None, 12, [], {}, "x" * 2001])
def test_invalid_message_does_not_call_model(app, client, csrf, message):
    assert (
        client.post("/viikko5/api/chat", json={"message": message}, headers=csrf).status_code == 400
    )
    app.extensions["model"].reply.assert_not_called()


def test_malformed_body_is_rejected(client, csrf):
    assert client.post("/viikko5/api/chat", data="no json", headers=csrf).status_code == 400


def test_oversized_body_is_rejected(client, csrf):
    assert (
        client.post("/viikko5/api/chat", json={"message": "x" * 20000}, headers=csrf).status_code
        == 413
    )


def test_model_error_leaves_no_partial_conversation_and_releases_gate(app, client, csrf):
    app.extensions["model"].reply.side_effect = ModelError("offline")
    assert (
        client.post("/viikko5/api/chat", json={"message": "Moi"}, headers=csrf).status_code == 502
    )
    assert client.get("/viikko5/api/messages").json["messages"] == []
    app.extensions["model"].reply.side_effect = None
    assert (
        client.post("/viikko5/api/chat", json={"message": "Uusinta"}, headers=csrf).status_code
        == 200
    )


def test_busy_model_rejects_more_work(app, client, csrf):
    gate = app.extensions["inference_gate"]
    gate.acquire()
    try:
        assert (
            client.post("/viikko5/api/chat", json={"message": "Moi"}, headers=csrf).status_code
            == 429
        )
        app.extensions["model"].reply.assert_not_called()
    finally:
        gate.release()


def test_model_receives_previous_conversation(app, client, csrf):
    client.post("/viikko5/api/chat", json={"message": "Ensimmäinen"}, headers=csrf)
    client.post("/viikko5/api/chat", json={"message": "Toinen"}, headers=csrf)
    assert app.extensions["model"].reply.call_args.args[0] == [
        {"role": "user", "content": "Ensimmäinen"},
        {"role": "assistant", "content": "Hei!"},
        {"role": "user", "content": "Toinen"},
    ]


def test_new_conversation_cannot_read_old_messages(client, csrf):
    client.post("/viikko5/api/chat", json={"message": "Vanha"}, headers=csrf)
    response = client.post("/viikko5/api/new", json={}, headers=csrf)
    assert response.status_code == 200
    assert response.json["csrf"] != csrf["X-CSRF-Token"]
    assert client.get("/viikko5/api/messages").json["messages"] == []


def test_session_cookie_is_scoped_and_not_a_permanent_cookie(client):
    cookie = client.get("/viikko5/").headers["Set-Cookie"]
    assert "HttpOnly" in cookie and "SameSite=Lax" in cookie
    assert "Path=/viikko5" in cookie and "Expires=" not in cookie


def test_page_assets_docs_and_api_use_required_subpath(client):
    html = client.get("/viikko5/").text
    for path in ["/viikko5/static/chat.css", "/viikko5/static/chat.js", "/viikko5/docs/"]:
        assert path in html
        assert client.get(path).status_code == 200
    assert client.get("/viikko5/api/messages").status_code == 200
    assert client.get("/viikko2/").status_code == 404  # Nginx owns prior weeks.


def test_missing_server_evidence_is_not_presented_as_completed(client):
    page = client.get("/viikko5/docs/").text
    assert "Ei vielä kerätty." in page


@pytest.mark.parametrize("change", [{"SECRET_KEY": "short"}, {"COMMIT_SHA": "main"}])
def test_invalid_production_identity_cannot_start(app, change):
    with pytest.raises(RuntimeError):
        create_app({**app.config, **change})

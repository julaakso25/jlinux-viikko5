import json
import os
import re
import secrets
from pathlib import Path
from threading import BoundedSemaphore

from flask import Flask, jsonify, render_template, request, session

from app.db import MariaDBStore, StorageError
from app.model import LocalModel, ModelError

ROOT = Path(__file__).resolve().parent.parent


def create_app(test_config=None):
    app = Flask(__name__, static_url_path="/viikko5/static")
    revision_file = ROOT / "REVISION"
    app.config.from_mapping(
        SECRET_KEY=os.environ.get("SECRET_KEY", ""),
        DB_PASSWORD=os.environ.get("DB_PASSWORD", ""),
        DB_SOCKET=os.environ.get("DB_SOCKET", "/run/mysqld/mysqld.sock"),
        MODEL_NAME=os.environ.get("MODEL_NAME", "qwen2.5:0.5b"),
        REPOSITORY_URL=os.environ.get("REPOSITORY_URL", ""),
        COMMIT_SHA=revision_file.read_text().strip() if revision_file.exists() else "",
        EVIDENCE_FILE=os.environ.get("EVIDENCE_FILE", "/var/lib/jlinux-week5/evidence.txt"),
        SESSION_COOKIE_NAME="jlweek5_session",
        SESSION_COOKIE_PATH="/viikko5",
        SESSION_COOKIE_HTTPONLY=True,
        SESSION_COOKIE_SAMESITE="Lax",
        SESSION_COOKIE_SECURE=os.environ.get("COOKIE_SECURE", "0") == "1",
        MAX_CONTENT_LENGTH=16384,
    )
    if test_config:
        app.config.update(test_config)
    if len(app.config["SECRET_KEY"]) < 32:
        raise RuntimeError("A persistent SECRET_KEY of at least 32 characters is required")
    if not re.fullmatch(r"[0-9a-f]{40}", app.config["COMMIT_SHA"]):
        raise RuntimeError("REVISION must contain the deployed GitHub commit SHA")
    if not app.config.get("STORE") and not app.config["DB_PASSWORD"]:
        raise RuntimeError("DB_PASSWORD is required")
    store = app.config.get("STORE") or MariaDBStore(app.config)
    model = app.config.get("MODEL") or LocalModel(app.config["MODEL_NAME"])
    gate = BoundedSemaphore(1)
    app.extensions.update(store=store, model=model, inference_gate=gate)

    def identity():
        if "conversation" not in session:
            session["conversation"] = secrets.token_hex(32)
            session["csrf"] = secrets.token_hex(32)
            session.permanent = False
        return session["conversation"]

    def valid_csrf():
        expected = session.get("csrf", "")
        supplied = request.headers.get("X-CSRF-Token", "")
        return bool(expected) and secrets.compare_digest(expected, supplied)

    @app.after_request
    def headers(response):
        response.headers["Cache-Control"] = "no-store"
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["Referrer-Policy"] = "same-origin"
        response.headers["Content-Security-Policy"] = (
            "default-src 'self'; script-src 'self'; style-src 'self'; "
            "img-src 'self' data:; connect-src 'self'; frame-ancestors 'none'; "
            "base-uri 'self'; form-action 'self'"
        )
        return response

    @app.get("/viikko5/")
    def index():
        identity()
        return render_template("chat.html", model_name=app.config["MODEL_NAME"])

    @app.get("/viikko5/api/messages")
    def messages():
        conversation = identity()
        try:
            return jsonify(messages=store.messages(conversation), csrf=session["csrf"])
        except StorageError:
            return jsonify(error="Keskustelun lukeminen epäonnistui. Yritä uudelleen."), 503

    @app.post("/viikko5/api/chat")
    def chat():
        if not valid_csrf():
            return jsonify(error="Päivitä sivu ennen viestin lähettämistä."), 403
        data = request.get_json(silent=True)
        text = data.get("message") if isinstance(data, dict) else None
        if not isinstance(text, str) or not text.strip() or len(text) > 2000:
            return jsonify(error="Kirjoita 1–2000 merkin viesti."), 400
        if not gate.acquire(blocking=False):
            return jsonify(
                error="Malli vastaa parhaillaan toiselle viestille. Yritä hetken kuluttua."
            ), 429
        try:
            conversation = identity()
            history = store.messages(conversation)
            if len(history) >= 100:
                return jsonify(error="Keskustelu on täynnä. Aloita uusi keskustelu."), 409
            answer = model.reply([*history[-20:], {"role": "user", "content": text.strip()}])
            store.save_turn(conversation, text.strip(), answer)
            return jsonify(
                messages=[
                    *history,
                    {"role": "user", "content": text.strip()},
                    {"role": "assistant", "content": answer},
                ]
            )
        except ModelError:
            return jsonify(error="Paikallinen malli ei vastannut. Viestiä ei tallennettu."), 502
        except StorageError:
            return jsonify(
                error="Tietokantavirhe. Päivitä sivu ja tarkista tallentunut keskustelu."
            ), 503
        finally:
            gate.release()

    @app.post("/viikko5/api/new")
    def new_conversation():
        if not valid_csrf():
            return jsonify(error="Päivitä sivu ennen uuden keskustelun aloittamista."), 403
        session.clear()
        identity()
        return jsonify(messages=[], csrf=session["csrf"])

    @app.get("/viikko5/health")
    def health():
        healthy = True
        try:
            store.ping()
            model.ping()
        except (StorageError, ModelError):
            healthy = False
        return jsonify(
            status="ok" if healthy else "unavailable", commit=app.config["COMMIT_SHA"]
        ), 200 if healthy else 503

    @app.get("/viikko5/docs/")
    def docs():
        evidence_path = Path(app.config["EVIDENCE_FILE"])
        evidence = evidence_path.read_text() if evidence_path.is_file() else "Ei vielä kerätty."
        results = json.loads((ROOT / "docs" / "test-results.json").read_text())
        return render_template(
            "docs.html",
            results=results,
            evidence=evidence,
            model_name=app.config["MODEL_NAME"],
            repository=app.config["REPOSITORY_URL"],
            commit=app.config["COMMIT_SHA"],
        )

    @app.errorhandler(413)
    def too_large(_error):
        return jsonify(error="Viesti on liian suuri."), 413

    return app

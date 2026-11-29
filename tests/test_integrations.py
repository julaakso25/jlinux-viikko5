from unittest.mock import MagicMock, patch

import pymysql
import pytest
import requests

from app.db import MariaDBStore, StorageError
from app.model import LocalModel, ModelError


def test_localhost_database_account_uses_the_configured_unix_socket():
    store = MariaDBStore({"DB_PASSWORD": "test-only", "DB_SOCKET": "/run/test-db.sock"})
    assert store.options["unix_socket"] == "/run/test-db.sock"
    assert "host" not in store.options


def test_database_filters_by_session_and_parameterizes_input():
    store = MariaDBStore({"DB_PASSWORD": "unused-test-value"})
    with patch("app.db.pymysql.connect") as connect:
        connection = connect.return_value.__enter__.return_value
        cursor = connection.cursor.return_value.__enter__.return_value
        cursor.fetchall.return_value = []
        dangerous = "' OR 1=1 --"
        assert store.messages(dangerous) == []
        query, values = cursor.execute.call_args.args
        assert dangerous not in query
        assert "WHERE conversation_id = %s" in query
        assert values == (dangerous,)


def test_database_turn_is_atomic_on_failure():
    store = MariaDBStore({"DB_PASSWORD": "unused-test-value"})
    with patch("app.db.pymysql.connect") as connect:
        connection = connect.return_value.__enter__.return_value
        cursor = connection.cursor.return_value.__enter__.return_value
        cursor.executemany.side_effect = pymysql.OperationalError("write failed")
        with pytest.raises(StorageError):
            store.save_turn("a" * 64, "Question", "Answer")
        connection.rollback.assert_called_once()
        connection.commit.assert_not_called()


def test_database_saves_both_sides_then_commits():
    store = MariaDBStore({"DB_PASSWORD": "unused-test-value"})
    with patch("app.db.pymysql.connect") as connect:
        connection = connect.return_value.__enter__.return_value
        cursor = connection.cursor.return_value.__enter__.return_value
        store.save_turn("a" * 64, "Question", "Answer")
        assert cursor.executemany.call_args.args[1] == [
            ("a" * 64, "user", "Question"),
            ("a" * 64, "assistant", "Answer"),
        ]
        connection.commit.assert_called_once()


def mock_http(model):
    context = MagicMock()
    model._session = MagicMock(return_value=context)
    return context.__enter__.return_value


def test_ollama_request_stays_local_and_has_bounded_generation():
    model = LocalModel("qwen2.5:0.5b")
    http = mock_http(model)
    http.post.return_value.json.return_value = {"message": {"content": "Hei"}}
    assert model.reply([{"role": "user", "content": "Moi"}]) == "Hei"
    args, kwargs = http.post.call_args
    assert args[0] == "http://127.0.0.1:11434/api/chat"
    assert kwargs["json"]["stream"] is False
    assert kwargs["json"]["options"]["num_ctx"] == 2048
    assert kwargs["timeout"][1] <= 150


def test_ollama_connection_failure_is_a_controlled_error():
    model = LocalModel("qwen2.5:0.5b")
    http = mock_http(model)
    http.post.side_effect = requests.ConnectionError("offline")
    with pytest.raises(ModelError):
        model.reply([])


def test_health_rejects_missing_model():
    model = LocalModel("qwen2.5:0.5b")
    http = mock_http(model)
    http.get.return_value.json.return_value = {"models": []}
    with pytest.raises(ModelError):
        model.ping()


def test_cloud_model_is_rejected():
    with pytest.raises(ValueError):
        LocalModel("example:cloud")

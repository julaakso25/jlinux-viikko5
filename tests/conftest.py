from collections import defaultdict
from unittest.mock import Mock

import pytest

from app import create_app


class MemoryStore:
    def __init__(self):
        self.rows = defaultdict(list)

    def messages(self, conversation):
        return list(self.rows[conversation])

    def save_turn(self, conversation, question, answer):
        self.rows[conversation].extend(
            [
                {"role": "user", "content": question},
                {"role": "assistant", "content": answer},
            ]
        )

    def ping(self):
        return None


@pytest.fixture
def app(tmp_path):
    model = Mock()
    model.reply.return_value = "Hei!"
    return create_app(
        {
            "TESTING": True,
            "SECRET_KEY": "only-for-tests-" * 4,
            "COMMIT_SHA": "a" * 40,
            "STORE": MemoryStore(),
            "MODEL": model,
            "EVIDENCE_FILE": str(tmp_path / "nonexistent.txt"),
        }
    )


@pytest.fixture
def client(app):
    return app.test_client()


@pytest.fixture
def csrf(client):
    return {"X-CSRF-Token": client.get("/viikko5/api/messages").json["csrf"]}

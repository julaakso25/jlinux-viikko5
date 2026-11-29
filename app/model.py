"""Only the local Ollama HTTP API is used; no external model service."""

import requests


class ModelError(Exception):
    pass


class LocalModel:
    def __init__(self, name):
        if not name or name.endswith(":cloud"):
            raise ValueError("Choose a locally installed model")
        self.name = name
        self.base = "http://127.0.0.1:11434"

    def _session(self):
        client = requests.Session()
        client.trust_env = False
        return client

    def ping(self):
        try:
            with self._session() as client:
                response = client.get(f"{self.base}/api/tags", timeout=(3, 5))
                response.raise_for_status()
                names = [m["name"] for m in response.json()["models"]]
                if self.name not in names:
                    raise ModelError("Configured model is not installed")
        except (requests.RequestException, ValueError, KeyError, TypeError) as exc:
            raise ModelError("Local model unavailable") from exc

    def reply(self, messages):
        try:
            with self._session() as client:
                response = client.post(
                    f"{self.base}/api/chat",
                    json={
                        "model": self.name,
                        "messages": [
                            {
                                "role": "system",
                                "content": (
                                    "You are a helpful assistant. "
                                    "Reply briefly in the user's language."
                                ),
                            },
                            *messages,
                        ],
                        "stream": False,
                        "keep_alive": "5m",
                        "options": {"num_ctx": 2048, "num_predict": 192},
                    },
                    timeout=(3, 150),
                )
                response.raise_for_status()
                answer = response.json()["message"]["content"]
                if not isinstance(answer, str) or not answer.strip():
                    raise ModelError("Empty model reply")
                return answer.strip()[:16000]
        except (requests.RequestException, ValueError, KeyError, TypeError) as exc:
            raise ModelError("Local inference failed") from exc

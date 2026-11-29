from pathlib import Path

import pytest
import yaml

from scripts.add_nginx_include import INCLUDE, insert_include
from scripts.verify_health import check_payload

ROOT = Path(__file__).resolve().parent.parent


def test_nginx_insertion_preserves_old_locations_and_ignores_comments():
    original = "# server { ignored }\nserver {\n location /viikko2/ { proxy_pass http://x; }\n}\n"
    updated = insert_include(original)
    assert updated.count(INCLUDE) == 1
    assert updated.replace("\n    " + INCLUDE, "", 1) == original
    assert insert_include(updated) == updated


def test_multiple_nginx_sites_require_explicit_selection():
    original = "server { listen 80; }\nserver { listen 443 ssl; }\n"
    with pytest.raises(ValueError):
        insert_include(original)
    assert insert_include(original, 2).startswith("server { listen 80; }")


@pytest.mark.parametrize(
    "payload",
    [None, {}, {"commit": "a" * 40, "status": "unavailable"}, {"commit": "b" * 40, "status": "ok"}],
)
def test_health_check_rejects_old_or_unhealthy_release(payload):
    assert not check_payload(payload, "a" * 40)


def test_health_check_accepts_only_expected_healthy_release():
    assert check_payload({"commit": "a" * 40, "status": "ok"}, "a" * 40)


def test_ci_covers_push_and_pr_and_gates_deploy_on_tests():
    workflow = yaml.load(
        (ROOT / ".github/workflows/ci-deploy.yml").read_text(), Loader=yaml.BaseLoader
    )
    assert set(workflow["on"]) == {"push", "pull_request"}
    deploy = workflow["jobs"]["deploy"]
    assert deploy["needs"] == "test"
    assert "github.event_name == 'push'" in deploy["if"]
    assert "refs/heads/main" in deploy["if"]
    test_commands = "\n".join(s.get("run", "") for s in workflow["jobs"]["test"]["steps"])
    assert "ruff check" in test_commands and "pytest" in test_commands


def test_service_is_nonroot_and_listens_on_loopback():
    service = (ROOT / "config/jlinux-week5.service").read_text()
    assert "User=jlweek5\n" in service and "Group=jlweek5\n" in service
    assert "--bind 127.0.0.1:__APP_PORT__" in service
    assert "User=root" not in service

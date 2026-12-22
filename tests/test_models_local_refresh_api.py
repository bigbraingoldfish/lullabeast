"""Tests for refreshing the wired local model server's models after setup.

GET /api/models/local compares what the wired server serves now with the
models registered under ``models.providers.local``. POST
/api/models/local/refresh requests the config apply that re-probes the server
and rebuilds that list (the entrypoint's wire_or_probe_local_models), refusing
when the apply would leave a role on a model the server no longer serves or
would empty the list because the server is down.
"""
import json
from pathlib import Path
from unittest.mock import patch

import pytest
from fastapi.testclient import TestClient

from ui.server import app

client = TestClient(app)

BASE = "http://host.docker.internal:11434/v1"


def _openclaw_json(local_models=("qwen3.5", "llama3-text"), escalation="local/qwen3.5") -> dict:
    return {
        "models": {
            "providers": {
                "openrouter": {"models": [{"id": "z-ai/glm-5.3", "input": ["text"]}]},
                "local": {
                    "baseUrl": BASE,
                    "apiKey": "no-key",
                    "models": [{"id": m, "name": m} for m in local_models],
                },
            }
        },
        "agents": {
            "list": [
                {"id": "planner", "model": {"primary": "openrouter/z-ai/glm-5.3"}},
                {"id": "executor", "model": {"primary": "local/llama3-text"}},
                {"id": "escalation", "model": {"primary": escalation}},
            ]
        },
    }


def _cfg(tmp_path: Path, oc: dict | None = None) -> dict:
    oc_root = tmp_path / "openclaw"
    oc_root.mkdir()
    if oc is not None:
        (oc_root / "openclaw.json").write_text(json.dumps(oc))
    return {
        "openclaw_root": str(oc_root),
        "provider_key_path": str(tmp_path / "secrets" / "provider.env"),
        "setup_marker_path": str(tmp_path / ".setup-mode"),
        "apply_request_path": str(tmp_path / "secrets" / "apply.request"),
        "model_overrides_path": str(tmp_path / "model-overrides.json"),
        "pipeline_state_path": str(tmp_path / "pipeline_state.json"),
    }


@pytest.fixture
def cfg(tmp_path):
    return _cfg(tmp_path, _openclaw_json())


def _serving(models, metadata=None):
    """Patch the live probes: the server lists ``models``, or is in the state named."""
    answer = (models, []) if isinstance(models, str) else ("live", models)
    probe = patch("ui.server._local_models.probe_local_server", return_value=answer)
    meta = patch("ui.server._local_models.probe_model_metadata", return_value=metadata or {})
    return probe, meta


def _get(cfg, models, metadata=None):
    probe, meta = _serving(models, metadata)
    with patch("ui.server.load_config", return_value=cfg), probe as p, meta:
        r = client.get("/api/models/local")
    return r, p


def _post(cfg, models, metadata=None):
    probe, meta = _serving(models, metadata)
    with patch("ui.server.load_config", return_value=cfg), probe, meta:
        return client.post("/api/models/local/refresh")


def _marker(cfg) -> Path:
    return Path(cfg["apply_request_path"])


class TestLocalModelsPreview:
    def test_not_wired_skips_the_probe(self, tmp_path):
        oc = _openclaw_json()
        del oc["models"]["providers"]["local"]
        r, probe = _get(_cfg(tmp_path, oc), ["anything"])
        assert r.status_code == 200
        assert r.json()["wired"] is False
        probe.assert_not_called()

    def test_up_to_date(self, cfg):
        r, probe = _get(cfg, ["qwen3.5", "llama3-text"])
        body = r.json()
        assert r.status_code == 200
        probe.assert_called_once_with(BASE, api_key=None)
        assert body["wired"] is True
        assert body["url"] == BASE
        assert body["state"] == "live"
        assert body["registered"] == ["qwen3.5", "llama3-text"]
        assert body["added"] == [] and body["removed"] == []
        assert body["stranded"] == {}

    def test_new_model_listed_with_probed_details(self, cfg):
        metadata = {"qwen4": {"context_window": 131072, "reasoning": True, "vision": False}}
        r, _ = _get(cfg, ["qwen3.5", "llama3-text", "qwen4"], metadata)
        body = r.json()
        assert body["added"] == ["qwen4"]
        assert body["details"]["qwen4"] == {
            "context_window": 131072,
            "reasoning": True,
            "vision": False,
            "suggested_max_tokens": 32768,
        }

    def test_removed_model_no_role_uses(self, tmp_path):
        cfg = _cfg(tmp_path, _openclaw_json(local_models=("qwen3.5", "llama3-text", "old")))
        r, _ = _get(cfg, ["qwen3.5", "llama3-text"])
        body = r.json()
        assert body["removed"] == ["old"]
        assert body["stranded"] == {}

    def test_removed_model_a_role_uses_is_stranded(self, cfg):
        r, _ = _get(cfg, ["llama3-text", "qwen4"])
        body = r.json()
        assert body["removed"] == ["qwen3.5"]
        assert body["stranded"] == {"escalation": "local/qwen3.5"}

    @pytest.mark.parametrize("state", ["unreachable", "key_rejected"])
    def test_server_not_live(self, cfg, state):
        r, _ = _get(cfg, state)
        body = r.json()
        assert body["state"] == state
        assert body["added"] == [] and body["removed"] == [] and body["stranded"] == {}

    def test_503_without_openclaw_json(self, tmp_path):
        r, _ = _get(_cfg(tmp_path), ["x"])
        assert r.status_code == 503


class TestRolesReportLocalWired:
    """The Model roles card offers the refresh only when a local server is
    wired, read from config without a probe (a server that listed nothing at
    boot leaves no local model in the catalog to infer it from)."""

    def _roles(self, cfg):
        with patch("ui.server.load_config", return_value=cfg):
            return client.get("/api/models/roles").json()

    def test_wired(self, cfg):
        assert self._roles(cfg)["local_wired"] is True

    def test_wired_with_no_models_registered(self, tmp_path):
        assert self._roles(_cfg(tmp_path, _openclaw_json(local_models=())))["local_wired"] is True

    def test_not_wired(self, tmp_path):
        oc = _openclaw_json()
        del oc["models"]["providers"]["local"]
        assert self._roles(_cfg(tmp_path, oc))["local_wired"] is False


class TestLocalModelsRefresh:
    def test_applies_when_the_list_changed(self, cfg):
        r = _post(cfg, ["qwen3.5", "llama3-text", "qwen4"])
        assert r.status_code == 200
        assert r.json() == {"ok": True, "restarting": True, "added": ["qwen4"], "removed": []}
        assert _marker(cfg).exists()

    def test_no_change_skips_the_restart(self, cfg):
        r = _post(cfg, ["qwen3.5", "llama3-text"])
        assert r.status_code == 200
        assert r.json() == {"ok": True, "restarting": False, "added": [], "removed": []}
        assert not _marker(cfg).exists()

    def test_409_when_a_role_would_lose_its_model(self, cfg):
        r = _post(cfg, ["llama3-text"])
        assert r.status_code == 409
        detail = r.json()["detail"]
        assert "escalation" in detail and "local/qwen3.5" in detail
        assert not _marker(cfg).exists()

    @pytest.mark.parametrize("state,why", [("unreachable", "did not answer"), ("key_rejected", "needs a valid key")])
    def test_409_when_the_server_is_not_live(self, cfg, state, why):
        r = _post(cfg, state)
        assert r.status_code == 409
        assert BASE in r.json()["detail"] and why in r.json()["detail"]
        assert not _marker(cfg).exists()

    def test_409_when_the_server_lists_no_models(self, cfg):
        r = _post(cfg, [])
        assert r.status_code == 409
        assert not _marker(cfg).exists()

    def test_409_when_not_wired(self, tmp_path):
        oc = _openclaw_json()
        del oc["models"]["providers"]["local"]
        cfg = _cfg(tmp_path, oc)
        r = _post(cfg, ["x"])
        assert r.status_code == 409
        assert not _marker(cfg).exists()

    def test_409_on_bare_metal(self, cfg):
        cfg["apply_request_path"] = ""
        r = _post(cfg, ["qwen3.5", "llama3-text", "qwen4"])
        assert r.status_code == 409

    def test_409_during_first_run_setup(self, cfg):
        Path(cfg["setup_marker_path"]).write_text("")
        r = _post(cfg, ["qwen3.5", "llama3-text", "qwen4"])
        assert r.status_code == 409
        assert not _marker(cfg).exists()

    def test_409_while_the_pipeline_runs(self, cfg):
        with patch("ui.server._pipeline_active", return_value=True):
            r = _post(cfg, ["qwen3.5", "llama3-text", "qwen4"])
        assert r.status_code == 409
        assert not _marker(cfg).exists()


class TestServerKey:
    """A local server behind an auth proxy: the dashboard's probes send the
    provider's key (installed from LOCAL_MODEL_API_KEY), and no response
    carries it back to the browser."""

    def _keyed(self, tmp_path):
        oc = _openclaw_json()
        oc["models"]["providers"]["local"]["apiKey"] = "broker-secret"
        return _cfg(tmp_path, oc)

    def test_refresh_preview_sends_the_key(self, tmp_path):
        r, probe = _get(self._keyed(tmp_path), ["qwen3.5", "llama3-text"])
        assert r.status_code == 200
        probe.assert_called_once_with(BASE, api_key="broker-secret")

    def test_liveness_probe_sends_the_key(self, tmp_path):
        cfg = self._keyed(tmp_path)
        with patch("ui.server.load_config", return_value=cfg), patch(
            "ui.server._local_models.probe_local_server", return_value=("live", ["qwen3.5"])
        ) as probe:
            r = client.get("/api/models/probe", params={"model": "local/qwen3.5"})
        assert r.json()["state"] == "live"
        probe.assert_called_once_with(BASE, api_key="broker-secret")

    def test_no_response_carries_the_key(self, tmp_path):
        cfg = self._keyed(tmp_path)
        with patch("ui.server.load_config", return_value=cfg), patch(
            "ui.server._local_models.probe_local_server", return_value=("live", ["qwen3.5"])
        ), patch("ui.server._local_models.probe_model_metadata", return_value={}):
            bodies = [
                client.get("/api/models/local").text,
                client.get("/api/models/roles").text,
                client.get("/api/models/probe", params={"model": "local/qwen3.5"}).text,
            ]
        assert not any("broker-secret" in b for b in bodies)


class TestHandAddedServer:
    """A local server added to openclaw.json by hand, not named by
    LOCAL_MODEL_URL. The apply rebuilds only a server LOCAL_MODEL_URL names,
    so applying a refresh records it (and its key) in the provider file."""

    def _env(self, cfg) -> Path:
        path = Path(cfg["provider_key_path"])
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("OPENROUTER_API_KEY=sk-or-test\n")
        return path

    def _keyed(self, tmp_path, key="broker-secret"):
        oc = _openclaw_json()
        oc["models"]["providers"]["local"]["apiKey"] = key
        return _cfg(tmp_path, oc)

    @pytest.fixture(autouse=True)
    def _no_env_url(self, monkeypatch):
        monkeypatch.delenv("LOCAL_MODEL_URL", raising=False)

    def test_apply_records_the_server(self, cfg):
        env = self._env(cfg)
        r = _post(cfg, ["qwen3.5", "llama3-text", "qwen4"])
        assert r.status_code == 200
        assert env.read_text().splitlines() == [
            "OPENROUTER_API_KEY=sk-or-test",
            f"LOCAL_MODEL_URL={BASE}",
        ]
        assert _marker(cfg).exists()

    def test_apply_records_the_key(self, tmp_path):
        cfg = self._keyed(tmp_path)
        env = self._env(cfg)
        r = _post(cfg, ["qwen3.5", "llama3-text", "qwen4"])
        assert r.status_code == 200
        assert "LOCAL_MODEL_API_KEY=broker-secret" in env.read_text().splitlines()
        assert "broker-secret" not in r.text

    def test_recorded_server_is_left_alone(self, cfg):
        env = self._env(cfg)
        env.write_text("LOCAL_MODEL_URL=http://elsewhere:8080\n")
        assert _post(cfg, ["qwen3.5", "llama3-text", "qwen4"]).status_code == 200
        assert env.read_text() == "LOCAL_MODEL_URL=http://elsewhere:8080\n"

    def test_server_named_in_the_environment_is_left_alone(self, cfg, monkeypatch):
        monkeypatch.setenv("LOCAL_MODEL_URL", "http://host.docker.internal:11434")
        env = self._env(cfg)
        assert _post(cfg, ["qwen3.5", "llama3-text", "qwen4"]).status_code == 200
        assert env.read_text() == "OPENROUTER_API_KEY=sk-or-test\n"

    def test_no_change_records_nothing(self, cfg):
        env = self._env(cfg)
        assert _post(cfg, ["qwen3.5", "llama3-text"]).status_code == 200
        assert env.read_text() == "OPENROUTER_API_KEY=sk-or-test\n"

    @pytest.mark.parametrize("key", ["two words", "dollar$sign"])
    def test_409_for_a_key_the_provider_file_cannot_hold(self, tmp_path, key):
        cfg = self._keyed(tmp_path, key)
        env = self._env(cfg)
        r = _post(cfg, ["qwen3.5", "llama3-text", "qwen4"])
        assert r.status_code == 409
        assert key not in r.text
        assert env.read_text() == "OPENROUTER_API_KEY=sk-or-test\n"
        assert not _marker(cfg).exists()

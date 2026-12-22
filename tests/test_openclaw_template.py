"""Tests for the golden openclaw.json template and its helpers.

Covers the roadmap's test contract: the template parses; every known-required
baseline key is present with the required value; every model entry referenced
by an agent has a complete 4-field pricing block (and the executor/reviewer
picks are multimodal); no secret-shaped values; env-substitution placeholders
well-formed. Plus the acceptance run: rendering the template with test
env values and pointing the doctor's config-level checks at it comes back all
green, including the new template_conformance check.

Hermetic: the template is read from the repo checkout (a committed file, not
operator state); rendered configs land under tmp_path.
"""

from __future__ import annotations

import json
import os
import re
from pathlib import Path

import pytest

from autodev.installer import doctor
from autodev.installer.model_overrides import apply_model_overrides
from autodev.installer.openclaw_template import (
    OPENCLAW_INPUT_MODALITIES,
    TEMPLATE_ENV_VARS,
    TEMPLATE_MODEL_DEFAULTS,
    TEMPLATE_PLACEHOLDER_RE,
    TEMPLATE_REQUIRED_VARS,
    drop_unsupported_input_modalities,
    load_template,
    reconcile_config_to_template,
    render_template_text,
    template_conformance_issues,
    template_path,
    template_placeholders,
)

_REPO_ROOT = Path(__file__).resolve().parents[1]
_TEMPLATE_PATH = Path(template_path(str(_REPO_ROOT)))

AGENT_IDS = (
    "planner", "executor", "reviewer", "escalation", "prd-creator", "roadmap-converter",
)
ALWAYS_APPLY = (
    "Always-Apply: Integration Wiring",
    "Always-Apply: Testing Quality",
    "Always-Apply: Orchestrator Control",
)
PRICING_FIELDS = ("input", "output", "cacheRead", "cacheWrite")

_TEST_ENV = {
    "HOOKS_TOKEN": "test-hooks-token-0123456789",
    "GATEWAY_TOKEN": "test-gateway-token-0123456789",
}


def _raw_text() -> str:
    return _TEMPLATE_PATH.read_text(encoding="utf-8")


def _template() -> dict:
    return load_template(str(_REPO_ROOT))


def _rendered() -> dict:
    return json.loads(render_template_text(_raw_text(), _TEST_ENV))


def _agents_by_id(data: dict) -> dict:
    return {e["id"]: e for e in data["agents"]["list"]}


def _resolve_model_ref(primary: str) -> str:
    """Resolve a model.primary value (placeholder or literal) to a model ref."""
    m = TEMPLATE_PLACEHOLDER_RE.fullmatch(primary)
    if m:
        return TEMPLATE_MODEL_DEFAULTS[m.group(1)]
    return primary


# ── template parses ──────────────────────────────────────────────────────────

class TestTemplateParses:
    def test_file_exists_and_parses(self):
        assert _TEMPLATE_PATH.is_file()
        data = json.loads(_raw_text())
        assert isinstance(data, dict)

    def test_load_template_helper(self):
        assert isinstance(_template(), dict)


# ── known-required baseline ──────────────────────────────────────────────────

class TestRequiredBaseline:
    def test_hooks_block_shape(self):
        hooks = _template()["hooks"]
        assert hooks["enabled"] is True
        assert hooks["allowRequestSessionKey"] is True
        assert hooks["token"] == "${HOOKS_TOKEN}"
        assert "pipeline:" in hooks["allowedSessionKeyPrefixes"]
        assert "ideas:" in hooks["allowedSessionKeyPrefixes"]
        assert set(hooks["allowedAgentIds"]) == set(AGENT_IDS)
        assert hooks["defaultSessionKey"].startswith("pipeline:")

    def test_heartbeat_disabled(self):
        assert _template()["agents"]["defaults"]["heartbeat"]["every"] == "0m"

    def test_tools_profile_coding(self):
        assert _template()["tools"]["profile"] == "coding"

    def test_context_limits_on_agents(self):
        by_id = _agents_by_id(_template())
        assert set(by_id) == set(AGENT_IDS)
        for aid in AGENT_IDS:
            assert by_id[aid]["bootstrapMaxChars"] == 32000, aid
        for aid in ("planner", "executor", "reviewer"):
            assert by_id[aid]["contextLimits"]["postCompactionMaxChars"] == 8000, aid

    def test_postcompaction_sections(self):
        sections = _template()["agents"]["defaults"]["compaction"][
            "postCompactionSections"
        ]
        for name in ALWAYS_APPLY:
            assert name in sections, name

    def test_plugin_entry_with_conversation_access(self):
        plugins = _template()["plugins"]
        assert "autodev-pipeline-signals" in plugins["allow"]
        entry = plugins["entries"]["autodev-pipeline-signals"]
        assert entry["enabled"] is True
        assert entry["hooks"]["allowConversationAccess"] is True

    def test_playwright_mcp_registered(self):
        server = _template()["mcp"]["servers"]["playwright"]
        assert server["command"] == "npx"
        assert any("@playwright/mcp" in a for a in server["args"])

    def test_pricing_enabled(self):
        assert _template()["models"]["pricing"]["enabled"] is True

    def test_escalation_tool_policy(self):
        # Security constraint: escalation is notify-only (read/write/message,
        # never edit/exec/browser). The template must not weaken it.
        esc = _agents_by_id(_template())["escalation"]
        tools = esc["tools"]
        assert set(tools["alsoAllow"]) == {"read", "write", "message"}
        for denied in ("edit", "apply_patch", "exec", "process", "browser"):
            assert denied in tools["deny"], denied

    def test_no_baked_version_or_operator_blocks(self):
        # Gateway-owned bookkeeping and operator-personal blocks must not ship.
        data = _template()
        for absent in ("meta", "wizard", "auth", "bindings", "channels", "messages"):
            assert absent not in data, absent


# ── agent-referenced models carry complete pricing ───────────────────────────

class TestModelPricing:
    def _openrouter_models(self) -> dict:
        data = _template()
        return {
            m["id"]: m
            for m in data["models"]["providers"]["openrouter"]["models"]
        }

    def _referenced_model_ids(self) -> set[str]:
        data = _template()
        refs = {data["agents"]["defaults"]["model"]["primary"]}
        for entry in data["agents"]["list"]:
            refs.add(entry["model"]["primary"])
        ids = set()
        for ref in refs:
            resolved = _resolve_model_ref(ref)
            assert resolved.startswith("openrouter/"), resolved
            ids.add(resolved[len("openrouter/"):])
        return ids

    def test_every_referenced_model_has_complete_pricing(self):
        models = self._openrouter_models()
        for mid in self._referenced_model_ids():
            assert mid in models, f"referenced model {mid} not shipped in the template"
            cost = models[mid]["cost"]
            for field in PRICING_FIELDS:
                assert field in cost, f"{mid}: missing cost.{field}"
                v = cost[field]
                assert isinstance(v, (int, float)) and not isinstance(v, bool), (
                    f"{mid}: cost.{field} not numeric"
                )
                assert v >= 0, f"{mid}: cost.{field} negative"
            assert cost["input"] > 0 and cost["output"] > 0, mid

    def test_every_shipped_model_is_referenced(self):
        # Every model an agent points its `model.primary` at must be shipped and
        # priced. The reverse is NOT required: a shipped model may be a
        # non-default, env-selectable option (e.g. minimax/minimax-m3 stays
        # shipped and priced while no default references it, still selectable via
        # PLANNER_MODEL). See deploy/CONFIG-AUDIT.md agents.list[planner].
        shipped = set(self._openrouter_models())
        referenced = self._referenced_model_ids()
        assert referenced <= shipped, referenced - shipped

    def test_vision_role_defaults_are_multimodal(self):
        # Executor/reviewer: screenshot-based visual review. Prd-creator: Ideas
        # chat attachments (per-role model selection roadmap, Stage B). The
        # doctor's model_modality check hard-fails a text-only reviewer or
        # prd-creator, so these defaults must never regress to text-only.
        models = self._openrouter_models()
        for var in ("EXECUTOR_MODEL", "REVIEWER_MODEL", "PRD_MODEL"):
            ref = TEMPLATE_MODEL_DEFAULTS[var]
            mid = ref[len("openrouter/"):]
            assert "image" in models[mid]["input"], (
                f"{var} default {mid} must accept image input"
            )

    def test_every_shipped_model_is_fully_specified(self):
        # Every picker entry is selectable from the dashboard, so each must be
        # complete, not only the defaults: a full pricing block, a context
        # window, a max output and input modalities. This checks shape and sign;
        # the values come from OpenRouter's public model list.
        for mid, m in self._openrouter_models().items():
            cost = m["cost"]
            for field in PRICING_FIELDS:
                v = cost.get(field)
                assert isinstance(v, (int, float)) and not isinstance(v, bool), (
                    f"{mid}: cost.{field} missing or not numeric"
                )
                assert v >= 0, f"{mid}: cost.{field} negative"
            assert cost["input"] > 0 and cost["output"] > 0, mid
            for field in ("contextWindow", "maxTokens"):
                assert isinstance(m.get(field), int) and m[field] > 0, f"{mid}: {field}"
            assert "text" in m["input"], mid

    def test_input_modalities_are_ones_openclaw_accepts(self):
        # OpenRouter reports "video" for several of these models, but the
        # pinned OpenClaw validates every agent's model catalog against a
        # schema that allows only text and image input, and one entry listing
        # anything else fails that agent's whole catalog at boot.
        for mid, m in self._openrouter_models().items():
            unsupported = sorted(set(m["input"]) - set(OPENCLAW_INPUT_MODALITIES))
            assert not unsupported, f"{mid}: OpenClaw rejects input {unsupported}"

    def test_default_role_models(self):
        # X, 2026-11-03: the planner and roadmap-converter take their family's
        # latest model; the image roles (executor, reviewer, prd-creator) run on
        # DeepSeek V4.1 Flash, the cheap image-capable model the project is
        # built around, instead of Kimi K3.1 Pro at $2/$10 per million tokens.
        # X, 2026-11-09: escalation runs on DeepSeek V4.1 Flash too.
        # X, 2026-12-15: those four roles move to its 1214 version. A change
        # here is a deliberate default decision.
        assert TEMPLATE_MODEL_DEFAULTS == {
            "PLANNER_MODEL": "openrouter/z-ai/glm-5.3",
            "EXECUTOR_MODEL": "openrouter/deepseek/deepseek-v4.1-flash-1214",
            "REVIEWER_MODEL": "openrouter/deepseek/deepseek-v4.1-flash-1214",
            "PRD_MODEL": "openrouter/deepseek/deepseek-v4.1-flash-1214",
            "ROADMAP_MODEL": "openrouter/z-ai/glm-5.3",
            "ESCALATION_MODEL": "openrouter/deepseek/deepseek-v4.1-flash-1214",
        }

    def test_shipped_set_is_the_picker(self):
        # X, 2026-12-15: each popular family keeps its latest two versions plus
        # its flash variant where OpenRouter lists one; DeepSeek's two are V4.1
        # Flash 1214 and 1017, beside V4 Pro. X, 2026-12-21: Mistral joins with
        # Mistral 5 Flash and Nano. A change here should be a deliberate picker
        # decision, not drift.
        assert sorted(self._openrouter_models()) == [
            "deepseek/deepseek-v4-pro-0813",
            "deepseek/deepseek-v4.1-flash-1017",
            "deepseek/deepseek-v4.1-flash-1214",
            "minimax/minimax-m3",
            "minimax/minimax-m3.1-flash",
            "minimax/minimax-m4",
            "mistralai/mistral-5-flash",
            "mistralai/mistral-5-nano",
            "moonshotai/kimi-k3.1-pro",
            "qwen/qwen3.8-27b",
            "qwen/qwen3.8-flash",
            "qwen/qwen4-35b-a3b",
            "z-ai/glm-5.3",
            "z-ai/glm-5.3-flash",
            "z-ai/glm-5.4",
        ]


class TestMinimaxRouting:
    @pytest.mark.parametrize(
        "mid", ["minimax/minimax-m4", "minimax/minimax-m3", "minimax/minimax-m3.1-flash"]
    )
    def test_minimax_entries_carry_no_provider_pins(self, mid):
        # MiniMax models must not pin provider routing. `require_parameters: true`
        # made OpenRouter reject with 404 model_not_found whenever OpenClaw's
        # emitted param set had no single minimax-m3 endpoint supporting all of
        # it, so the agent silently never replied. Dropped from both template
        # locations; neither require_parameters nor ignore may return, and the
        # M4 and M3.1 Flash entries follow the same rule.
        data = _template()
        entry = next(
            m
            for m in data["models"]["providers"]["openrouter"]["models"]
            if m["id"] == mid
        )
        entry_provider = entry.get("params", {}).get("provider", {})
        assert "ignore" not in entry_provider
        assert "require_parameters" not in entry_provider
        defaults = data["agents"]["defaults"]["models"].get(f"openrouter/{mid}", {})
        defaults_provider = defaults.get("params", {}).get("provider", {})
        assert "ignore" not in defaults_provider
        assert "require_parameters" not in defaults_provider


class TestSamplingParams:
    def test_params_blocks_only_on_validated_lines(self):
        # Sampling blocks carry over only to the direct successors of entries
        # that had one and only where OpenRouter lists temperature and top_p as
        # supported: Qwen3.8 27B and GLM 5.3. Flash variants, DeepSeek and
        # MiniMax run on provider defaults.
        defaults = _template()["agents"]["defaults"]["models"]
        assert set(defaults) == {
            "openrouter/qwen/qwen3.8-27b",
            "openrouter/z-ai/glm-5.3",
        }
        for ref, block in defaults.items():
            assert block == {"params": {"temperature": 0.6, "top_p": 0.95}}, ref

    def test_kimi_k3_1_pro_has_no_sampling_params(self):
        # Only the Qwen and GLM sampling values were validated in pipeline runs,
        # so kimi-k3.1-pro gets no `agents.defaults.models` params block and
        # runs on provider defaults (as X's July Kimi K3 edit did for K3).
        defaults = _template()["agents"]["defaults"]["models"]
        assert "openrouter/moonshotai/kimi-k3.1-pro" not in defaults


# ── no secret-shaped values ──────────────────────────────────────────────────

_SECRET_PATTERNS = (
    re.compile(r"\b[0-9a-fA-F]{32,}\b"),          # hex tokens (hooks/gateway style)
    re.compile(r"\bsk-[A-Za-z0-9_-]{8,}\b"),      # provider API keys
    re.compile(r"\bAIza[0-9A-Za-z_-]{20,}\b"),    # Google API keys
    re.compile(r"\+\d{10,}\b"),                    # phone numbers
    re.compile(r"\b[A-Za-z0-9+/]{40,}=\b"),       # base64 blobs
)


def _iter_strings(node, path=""):
    if isinstance(node, dict):
        for k, v in node.items():
            yield from _iter_strings(v, f"{path}.{k}" if path else str(k))
    elif isinstance(node, list):
        for i, v in enumerate(node):
            yield from _iter_strings(v, f"{path}[{i}]")
    elif isinstance(node, str):
        yield path, node


class TestNoSecrets:
    def test_no_secret_shaped_string_values(self):
        offenders = [
            (path, s)
            for path, s in _iter_strings(_template())
            for pat in _SECRET_PATTERNS
            if pat.search(s)
        ]
        assert offenders == [], f"secret-shaped values in template: {offenders}"

    def test_token_fields_are_placeholders(self):
        data = _template()
        assert data["hooks"]["token"] == "${HOOKS_TOKEN}"
        assert data["gateway"]["auth"]["token"] == "${GATEWAY_TOKEN}"

    def test_control_ui_allows_loopback_origins(self):
        # The Control UI rejects any browser origin not on this list; the
        # loopback origins let the operator open it from the host loopback
        # publish (18789) with no manual origin edit.
        origins = _template()["gateway"]["controlUi"]["allowedOrigins"]
        assert "http://127.0.0.1:18789" in origins
        assert "http://localhost:18789" in origins


# ── placeholder well-formedness + rendering ──────────────────────────────────

class TestPlaceholders:
    def test_every_dollar_is_a_wellformed_placeholder(self):
        text = _raw_text()
        # Strip every well-formed placeholder; no `$` may survive (catches
        # `$VAR`, `${lower}`, and unclosed `${` alike).
        leftover = TEMPLATE_PLACEHOLDER_RE.sub("", text)
        assert "$" not in leftover, "malformed $-token in template"

    def test_placeholder_set_matches_contract(self):
        found = template_placeholders(_raw_text())
        assert found == set(TEMPLATE_ENV_VARS)

    def test_render_with_test_env_is_valid_json_with_no_placeholders(self):
        rendered = render_template_text(_raw_text(), _TEST_ENV)
        assert "${" not in rendered
        data = json.loads(rendered)
        assert data["hooks"]["token"] == _TEST_ENV["HOOKS_TOKEN"]
        assert data["gateway"]["auth"]["token"] == _TEST_ENV["GATEWAY_TOKEN"]
        for entry in data["agents"]["list"]:
            assert entry["model"]["primary"].startswith("openrouter/")

    def test_model_env_overrides_win(self):
        env = dict(_TEST_ENV, EXECUTOR_MODEL="openrouter/custom/model-x")
        data = json.loads(render_template_text(_raw_text(), env))
        by_id = _agents_by_id(data)
        assert by_id["executor"]["model"]["primary"] == "openrouter/custom/model-x"
        # Unset vars still fall back to the audit defaults.
        assert by_id["planner"]["model"]["primary"] == TEMPLATE_MODEL_DEFAULTS["PLANNER_MODEL"]

    @pytest.mark.parametrize("missing", TEMPLATE_REQUIRED_VARS)
    def test_render_missing_required_var_raises(self, missing):
        env = {k: v for k, v in _TEST_ENV.items() if k != missing}
        with pytest.raises(ValueError, match=missing):
            render_template_text(_raw_text(), env)

    def test_render_does_not_escape_substituted_values(self):
        # render_template_text substitutes verbatim into a quoted JSON string, so
        # a stray " in a model value breaks that string (invalid JSON, or an
        # injected sibling key). This is why the dashboard write sites reject "
        # and \\ before a value can reach a *_MODEL knob; that guard is
        # load-bearing, keep it.
        env = dict(_TEST_ENV, EXECUTOR_MODEL='local/x"')
        rendered = render_template_text(_raw_text(), env)
        assert 'local/x"' in rendered  # substituted raw, not escaped to local/x\"
        with pytest.raises(json.JSONDecodeError):
            json.loads(rendered)


# ── conformance checker unit behavior ────────────────────────────────────────

class TestConformanceIssues:
    def test_rendered_config_conforms_to_template(self):
        assert template_conformance_issues(_template(), _rendered()) == []

    def test_extra_live_keys_and_entries_tolerated(self):
        live = _rendered()
        live["meta"] = {"lastTouchedVersion": "2026.6.11"}
        live["agents"]["list"].append({"id": "personal-assistant"})
        live["hooks"]["allowedAgentIds"].append("personal-assistant")
        assert template_conformance_issues(_template(), live) == []

    def test_drifted_scalar_reported(self):
        live = _rendered()
        live["tools"]["profile"] = "minimal"
        issues = template_conformance_issues(_template(), live)
        assert any(i.startswith("tools.profile:") for i in issues)

    def test_missing_key_reported(self):
        live = _rendered()
        del live["agents"]["defaults"]["heartbeat"]
        issues = template_conformance_issues(_template(), live)
        assert any("agents.defaults.heartbeat" in i for i in issues)

    def test_missing_agent_entry_reported(self):
        live = _rendered()
        live["agents"]["list"] = [
            e for e in live["agents"]["list"] if e["id"] != "reviewer"
        ]
        issues = template_conformance_issues(_template(), live)
        assert any("agents.list[id=reviewer]" in i for i in issues)

    def test_blanked_placeholder_target_reported(self):
        live = _rendered()
        live["hooks"]["token"] = ""
        issues = template_conformance_issues(_template(), live)
        assert any(i.startswith("hooks.token:") for i in issues)

    def test_bool_int_confusion_is_drift(self):
        live = _rendered()
        live["hooks"]["enabled"] = 1
        issues = template_conformance_issues(_template(), live)
        assert any(i.startswith("hooks.enabled:") for i in issues)


# ── acceptance: doctor config-level checks against the rendered template ─────

@pytest.fixture
def rendered_root(tmp_path):
    """A fake OPENCLAW_ROOT whose openclaw.json is the rendered template."""
    oc = tmp_path / "openclaw"
    oc.mkdir()
    (oc / "openclaw.json").write_text(
        render_template_text(_raw_text(), _TEST_ENV), encoding="utf-8"
    )
    return {
        "openclaw_root": str(oc),
        # The real repo checkout: template_conformance reads the committed
        # template file (read-only), never operator state.
        "autodev_repo_path": str(_REPO_ROOT),
    }


class TestDoctorAgainstRenderedTemplate:
    CONFIG_LEVEL_CHECKS = (
        doctor.check_openclaw_json,
        doctor.check_hooks_baseline,
        doctor.check_agents_registered,
        doctor.check_context_limits,
        doctor.check_tools_profile,
        doctor.check_heartbeat_disabled,
    )

    def test_config_level_checks_all_green(self, rendered_root):
        for check in self.CONFIG_LEVEL_CHECKS:
            result = check(rendered_root)
            assert result.status == "ok", (result.id, result.detail)

    def test_template_conformance_ok_in_owned_mode(self, rendered_root, monkeypatch):
        monkeypatch.setenv("OWNED_OPENCLAW", "1")
        result = doctor.check_template_conformance(rendered_root)
        assert result.status == "ok", result.detail

    def test_template_conformance_skipped_outside_owned_mode(
        self, rendered_root, monkeypatch
    ):
        monkeypatch.delenv("OWNED_OPENCLAW", raising=False)
        assert doctor.check_template_conformance(rendered_root).status == "skipped"
        monkeypatch.setenv("OWNED_OPENCLAW", "0")
        assert doctor.check_template_conformance(rendered_root).status == "skipped"

    def test_template_conformance_fails_on_drift(self, rendered_root, monkeypatch):
        monkeypatch.setenv("OWNED_OPENCLAW", "1")
        path = os.path.join(rendered_root["openclaw_root"], "openclaw.json")
        with open(path) as f:
            data = json.load(f)
        data["agents"]["defaults"]["heartbeat"]["every"] = "5m"
        with open(path, "w") as f:
            json.dump(data, f)
        result = doctor.check_template_conformance(rendered_root)
        assert result.status == "fail"
        assert "heartbeat" in result.detail
        assert result.fix_hint

    def test_template_conformance_fails_on_missing_template(
        self, rendered_root, tmp_path, monkeypatch
    ):
        monkeypatch.setenv("OWNED_OPENCLAW", "1")
        config = dict(rendered_root, autodev_repo_path=str(tmp_path / "empty-repo"))
        result = doctor.check_template_conformance(config)
        assert result.status == "fail"
        assert "not found" in result.detail

    def test_template_conformance_ok_with_applied_overlay(
        self, rendered_root, tmp_path, monkeypatch
    ):
        # A legitimate dashboard edit (the overlay) must not read as drift.
        monkeypatch.setenv("OWNED_OPENCLAW", "1")
        ref = "openrouter/moonshotai/kimi-k3.1-pro"
        overrides = {ref: {"cost": {"input": 0.9}, "contextWindow": 131_072}}
        overlay = tmp_path / "model-overrides.json"
        overlay.write_text(json.dumps({"models": overrides}), encoding="utf-8")
        live_path = os.path.join(rendered_root["openclaw_root"], "openclaw.json")
        with open(live_path) as f:
            live = json.load(f)
        with open(live_path, "w") as f:
            json.dump(apply_model_overrides(live, overrides), f)
        config = dict(rendered_root, model_overrides_path=str(overlay))
        assert doctor.check_template_conformance(config).status == "ok"

    def test_template_conformance_still_fails_on_unoverridden_key_drift(
        self, rendered_root, tmp_path, monkeypatch
    ):
        # The overlay owns contextWindow here, not cost; a cost drift is still
        # caught (the whole key category is not blanket-excluded).
        monkeypatch.setenv("OWNED_OPENCLAW", "1")
        ref = "openrouter/moonshotai/kimi-k3.1-pro"
        overrides = {ref: {"contextWindow": 131_072}}
        overlay = tmp_path / "model-overrides.json"
        overlay.write_text(json.dumps({"models": overrides}), encoding="utf-8")
        live_path = os.path.join(rendered_root["openclaw_root"], "openclaw.json")
        with open(live_path) as f:
            live = apply_model_overrides(json.load(f), overrides)
        kimi = next(
            m
            for m in live["models"]["providers"]["openrouter"]["models"]
            if m["id"] == "moonshotai/kimi-k3.1-pro"
        )
        kimi["cost"]["input"] = 999.0
        with open(live_path, "w") as f:
            json.dump(live, f)
        config = dict(rendered_root, model_overrides_path=str(overlay))
        result = doctor.check_template_conformance(config)
        assert result.status == "fail"
        assert "cost" in result.detail


# ── reconcile: the write-side inverse of conformance (boot self-heal) ────────

class TestReconcile:
    def test_noop_on_already_conformant_config(self):
        rendered = _rendered()
        assert reconcile_config_to_template(rendered, _rendered()) == rendered

    def test_round_trip_invariant_heals_drifted_config(self):
        """The core guarantee: whatever the drift, the reconciled config
        conforms against the (raw) template exactly as the doctor checks it."""
        live = _rendered()
        live["tools"]["profile"] = "hacked"          # drifted pinned scalar
        del live["models"]["pricing"]                # missing pinned subtree
        live["agents"]["list"] = [                   # a dropped pinned agent
            e for e in live["agents"]["list"] if e["id"] != "reviewer"
        ]
        live["hooks"]["enabled"] = 1                 # bool/int drift
        reconciled = reconcile_config_to_template(_rendered(), live)
        assert template_conformance_issues(_template(), reconciled) == []

    def test_heals_drifted_scalar(self):
        live = _rendered()
        live["tools"]["profile"] = "minimal"
        reconciled = reconcile_config_to_template(_rendered(), live)
        assert reconciled["tools"]["profile"] == _rendered()["tools"]["profile"]

    def test_restores_missing_key(self):
        live = _rendered()
        del live["models"]["pricing"]
        reconciled = reconcile_config_to_template(_rendered(), live)
        assert reconciled["models"]["pricing"] == _rendered()["models"]["pricing"]

    def test_restores_missing_agent_by_id(self):
        live = _rendered()
        live["agents"]["list"] = [
            e for e in live["agents"]["list"] if e["id"] != "escalation"
        ]
        reconciled = reconcile_config_to_template(_rendered(), live)
        assert any(e["id"] == "escalation" for e in reconciled["agents"]["list"])

    def test_preserves_operator_extras(self):
        """Keys/entries the template does not declare survive untouched: extra
        providers, extra agents, extra scalar-list members, bookkeeping blocks."""
        live = _rendered()
        live["meta"] = {"wizard": True}                              # bookkeeping
        live["models"]["providers"]["custom"] = {"baseUrl": "x"}     # extra provider
        live["agents"]["list"].append({"id": "assistant"})           # extra agent
        live["plugins"]["allow"].append("my-plugin")                 # extra list member
        reconciled = reconcile_config_to_template(_rendered(), live)
        assert reconciled["meta"] == {"wizard": True}
        assert reconciled["models"]["providers"]["custom"] == {"baseUrl": "x"}
        assert any(e["id"] == "assistant" for e in reconciled["agents"]["list"])
        assert reconciled["plugins"]["allow"].count("my-plugin") == 1

    def test_scalar_list_member_added_once_not_duplicated(self):
        live = _rendered()
        # Drop a required plugins.allow member; reconcile must re-add exactly one.
        live["plugins"]["allow"] = [
            p for p in live["plugins"]["allow"] if p != "autodev-pipeline-signals"
        ]
        reconciled = reconcile_config_to_template(_rendered(), live)
        assert reconciled["plugins"]["allow"].count("autodev-pipeline-signals") == 1

    def test_reapplies_changed_model_env(self):
        """A changed *_MODEL env value takes effect on reconcile (first-boot-only
        rendering ignored it), because the model.primary leaf is template-owned."""
        env = dict(_TEST_ENV, EXECUTOR_MODEL="openrouter/z-ai/glm-5.2")
        rendered = json.loads(render_template_text(_raw_text(), env))
        reconciled = reconcile_config_to_template(rendered, _rendered())
        ex = _agents_by_id(reconciled)["executor"]
        assert ex["model"]["primary"] == "openrouter/z-ai/glm-5.2"

    def test_does_not_mutate_live(self):
        live = _rendered()
        live["tools"]["profile"] = "drifted"
        before = json.loads(json.dumps(live))
        reconcile_config_to_template(_rendered(), live)
        assert live == before

    def test_no_placeholder_literal_leaks_when_rendered(self):
        """Reconcile is fed a rendered template, so no ${VAR} literal is ever
        written into the live config even when a whole subtree is restored."""
        live = _rendered()
        del live["hooks"]["token"]  # drop a placeholder-sourced leaf
        reconciled = reconcile_config_to_template(_rendered(), live)
        assert "${" not in json.dumps(reconciled)
        assert reconciled["hooks"]["token"] == _TEST_ENV["HOOKS_TOKEN"]


# ── input modalities OpenClaw rejects (boot migration) ───────────────────────

class TestDropUnsupportedInputModalities:
    def test_openclaw_accepts_text_and_image_only(self):
        # OpenClaw 2026.6.11's models.json schema allows exactly the literals
        # "text" and "image" as input items. Widen this only with an OpenClaw
        # release whose schema does.
        assert OPENCLAW_INPUT_MODALITIES == ("text", "image")

    def test_cuts_rejected_modalities_from_every_provider(self):
        config = {
            "models": {
                "providers": {
                    "openrouter": {
                        "models": [
                            {"id": "minimax/minimax-m3", "input": ["text", "image", "video"]},
                            {"id": "z-ai/glm-5.3", "input": ["text"]},
                        ]
                    },
                    "local": {"models": [{"id": "omni", "input": ["text", "audio", "image"]}]},
                }
            }
        }
        cleaned, refs = drop_unsupported_input_modalities(config)
        providers = cleaned["models"]["providers"]
        assert providers["openrouter"]["models"][0]["input"] == ["text", "image"]
        assert providers["openrouter"]["models"][1]["input"] == ["text"]
        assert providers["local"]["models"][0]["input"] == ["text", "image"]
        assert refs == ["openrouter/minimax/minimax-m3", "local/omni"]
        # The caller's config is not mutated.
        assert config["models"]["providers"]["openrouter"]["models"][0]["input"][-1] == "video"

    def test_entry_left_with_nothing_falls_back_to_text(self):
        config = {"models": {"providers": {"p": {"models": [{"id": "m", "input": ["video"]}]}}}}
        cleaned, refs = drop_unsupported_input_modalities(config)
        assert cleaned["models"]["providers"]["p"]["models"][0]["input"] == ["text"]
        assert refs == ["p/m"]

    def test_conformant_config_returned_as_is(self):
        rendered = _rendered()
        cleaned, refs = drop_unsupported_input_modalities(rendered)
        assert cleaned is rendered
        assert refs == []

    @pytest.mark.parametrize(
        "config",
        [
            None,
            [],
            {},
            {"models": []},
            {"models": {"providers": []}},
            {"models": {"providers": {"p": "x"}}},
            {"models": {"providers": {"p": {"models": {}}}}},
            {"models": {"providers": {"p": {"models": ["x", {"id": "m"}, {"id": "n", "input": "text"}]}}}},
        ],
    )
    def test_tolerates_malformed_shapes(self, config):
        cleaned, refs = drop_unsupported_input_modalities(config)
        assert cleaned is config
        assert refs == []

    def test_upgraded_volume_loses_video_after_reconcile(self):
        # The path every boot runs: v1.1.0 shipped MiniMax M3 with "video", and
        # reconcile keeps extra scalar-list items by design, so the reconciled
        # config still carries it until this migration cuts it.
        live = _rendered()
        minimax = next(
            m for m in live["models"]["providers"]["openrouter"]["models"]
            if m["id"] == "minimax/minimax-m3"
        )
        minimax["input"] = ["text", "image", "video"]
        reconciled = reconcile_config_to_template(_rendered(), live)
        kept = next(
            m for m in reconciled["models"]["providers"]["openrouter"]["models"]
            if m["id"] == "minimax/minimax-m3"
        )
        assert "video" in kept["input"]
        cleaned, refs = drop_unsupported_input_modalities(reconciled)
        assert refs == ["openrouter/minimax/minimax-m3"]
        for provider in cleaned["models"]["providers"].values():
            for m in provider.get("models") or []:
                assert set(m.get("input") or []) <= set(OPENCLAW_INPUT_MODALITIES), m["id"]
        assert template_conformance_issues(_template(), cleaned) == []

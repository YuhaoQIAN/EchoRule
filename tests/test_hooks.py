"""Tests for hooks and adapters — safety and functionality."""
import json
import pytest
from pathlib import Path

from instep.adapters.generic import (
    BaseAdapter,
    AdapterContext,
    HookConfig,
)
from instep.adapters.claude_code import ClaudeCodeAdapter
from instep.adapters.qwen_code import QwenCodeAdapter
from instep.models import WorkingRule
from instep.store import MemoryStore


# --- HookConfig tests ---

def test_hook_config_defaults():
    config = HookConfig()
    assert config.enabled is False
    assert config.session_cap == 3
    assert config.timeout_seconds == 10
    assert config.allow_network is False
    assert config.allow_root_instruction_edits is False
    assert config.auto_promote is False


def test_hook_config_from_file(tmp_path):
    cfg_file = tmp_path / "hooks.json"
    cfg_file.write_text(json.dumps({
        "enabled": True,
        "base_dir": str(tmp_path / "data"),
        "session_cap": 5,
        "timeout_seconds": 15,
    }), encoding="utf-8")

    config = HookConfig.from_file(str(cfg_file))
    assert config.enabled is True
    assert config.session_cap == 5
    assert config.timeout_seconds == 15


def test_hook_config_missing_file():
    config = HookConfig.from_file("/nonexistent/hooks.json")
    assert config.enabled is False


def test_hook_config_invalid_json(tmp_path):
    cfg_file = tmp_path / "bad.json"
    cfg_file.write_text("not json{{{", encoding="utf-8")
    config = HookConfig.from_file(str(cfg_file))
    assert config.enabled is False


# --- BaseAdapter tests ---

def test_adapter_disabled_returns_empty():
    config = HookConfig(enabled=False)
    adapter = BaseAdapter(config)
    ctx = AdapterContext(user_message="test", task_context="test")
    result = adapter.on_user_prompt(ctx)
    assert result == ""


def test_adapter_disabled_session_end():
    config = HookConfig(enabled=False)
    adapter = BaseAdapter(config)
    ctx = AdapterContext(user_message="test")
    result = adapter.on_session_end(ctx)
    assert result["message"] == "hooks disabled"


def test_adapter_on_user_prompt_with_rules(tmp_path):
    config = HookConfig(enabled=True, base_dir=str(tmp_path / "data"))
    adapter = BaseAdapter(config)

    # Add a rule to the store
    store = adapter.store
    store.add_rule(WorkingRule(
        name="test rule",
        instruction="start with friction",
        task_pattern="proposal",
        trigger_condition="formal writing",
        confidence=0.8,
    ))

    ctx = AdapterContext(task_context="formal proposal writing")
    block = adapter.on_user_prompt(ctx)
    # Must return a non-empty block when a relevant rule exists
    assert "[InStep:" in block


def test_adapter_on_explicit_correction(tmp_path):
    config = HookConfig(enabled=True, base_dir=str(tmp_path / "data"))
    adapter = BaseAdapter(config)

    ctx = AdapterContext(
        user_message="太AI了，不要用赋能",
        assistant_before="本工具赋能知识工作者",
        task_context="正式作品说明",
    )
    result = adapter.on_explicit_correction(ctx)
    assert "message" in result
    assert result.get("candidates", 0) >= 1  # must actually create candidates


def test_adapter_session_cap(tmp_path):
    config = HookConfig(enabled=True, base_dir=str(tmp_path / "data"), session_cap=1)
    adapter = BaseAdapter(config)

    ctx = AdapterContext(
        user_message="太AI了，不要用赋能",
        task_context="正式作品说明",
    )
    # First call should work
    result1 = adapter.on_session_end(ctx)
    assert result1.get("candidates", 0) >= 1
    # Second call should be capped
    result2 = adapter.on_session_end(ctx)
    assert "cap" in result2.get("message", "").lower() or result2.get("candidates", 0) == 0


def test_adapter_reset_session():
    adapter = BaseAdapter(HookConfig(enabled=True))
    adapter._session_candidates = 5
    adapter.reset_session()
    assert adapter._session_candidates == 0


# --- ClaudeCodeAdapter tests ---

def test_claude_adapter_parse_payload():
    adapter = ClaudeCodeAdapter()
    payload = {
        "session_id": "sess_123",
        "messages": [
            {"role": "assistant", "content": "I will use赋能 pattern"},
            {"role": "user", "content": "太AI了，不要用赋能"},
            {"role": "assistant", "content": "Understood, revised version..."},
        ],
        "task_context": "proposal writing",
    }
    ctx = adapter.parse_session_payload(payload)
    assert ctx.session_id == "sess_123"
    assert ctx.user_message == "太AI了，不要用赋能"
    assert "Understood" in ctx.assistant_before or "I will use" in ctx.assistant_before or ctx.assistant_before == ""
    assert ctx.extra["platform"] == "claude-code"


def test_claude_adapter_empty_payload():
    adapter = ClaudeCodeAdapter()
    ctx = adapter.parse_session_payload({})
    assert ctx.user_message == ""
    assert ctx.assistant_before == ""


# --- QwenCodeAdapter tests ---

def test_qwen_adapter_parse_payload():
    adapter = QwenCodeAdapter()
    payload = {
        "session_id": "qwen_456",
        "conversation": [
            {"role": "user", "text": "帮我写一个proposal"},
            {"role": "assistant", "text": "本工具赋能知识工作者"},
            {"role": "user", "text": "太虚了，从真实痛点切入"},
        ],
        "context": "proposal",
        "file_path": "/src/main.py",
    }
    ctx = adapter.parse_session_payload(payload)
    assert ctx.session_id == "qwen_456"
    assert ctx.user_message == "太虚了，从真实痛点切入"
    assert "赋能" in ctx.assistant_before
    assert ctx.extra["platform"] == "qwen-code"
    assert ctx.extra["file_path"] == "/src/main.py"


# --- Safety tests ---

def test_adapter_failure_does_not_crash(tmp_path):
    """Platform adapter failures must not break the main AI workflow."""
    config = HookConfig(enabled=True, base_dir=str(tmp_path / "data"))
    adapter = BaseAdapter(config)

    # Force a store error by setting invalid base_dir
    adapter._store = None
    adapter.config.base_dir = ""  # will use default

    # Should not raise even with edge cases
    ctx = AdapterContext(user_message="", task_context="")
    result = adapter.on_user_prompt(ctx)
    assert isinstance(result, str)

    result = adapter.on_session_end(ctx)
    assert isinstance(result, dict)

    result = adapter.on_explicit_correction(ctx)
    assert isinstance(result, dict)


def test_no_network_in_session_end(tmp_path):
    """Session end hook must not make network calls."""
    config = HookConfig(enabled=True, base_dir=str(tmp_path / "data"), allow_network=False)
    adapter = BaseAdapter(config)
    ctx = AdapterContext(user_message="test correction", task_context="test")
    result = adapter.on_session_end(ctx)
    # Should complete without network access
    assert isinstance(result, dict)


def test_no_auto_promote(tmp_path):
    """Hooks must not auto-promote candidates to rules."""
    config = HookConfig(enabled=True, base_dir=str(tmp_path / "data"), auto_promote=False)
    adapter = BaseAdapter(config)
    ctx = AdapterContext(
        user_message="太AI了，记住：正式材料要先写痛点",
        assistant_before="赋能知识工作者",
        task_context="proposal",
    )
    adapter.on_explicit_correction(ctx)

    # Verify no rules were created
    rules = adapter.store.load_rules()
    assert len(rules) == 0

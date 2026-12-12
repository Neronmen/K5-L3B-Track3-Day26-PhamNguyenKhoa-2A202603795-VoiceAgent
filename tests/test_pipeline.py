"""Smoke test phần Pipecat: dựng service và context mà không cần mạng hay mic.

Fail ở đây thường do (1) đổi provider mà chưa cập nhật services.py, hoặc
(2) nâng version Pipecat làm đổi API.
"""

from __future__ import annotations

import pytest

from voice_agent.config import load_config
from voice_agent.prompts import build_system_prompt
from voice_agent.services import build_llm, build_stt, build_tts, build_vad
from voice_agent.tools import SEARCH_KNOWLEDGE, knowledge_tool_schema, make_knowledge_handler


def test_bot_module_imports():
    import voice_agent.bot as bot

    assert callable(bot.bot)


@pytest.mark.parametrize(
    ("overrides", "stt_cls", "llm_cls", "tts_cls"),
    [
        ({}, "OpenAISTTService", "OpenAILLMService", "OpenAIRealtimeTTSService"),
        (
            {
                "LLM_PROVIDER": "anthropic",
                "ANTHROPIC_API_KEY": "sk-ant-test",
                "STT_PROVIDER": "deepgram",
                "DEEPGRAM_API_KEY": "dg-test",
                "STT_MODEL": "",
                "TTS_PROVIDER": "cartesia",
                "CARTESIA_API_KEY": "ck-test",
                "TTS_MODEL": "",
                "TTS_VOICE": "71a7ad14-091c-4e8e-a314-022ece01c121",
            },
            "DeepgramSTTService",
            "AnthropicLLMService",
            "CartesiaTTSService",
        ),
        (
            # Chỉ một key Gemini (Google AI Studio) cho cả STT, LLM, TTS.
            {
                "OPENAI_API_KEY": "",
                "GOOGLE_API_KEY": "AIza-test-not-a-real-key",
                "LLM_PROVIDER": "google",
                "STT_PROVIDER": "google",
                "TTS_PROVIDER": "google",
                "TTS_VOICE": "Kore",
                "TTS_INSTRUCTIONS": "Đọc tiếng Việt, giọng ấm.",
            },
            "GeminiSTTService",
            "GoogleLLMService",
            "GeminiTTSService",
        ),
    ],
)
def test_service_factory(base_env, overrides, stt_cls, llm_cls, tts_cls):
    cfg = load_config({**base_env, **overrides})
    cfg.validate()
    assert type(build_stt(cfg)).__name__ == stt_cls
    assert type(build_llm(cfg, build_system_prompt(cfg))).__name__ == llm_cls
    assert type(build_tts(cfg)).__name__ == tts_cls
    assert build_vad(cfg) is not None


def test_openai_compatible_base_url(base_env):
    cfg = load_config({**base_env, "LLM_BASE_URL": "http://localhost:11434/v1"})
    llm = build_llm(cfg, "x")
    assert "localhost:11434" in str(llm._client.base_url)


def test_tool_registers_on_llm(base_env):
    from voice_agent.knowledge import KnowledgeBase

    cfg = load_config(base_env)
    llm = build_llm(cfg, "x")
    kb = KnowledgeBase.from_file(cfg.knowledge_path)
    llm.register_function(SEARCH_KNOWLEDGE, make_knowledge_handler(kb, cfg))
    assert llm.has_function(SEARCH_KNOWLEDGE)
    assert knowledge_tool_schema().name == SEARCH_KNOWLEDGE


async def test_tool_handler_returns_result(base_env):
    from voice_agent.knowledge import KnowledgeBase

    cfg = load_config(base_env)
    kb = KnowledgeBase.from_file(cfg.knowledge_path)
    captured = {}

    class Params:
        arguments = {"query": "câu hỏi"}

        @staticmethod
        async def result_callback(result):
            captured.update(result)

    await make_knowledge_handler(kb, cfg)(Params())
    assert captured["found"] is True


async def test_tool_query_is_logged_to_transcript(base_env, tmp_path):
    from voice_agent.knowledge import KnowledgeBase
    from voice_agent.transcript import TranscriptLogger, read_transcript

    cfg = load_config(base_env)
    kb = KnowledgeBase.from_file(cfg.knowledge_path)
    log = TranscriptLogger("t", log_dir=tmp_path)

    class Params:
        arguments = {"query": "câu hỏi"}

        @staticmethod
        async def result_callback(result):
            pass

    await make_knowledge_handler(kb, cfg, log)(Params())
    (record,) = read_transcript(log.path)
    assert record["role"] == "tool"
    assert record["text"] == "câu hỏi"
    assert record["found"] is True
    assert record["top_question"] == "Câu hỏi?"


def test_system_prompt_enforces_voice_and_grounding(base_env):
    prompt = build_system_prompt(load_config({**base_env, "AGENT_NAME": "Mai"}))
    assert "Mai" in prompt
    assert SEARCH_KNOWLEDGE in prompt
    assert "markdown" in prompt


def test_google_tool_registers_on_llm(base_env):
    env = {**base_env, "GOOGLE_API_KEY": "AIza-test", "LLM_PROVIDER": "google"}
    cfg = load_config(env)
    llm = build_llm(cfg, build_system_prompt(cfg))
    llm.register_function(SEARCH_KNOWLEDGE, lambda params: None)
    assert SEARCH_KNOWLEDGE in llm._functions


def test_piper_tts_needs_no_key_and_uses_voice(base_env, monkeypatch):
    import pipecat.services.piper.tts as piper_tts

    captured = {}

    class FakePiper:
        Settings = piper_tts.PiperTTSService.Settings

        def __init__(self, *, settings):
            captured["voice"] = settings.voice

    # Không tải model thật trong test.
    monkeypatch.setattr(piper_tts, "PiperTTSService", FakePiper)
    env = {**base_env, "TTS_PROVIDER": "piper", "TTS_VOICE": "vi_VN-vais1000-medium"}
    cfg = load_config(env)
    cfg.validate()
    assert isinstance(build_tts(cfg), FakePiper)
    assert captured["voice"] == "vi_VN-vais1000-medium"
    assert "TTS_PROVIDER" not in cfg.summary()  # summary không lỗi khi provider không có key

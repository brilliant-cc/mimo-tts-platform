"""Retired mimo-v2-tts must never be called; legacy codes map to V2.5.

Xiaomi retired mimo-v2-tts on 2026-06-30 with mimo-v2.5-tts as the
official replacement. The current model family is mimo-v2.5-tts,
mimo-v2.5-tts-voicedesign and mimo-v2.5-tts-voiceclone.
"""
import asyncio
import uuid

import pytest

from app.config import settings
from app.infra.provider import MiMoProviderAdapter, canonical_model_code, resolve_api_model
from app.schemas.tts import CreateTTSRequest, RetryTaskRequest


def test_supported_v25_models_resolve():
    assert resolve_api_model("MiMo-V2.5-TTS") == "mimo-v2.5-tts"
    assert resolve_api_model("MiMo-V2.5-TTS-VoiceDesign") == "mimo-v2.5-tts-voicedesign"
    assert resolve_api_model("MiMo-V2.5-TTS-VoiceClone") == "mimo-v2.5-tts-voiceclone"


def test_retired_v2_model_maps_to_replacement():
    assert canonical_model_code("MiMo-V2-TTS") == "MiMo-V2.5-TTS"
    assert canonical_model_code("mimo-v2-tts") == "MiMo-V2.5-TTS"
    assert resolve_api_model("MiMo-V2-TTS") == "mimo-v2.5-tts"
    assert resolve_api_model("mimo-v2-tts") == "mimo-v2.5-tts"


def test_fallback_flags_default_off():
    req = CreateTTSRequest(request_id="r1", text="你好")
    assert req.enable_fallback is False
    assert RetryTaskRequest().force_fallback is False


def test_create_request_canonicalises_retired_model():
    req = CreateTTSRequest(request_id="r2", text="你好", model_code="MiMo-V2-TTS")
    assert req.model_code == "MiMo-V2.5-TTS"


@pytest.mark.anyio
async def test_task_with_retired_model_code_runs_on_v25(client):
    resp = await client.post("/api/v1/tts/tasks", json={
        "request_id": f"req_{uuid.uuid4().hex[:12]}",
        "text": "旧模型代码应自动映射到 V2.5",
        "model_code": "MiMo-V2-TTS",
        "enable_fallback": True,  # deprecated no-op, must not enable fallback
        "output_format": "wav",
    })
    assert resp.status_code == 200
    task_id = resp.json()["data"]["task_id"]

    detail = None
    for _ in range(20):
        await asyncio.sleep(0.3)
        resp = await client.get(f"/api/v1/tts/tasks/{task_id}")
        detail = resp.json()["data"]
        if detail["status"] not in ("queued", "running"):
            break

    assert detail["status"] == "succeeded"
    assert detail["model_code"] == "MiMo-V2.5-TTS"
    assert detail["final_model_code"] == "MiMo-V2.5-TTS"
    assert detail["fallback_used"] is False

    # force_fallback retry is also a no-op and stays on V2.5.
    resp = await client.post(
        f"/api/v1/tts/tasks/{task_id}/retry", json={"force_fallback": True}
    )
    assert resp.status_code == 200
    retry_id = resp.json()["data"]["task_id"]
    resp = await client.get(f"/api/v1/tts/tasks/{retry_id}")
    assert resp.json()["data"]["model_code"] == "MiMo-V2.5-TTS"
    assert resp.json()["data"]["fallback_used"] is False

def test_mimo_adapter_uses_bearer_auth(monkeypatch):
    monkeypatch.setattr(settings, "MIMO_API_KEY", "test-key")
    monkeypatch.setattr(settings, "MIMO_API_BASE", "https://api.xiaomimimo.com/v1")
    adapter = MiMoProviderAdapter()
    try:
        assert adapter.client.headers["authorization"] == "Bearer test-key"
    finally:
        asyncio.run(adapter.close())


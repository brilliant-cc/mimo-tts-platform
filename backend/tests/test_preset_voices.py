"""Preset (system) voice seed tests: idempotent seed, visibility, protection."""
import asyncio
import uuid

import pytest

from app.services.preset_voices import PRESET_VOICES, seed_preset_voices

EXPECTED_NAMES = [name for name, *_ in PRESET_VOICES]


async def _list_system_voices(client, user_id=None):
    headers = {"X-User-Id": str(user_id)} if user_id else {}
    resp = await client.get(
        "/api/v1/voice-profiles",
        params={"profile_type": "system"},
        headers=headers,
    )
    assert resp.status_code == 200
    return resp.json()["data"]


@pytest.mark.anyio
async def test_seed_preset_voices_idempotent(client):
    await seed_preset_voices()
    second = await seed_preset_voices()
    assert second == {"created": 0, "repaired": 0, "disabled_duplicates": 0}

    voices = await _list_system_voices(client)
    assert [v["name"] for v in voices] == EXPECTED_NAMES
    assert len(voices) == 8
    for voice in voices:
        assert voice["profile_type"] == "system"
        assert voice["provider_voice_id"] == voice["name"]
        assert voice["model_code"] == "MiMo-V2.5-TTS"
        assert voice["status"] == "active"
        assert voice["is_public"] == 1


@pytest.mark.anyio
async def test_preset_voices_visible_to_other_users(client):
    await seed_preset_voices()
    voices = await _list_system_voices(client, user_id=987654)
    assert [v["name"] for v in voices] == EXPECTED_NAMES


@pytest.mark.anyio
async def test_preset_voice_cannot_be_deleted_or_renamed(client):
    await seed_preset_voices()
    voices = await _list_system_voices(client)
    target = voices[0]

    resp = await client.delete(f"/api/v1/voice-profiles/{target['id']}")
    assert resp.status_code == 403

    resp = await client.patch(
        f"/api/v1/voice-profiles/{target['id']}", json={"name": "改名测试"}
    )
    assert resp.status_code == 403

    resp = await client.patch(
        f"/api/v1/voice-profiles/{target['id']}", json={"is_public": 0}
    )
    assert resp.status_code == 403

    resp = await client.get(f"/api/v1/voice-profiles/{target['id']}")
    detail = resp.json()["data"]
    assert detail["name"] == target["name"]
    assert detail["status"] == "active"
    assert detail["is_public"] == 1


@pytest.mark.anyio
async def test_mock_tts_task_with_preset_voice(client):
    await seed_preset_voices()
    voices = await _list_system_voices(client)
    preset = next(v for v in voices if v["name"] == "冰糖")

    resp = await client.post("/api/v1/tts/tasks", json={
        "request_id": f"req_{uuid.uuid4().hex[:12]}",
        "text": "用预置音色生成一段测试语音",
        "model_code": "MiMo-V2.5-TTS",
        "voice_profile_id": preset["id"],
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
    assert detail["audio_url"] is not None

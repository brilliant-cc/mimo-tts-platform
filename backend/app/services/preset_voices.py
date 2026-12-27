"""Official MiMo preset voices, seeded idempotently at application startup.

The preset list comes from the project's own optimisation notes
(docs/mimo-skill-optimization.md in the deployment docs): for MiMo-V2.5-TTS
the provider ``voice`` parameter is the preset name itself, so
``provider_voice_id`` stores the Chinese/English name verbatim.

Startup seeding (rather than an Alembic data migration) is used so that
existing databases created before the seed existed are repaired on the next
boot without a migration step, and so a preset that was manually disabled
or renamed in the DB is restored to its canonical state.
"""

import logging

from sqlalchemy import select

from app.db import async_session
from app.models.voice_profile import VoiceProfile

logger = logging.getLogger(__name__)

PRESET_MODEL_CODE = "MiMo-V2.5-TTS"

# (name/provider_voice_id, language_hint, gender_hint, description)
PRESET_VOICES: tuple[tuple[str, str, str, str], ...] = (
    ("冰糖", "中文", "女", "活泼少女"),
    ("茉莉", "中文", "女", "知性女声"),
    ("苏打", "中文", "男", "阳光少年"),
    ("白桦", "中文", "男", "成熟男声"),
    ("Mia", "英文", "女", "Lively girl"),
    ("Chloe", "英文", "女", "Sweet Dreamy"),
    ("Milo", "英文", "男", "Sunny boy"),
    ("Dean", "英文", "男", "Steady Gentle"),
)


async def seed_preset_voices() -> dict[str, int]:
    """Ensure exactly the 8 system preset voices exist and are active.

    Idempotent: matched on (profile_type="system", provider_voice_id).
    Existing rows are repaired to canonical values; duplicate rows for the
    same preset (e.g. from an earlier manual import) are disabled so the
    voice list shows each preset exactly once.

    Returns counts: {"created": n, "repaired": n, "disabled_duplicates": n}.
    """
    created = repaired = disabled_duplicates = 0
    async with async_session() as session:
        for name, language, gender, description in PRESET_VOICES:
            result = await session.execute(
                select(VoiceProfile)
                .where(
                    VoiceProfile.profile_type == "system",
                    VoiceProfile.provider_voice_id == name,
                )
                .order_by(VoiceProfile.id)
            )
            rows = result.scalars().all()
            if not rows:
                session.add(
                    VoiceProfile(
                        user_id=None,
                        profile_type="system",
                        name=name,
                        model_code=PRESET_MODEL_CODE,
                        provider_voice_id=name,
                        description=description,
                        gender_hint=gender,
                        language_hint=language,
                        status="active",
                        is_public=1,
                    )
                )
                created += 1
                continue

            canonical, duplicates = rows[0], rows[1:]
            desired = {
                "user_id": None,
                "name": name,
                "model_code": PRESET_MODEL_CODE,
                "description": description,
                "gender_hint": gender,
                "language_hint": language,
                "status": "active",
                "is_public": 1,
            }
            changed = False
            for field, value in desired.items():
                if getattr(canonical, field) != value:
                    setattr(canonical, field, value)
                    changed = True
            if changed:
                repaired += 1
            for duplicate in duplicates:
                if duplicate.status != "disabled":
                    duplicate.status = "disabled"
                    disabled_duplicates += 1
        await session.commit()

    counts = {
        "created": created,
        "repaired": repaired,
        "disabled_duplicates": disabled_duplicates,
    }
    if any(counts.values()):
        logger.info("Preset voice seed: %s", counts)
    return counts

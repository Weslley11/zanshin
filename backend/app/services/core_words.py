"""Núcleo do inglês falado: progresso por nível e frases prontas na revisão espaçada (FSRS)."""

from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.content.core_words import LEVELS, word_as_phrase
from app.models import ActivityLog, User
from app.services import plans as plan_service
from app.services import vocab as vocab_service
from app.services.missions import card_for_phrase

LANGUAGE = "en"


async def overview(db: AsyncSession, user: User) -> dict:
    logs = (await db.execute(select(ActivityLog).where(ActivityLog.user_id == user.id,
                                                       ActivityLog.activity_type == "core_words"))).scalars().all()
    stats: dict[int, dict] = {}
    for log in logs:
        n = (log.details or {}).get("level")
        if not isinstance(n, int):
            continue
        s = stats.setdefault(n, {"sessions": 0, "best_score": 0.0})
        s["sessions"] += 1
        s["best_score"] = max(s["best_score"], log.score or 0.0)
    items = [{"level": lv["level"], "title_pt": lv["title_pt"], "icon": lv["icon"], "count": len(lv["words"]),
              "preview": [w["en"] for w in lv["words"][:6]],
              "sessions": stats.get(lv["level"], {}).get("sessions", 0),
              "best_score": round(stats.get(lv["level"], {}).get("best_score", 0.0), 3)} for lv in LEVELS]
    fresh = [i for i in items if i["sessions"] == 0]
    nxt = fresh[0] if fresh else min(items, key=lambda i: (i["best_score"], i["level"]))
    practiced = [i for i in items if i["sessions"]]
    return {"levels": items, "next_level": nxt["level"], "practiced": len(practiced), "total": len(items),
            "words_practiced": sum(i["count"] for i in practiced), "words_total": sum(i["count"] for i in items)}


async def complete(db: AsyncSession, user: User, lv: dict, *, results: list[dict], duration_seconds: int,
                   plan_day: int | None, plan_activity_id: str | None) -> dict:
    by_id = {w["id"]: w for w in lv["words"]}
    added = reviewed = good = 0
    for r in results:
        w = by_id.get(r["word_id"])
        if w is None:
            continue
        card, created = await card_for_phrase(db, user, word_as_phrase(w), source="core", domain="general")
        added += int(created)
        await vocab_service.review(db, user, card, r["rating"], None, "core")
        reviewed += 1
        good += int(r["rating"] >= 3)
    score = round(good / reviewed, 3) if reviewed else 0.0
    db.add(ActivityLog(user_id=user.id, language=LANGUAGE, activity_type="core_words", duration_seconds=duration_seconds,
                       score=score, skills=["vocabulary", "speaking"], details={"level": lv["level"]}))
    day = None
    if plan_day and plan_activity_id:
        plan = await plan_service.current_plan(db, user, LANGUAGE)
        if plan:
            d = await plan_service.complete_activity(db, plan, plan_day, plan_activity_id)
            day = plan_service.day_view(d) if d else None
    await db.flush()
    return {"reviewed": reviewed, "added": added, "score": score, "plan_day": day, "overview": await overview(db, user)}

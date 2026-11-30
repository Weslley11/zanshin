"""Núcleo do inglês falado: integridade (200 palavras, frases únicas) e fluxo → FSRS e plano."""

from __future__ import annotations

from datetime import date

from app.content.core_words import EVIDENCE_PT, LEVELS
from app.services import planner
from tests.conftest import auth, register, setup_profile

API = "/api/v1"


def test_core_content():
    words = [w for lv in LEVELS for w in lv["words"]]
    assert len(LEVELS) == 10 and all(len(lv["words"]) == 20 for lv in LEVELS)
    assert len(words) == 200
    assert len({w["id"] for w in words}) == 200
    assert len({w["en"].lower() for w in words}) == 200
    assert len({w["ex_en"].lower() for w in words}) == 200
    for w in words:
        assert w["pt"] and w["ex_pt"] and w["ex_en"][-1] in ".!?"
        # a palavra-chave aparece na frase de exemplo
        assert w["en"].lower() in w["ex_en"].lower().replace("’", "'"), w
    assert len(EVIDENCE_PT) >= 3


def test_plan_includes_core_words_in_order():
    days = planner.generate(start=date(2026, 12, 1), total_days=90, daily_minutes=45)
    core = [a for d in days for a in d.activities if a["type"] == "core_words"]
    assert [a["params"]["level"] for a in core[:10]] == list(range(1, 11))
    assert all(5 <= a["minutes"] <= 8 for a in core)
    first10 = [d.day_index for d in days for a in d.activities if a["type"] == "core_words"][:10]
    assert first10[-1] <= 35  # os 10 níveis cabem no primeiro mês
    es = planner.generate(start=date(2026, 12, 1), total_days=30, daily_minutes=30, language="es")
    assert not any(a["type"] == "core_words" for d in es for a in d.activities)


async def test_core_flow(client):
    h = auth(await register(client))
    await setup_profile(client, h)
    ov = (await client.get(f"{API}/core", headers=h)).json()
    assert ov["next_level"] == 1 and ov["words_total"] == 200 and ov["practiced"] == 0 and ov["evidence_pt"]
    lv = (await client.get(f"{API}/core/levels/3", headers=h)).json()
    assert lv["level"] == 3 and len(lv["words"]) == 20
    assert (await client.get(f"{API}/core/levels/11", headers=h)).status_code == 404
    results = [{"word_id": w["id"], "rating": 3 if k % 4 else 1} for k, w in enumerate(lv["words"])]
    r = await client.post(f"{API}/core/levels/3/complete", headers=h, json={"results": results, "duration_seconds": 400})
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["reviewed"] == 20 and body["score"] == 0.75 and body["added"] >= 15
    assert body["overview"]["practiced"] == 1 and body["overview"]["words_practiced"] == 20 and body["overview"]["next_level"] == 1
    again = (await client.post(f"{API}/core/levels/3/complete", headers=h, json={"results": results[:2], "duration_seconds": 30})).json()
    assert again["added"] == 0

"""Núcleo do inglês falado: 200 palavras muito frequentes, cada uma numa frase pronta para falar."""

from __future__ import annotations

from fastapi import APIRouter, HTTPException, status
from pydantic import BaseModel, Field

from app.content.core_words import EVIDENCE_PT, level_for
from app.deps import DB, CurrentUser
from app.services import core_words as core_service

router = APIRouter(prefix="/core", tags=["core-words"])


@router.get("")
async def get_overview(user: CurrentUser, db: DB) -> dict:
    return await core_service.overview(db, user) | {"evidence_pt": EVIDENCE_PT}


@router.get("/levels/{level}")
async def get_level(level: int, user: CurrentUser) -> dict:
    lv = level_for(level)
    if lv is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Nível não encontrado.")
    return lv


class WordResult(BaseModel):
    word_id: str = Field(max_length=10)
    rating: int = Field(ge=1, le=4)


class CompleteIn(BaseModel):
    results: list[WordResult] = Field(max_length=40)
    duration_seconds: int = Field(ge=0, le=7_200)
    plan_day: int | None = None
    plan_activity_id: str | None = Field(default=None, max_length=40)


@router.post("/levels/{level}/complete")
async def complete_level(level: int, body: CompleteIn, user: CurrentUser, db: DB) -> dict:
    lv = level_for(level)
    if lv is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Nível não encontrado.")
    out = await core_service.complete(db, user, lv, results=[r.model_dump() for r in body.results], duration_seconds=body.duration_seconds,
                                      plan_day=body.plan_day, plan_activity_id=body.plan_activity_id)
    await db.commit()
    return out

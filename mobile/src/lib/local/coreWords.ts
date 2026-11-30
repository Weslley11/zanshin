/** Núcleo do inglês falado no modo local — espelha backend/app/services/core_words.py. */
import { CONTENT } from "./content";
import { newId, nowIso, type DB, type Row } from "./db";
import { completeActivity, currentPlan, dayView } from "./learning";
import { cardForPhrase } from "./missions";
import { reviewCard } from "./vocab";

const CW = CONTENT.core_words;
export const CORE_LEVELS: Row[] = CW.levels;
const LANGUAGE = "en";

export const coreLevel = (n: number): Row | null => CORE_LEVELS.find((lv) => lv.level === n) ?? null;
const asPhrase = (w: Row) => ({ en: w.ex_en, pt: w.ex_pt, note_pt: `Palavra-chave: ${w.en} = ${w.pt}` });

export function coreOverview(db: DB) {
  const stats: Record<number, { sessions: number; best_score: number }> = {};
  for (const log of db.activities) {
    const n = log.details?.level;
    if (log.activity_type !== "core_words" || !Number.isInteger(n)) continue;
    const s = (stats[n] ??= { sessions: 0, best_score: 0 });
    s.sessions += 1;
    s.best_score = Math.max(s.best_score, log.score ?? 0);
  }
  const items = CORE_LEVELS.map((lv) => ({
    level: lv.level, title_pt: lv.title_pt, icon: lv.icon, count: lv.words.length, preview: lv.words.slice(0, 6).map((w: Row) => w.en),
    sessions: stats[lv.level]?.sessions ?? 0, best_score: Math.round((stats[lv.level]?.best_score ?? 0) * 1000) / 1000,
  }));
  const fresh = items.filter((i) => i.sessions === 0);
  const next = fresh[0] ?? [...items].sort((a, b) => a.best_score - b.best_score || a.level - b.level)[0];
  const practiced = items.filter((i) => i.sessions);
  return { levels: items, next_level: next.level, practiced: practiced.length, total: items.length,
           words_practiced: practiced.reduce((s, i) => s + i.count, 0), words_total: items.reduce((s, i) => s + i.count, 0),
           evidence_pt: CW.evidence_pt };
}

export function completeCoreLevel(db: DB, lv: Row, body: Row) {
  const results: Row[] = Array.isArray(body.results) ? body.results.slice(0, 40) : [];
  if (results.some((r) => !(Number.isInteger(r.rating) && r.rating >= 1 && r.rating <= 4))) throw new Error("Nota inválida.");
  const byId = Object.fromEntries((lv.words as Row[]).map((w) => [w.id, w]));
  let added = 0;
  let reviewed = 0;
  let good = 0;
  for (const r of results) {
    const w = byId[r.word_id];
    if (!w) continue;
    const [card, created] = cardForPhrase(db, asPhrase(w), "core", "general");
    added += Number(created);
    reviewCard(db, card, r.rating, null, "core");
    reviewed += 1;
    if (r.rating >= 3) good += 1;
  }
  const score = reviewed ? Math.round((good / reviewed) * 1000) / 1000 : 0;
  db.activities.push({ id: newId(), started_at: nowIso(), language: LANGUAGE, activity_type: "core_words",
                       duration_seconds: Math.max(0, Math.min(Number(body.duration_seconds) || 0, 7200)), score,
                       skills: ["vocabulary", "speaking"], details: { level: lv.level } });
  let day = null;
  if (body.plan_day && body.plan_activity_id) {
    const plan = currentPlan(db, LANGUAGE);
    const d = plan ? completeActivity(plan, body.plan_day, body.plan_activity_id) : null;
    day = d ? dayView(d) : null;
  }
  return { reviewed, added, score, plan_day: day, overview: coreOverview(db) };
}

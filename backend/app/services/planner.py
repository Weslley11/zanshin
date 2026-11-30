"""Gerador do Programa Intensivo (padrão: 90 dias) com fases, metas mensuráveis e prática intercalada.

Algoritmo de alocação: 'créditos ponderados'. A cada dia, cada tipo de atividade acumula
crédito proporcional ao seu peso (fase × ajustes adaptativos); o dia é preenchido pelos
tipos com mais crédito. Assim, no longo prazo a proporção respeita os pesos, mas os dias
variam (interleaving) mesmo com pouco tempo disponível.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, timedelta

from app.content.core_words import LEVELS as CORE_LEVELS
from app.content.en_listening import LISTENING_EN
from app.content.india_missions import MISSIONS
from app.content.languages import CEFR_LEVELS
from app.content.mind_maps import MAPS
from app.content.scenarios import SCENARIOS
from app.content.us_missions import MISSIONS_US

ACTIVITY_INFO: dict[str, dict] = {
    "vocab_review": {"title_pt": "Revisão espaçada de vocabulário", "min": 5, "max": 12, "skills": ["vocabulary"], "mode": "input"},
    "listening": {"title_pt": "Listening com sotaques", "min": 6, "max": 15, "skills": ["listening"], "mode": "input"},
    "shadowing": {"title_pt": "Shadowing (imitação da fala)", "min": 5, "max": 10, "skills": ["pronunciation", "fluency"], "mode": "input"},
    "quick_response": {"title_pt": "Quick Response — responder rápido", "min": 5, "max": 8, "skills": ["fluency", "speaking"], "mode": "output"},
    "sentence_building": {"title_pt": "Construção de frases", "min": 5, "max": 8, "skills": ["grammar", "speaking"], "mode": "output"},
    "think_in_english": {"title_pt": "Think in English", "min": 5, "max": 6, "skills": ["fluency", "speaking"], "mode": "output"},
    "conversation": {"title_pt": "Conversation Challenge com o tutor", "min": 3, "max": 30, "skills": ["speaking", "interaction"], "mode": "output"},
    "scenario": {"title_pt": "Simulação (viagem/trabalho)", "min": 8, "max": 15, "skills": ["interaction", "speaking", "listening"], "mode": "output"},
    "error_review": {"title_pt": "Revisão dos seus erros", "min": 5, "max": 6, "skills": ["grammar"], "mode": "output"},
    "assessment": {"title_pt": "Avaliação de progresso", "min": 20, "max": 25, "skills": ["listening", "speaking", "vocabulary", "grammar"], "mode": "eval"},
    "turbo": {"title_pt": "Turbo: lembrar e falar sem medo", "min": 12, "max": 15, "skills": ["vocabulary", "fluency", "speaking"], "mode": "output"},
    "mind_map": {"title_pt": "Mapa mental", "min": 6, "max": 10, "skills": ["vocabulary", "speaking"], "mode": "output"},
    "core_words": {"title_pt": "Núcleo do inglês falado", "min": 5, "max": 8, "skills": ["vocabulary", "speaking"], "mode": "output"},
    # Só entram no plano via DESTINATIONS[...]["extra_weights"] (destino Índia / EUA).
    "india_mission": {"title_pt": "Missão Índia", "min": 10, "max": 15, "skills": ["vocabulary", "speaking", "listening"], "mode": "output"},
    "us_mission": {"title_pt": "Missão Wisconsin (EUA)", "min": 10, "max": 15, "skills": ["vocabulary", "speaking", "listening"], "mode": "output"},
    # Medidor de fala: 1 vez por semana, tamanho fixo (mesma tarefa → comparável ao longo do tempo).
    "speaking_check": {"title_pt": "Medidor de fala (1 min)", "min": 5, "max": 5, "skills": ["speaking", "fluency"], "mode": "eval"},
}

# Tipos que só existem em inglês (conteúdo escrito para o inglês).
EN_ONLY = {"mind_map", "india_mission", "us_mission", "core_words"}
# Peso dos destinos extras (ex.: Índia + EUA) em relação ao destino principal.
EXTRA_DEST_FACTOR = 0.6

PHASE_WEIGHTS: dict[int, dict[str, float]] = {
    1: {"vocab_review": 0.15, "listening": 0.24, "shadowing": 0.10, "quick_response": 0.12, "sentence_building": 0.12,
        "think_in_english": 0.06, "conversation": 0.11, "scenario": 0.07, "error_review": 0.03, "turbo": 0.10, "mind_map": 0.07,
        "core_words": 0.08},
    2: {"vocab_review": 0.11, "listening": 0.19, "shadowing": 0.07, "quick_response": 0.08, "sentence_building": 0.05,
        "think_in_english": 0.05, "conversation": 0.17, "scenario": 0.22, "error_review": 0.06, "turbo": 0.08, "mind_map": 0.05,
        "core_words": 0.03},
    3: {"vocab_review": 0.08, "listening": 0.14, "shadowing": 0.05, "quick_response": 0.06, "sentence_building": 0.02,
        "think_in_english": 0.05, "conversation": 0.26, "scenario": 0.29, "error_review": 0.05, "turbo": 0.06, "mind_map": 0.04},
}

PHASES: dict[int, dict] = {
    1: {"title_pt": "Construção de Base Comunicativa",
        "objectives_pt": ["Consolidar estruturas essenciais", "Ampliar vocabulário funcional", "Melhorar a compreensão auditiva",
                          "Desenvolver respostas espontâneas", "Praticar conversas curtas diariamente"],
        "measurable_goals_pt": ["Responder perguntas simples em até 4 s em 80% das tentativas (Quick Response)",
                                "Manter 5 minutos de conversa sem recorrer ao português",
                                "≥ 70% de acerto em listening B1 em velocidade normal",
                                "≥ 120 expressões em revisão com retenção ≥ 85%"]},
    2: {"title_pt": "Comunicação Profissional",
        "objectives_pt": ["Participar de reuniões simuladas", "Explicar processos e atividades", "Descrever problemas técnicos",
                          "Fazer perguntas e esclarecer dúvidas", "Desenvolver conversas mais longas", "Trabalhar diferentes sotaques"],
        "measurable_goals_pt": ["Explicar um problema técnico em 2 min com a estrutura sintoma → hipótese → impacto → próximo passo",
                                "Concluir uma reunião simulada de 15 min atingindo os objetivos do cenário",
                                "≥ 65% de acerto em listening com 3 sotaques (EUA, Reino Unido, Índia/Austrália)",
                                "Reduzir em 30% a recorrência dos 3 erros mais frequentes"]},
    3: {"title_pt": "Imersão e Simulações Reais",
        "objectives_pt": ["Realizar reuniões completas em inglês", "Apresentar projetos", "Participar de discussões técnicas",
                          "Resolver situações inesperadas", "Conversar sem roteiros", "Desenvolver autonomia comunicativa"],
        "measurable_goals_pt": ["Apresentar um projeto em 5 min e responder a perguntas por mais 5",
                                "Sustentar 30 minutos de conversa sem roteiro",
                                "Resolver 5 situações inesperadas de viagem/trabalho nas simulações",
                                "Tempo médio de resposta em conversa abaixo de 3 s"]},
}

WEEK_THEMES_PT = [
    "Apresentações pessoais e rotina de trabalho",
    "Viagem: aeroporto, imigração e hotel",
    "Restaurante, transporte e small talk",
    "Descrever seu trabalho, equipe e projetos",
    "Reuniões e status updates",
    "Explicar problemas técnicos",
    "Negociar prazos e falar com fornecedores",
    "Networking e sotaques variados",
    "Apresentações de projetos",
    "Treinamentos e discussões técnicas",
    "Situações inesperadas",
    "Conversas sem roteiro",
    "Ensaio geral da viagem",
]


# Preparação por destino: sotaque priorizado e metas adicionais mensuráveis
DESTINATIONS: dict[str, dict] = {
    "IN": {
        "name_pt": "Índia",
        "accent": "IN",
        "multipliers": {"listening": 1.2, "shadowing": 1.1},
        # Missões curtas de frases para falar com indianos: concentradas no início (fase 1) e revisadas depois.
        "extra_weights": {1: {"india_mission": 0.25}, 2: {"india_mission": 0.08}, 3: {"india_mission": 0.04}},
        "insight": {"signal": "destination_india",
                    "finding_pt": "Destino: Índia. Entender o inglês indiano (ritmo, sotaque, expressões e números em lakh/crore) é prioridade.",
                    "action_pt": "2 de cada 3 listenings usam falantes indianos; as simulações passam a se passar na Índia "
                                 "progressivamente; o tutor usa sotaque e expressões do inglês indiano."},
        "goals_pt": {
            1: ["Entender números em lakh/crore e 15 expressões do inglês indiano (do the needful, revert, prepone…)",
                f"Concluir as {len(MISSIONS)} missões da Missão Índia (≈130 frases para falar e entender)"],
            2: ["≥ 65% de acerto em listening com falantes indianos em velocidade normal"],
            3: ["Concluir a visita técnica simulada à planta na Índia obtendo um 'sim/não' claro sobre prazos"],
        },
    },
    "US": {
        "name_pt": "EUA (Wisconsin)",
        "accent": "US",
        "multipliers": {"listening": 1.1},
        # Missões de viagem e trabalho no Meio-Oeste americano: imigração, inverno, unidades, reuniões, small talk.
        "extra_weights": {1: {"us_mission": 0.22}, 2: {"us_mission": 0.07}, 3: {"us_mission": 0.03}},
        "insight": {"signal": "destination_us",
                    "finding_pt": "Destino: EUA (Wisconsin). Imigração, inverno, unidades americanas (polegadas, °F, psi) "
                                  "e o jeito indireto do Meio-Oeste nas reuniões são prioridade.",
                    "action_pt": "O plano inclui as missões de Wisconsin, mapas de unidades americanas e listenings com sotaque americano."},
        "goals_pt": {
            1: [f"Concluir as {len(MISSIONS_US)} missões da Missão Wisconsin (≈60 frases para a viagem e o trabalho)"],
            2: ["Converter na hora polegadas, °F, psi e datas mês/dia ditas em voz alta"],
            3: ["Conduzir uma reunião simulada com americanos e confirmar um 'sim/não' claro"],
        },
    },
}


@dataclass
class DayPlan:
    day_index: int
    date: date
    phase: int
    focus: str
    activities: list[dict] = field(default_factory=list)
    is_assessment_day: bool = False


def phase_for(day: int, total: int) -> int:
    if day <= round(total / 3):
        return 1
    if day <= round(2 * total / 3):
        return 2
    return 3


def assessment_days(total: int) -> set[int]:
    days = {1} | set(range(15, total + 1, 15))
    days.add(total)
    return days


def _conversation_target(day: int, total: int) -> int:
    """Conversation Challenge progressivo: 3 → 5 → 10 → 15 → 30 minutos."""
    frac = day / total
    if frac <= 0.11:
        return 3
    if frac <= 0.33:
        return 5
    if frac <= 0.5:
        return 10
    if frac <= 0.8:
        return 15
    return 30


def _round5(x: float) -> int:
    return max(0, int(5 * round(x / 5)))


def _level_ok(level: str, learner: str) -> bool:
    return CEFR_LEVELS.index(level) <= min(CEFR_LEVELS.index(learner) + 1, len(CEFR_LEVELS) - 1)


def _pick_rotating(pool: list[dict], counter: dict, key: str) -> dict | None:
    if not pool:
        return None
    i = counter.get(key, 0)
    counter[key] = i + 1
    return pool[i % len(pool)]


def generate(
    *,
    start: date,
    total_days: int,
    daily_minutes: int,
    learner_level: str = "B1",
    multipliers: dict[str, float] | None = None,
    focus_domains: list[str] | None = None,
    placement_done: bool = False,
    destination: str | None = None,
    extra_destinations: list[str] | None = None,
    language: str = "en",
) -> list[DayPlan]:
    multipliers = multipliers or {}
    dest = DESTINATIONS.get(destination or "")
    extras = [DESTINATIONS[x] for x in (extra_destinations or []) if x in DESTINATIONS and x != destination]
    dest_codes = {c for c in [destination, *(extra_destinations or [])] if c in DESTINATIONS}
    dest_accent = dest["accent"] if dest else None
    focus_domains = focus_domains or []
    learner_level = learner_level if learner_level in CEFR_LEVELS else "B1"
    credits = dict.fromkeys(ACTIVITY_INFO, 0.0)
    rotation: dict[str, int] = {}
    a_days = assessment_days(total_days)
    out: list[DayPlan] = []

    for day in range(1, total_days + 1):
        phase = phase_for(day, total_days)
        raw = {t: w * multipliers.get(t, 1.0) for t, w in PHASE_WEIGHTS[phase].items()}
        if dest:
            for t, w in dest.get("extra_weights", {}).get(phase, {}).items():
                raw[t] = w * multipliers.get(t, 1.0)
        for x in extras:
            for t, w in x.get("extra_weights", {}).get(phase, {}).items():
                raw[t] = raw.get(t, 0.0) + w * EXTRA_DEST_FACTOR * multipliers.get(t, 1.0)
        if language != "en":
            raw = {t: w for t, w in raw.items() if t not in EN_ONLY}
        tot = 0.0
        for w in raw.values():  # soma simples (o sum() do Python 3.12 compensa arredondamento; o app em TS não)
            tot += w
        weights = {t: w / tot for t, w in raw.items()}

        week = min((day - 1) * 13 // total_days, 12)
        is_weekly_review = day % 7 == 0
        dp = DayPlan(day_index=day, date=start + timedelta(days=day - 1), phase=phase,
                     focus=WEEK_THEMES_PT[week] + (" · revisão semanal" if is_weekly_review else ""))
        minutes_left = daily_minutes
        chosen: list[tuple[str, int]] = []

        if day in a_days and not (day == 1 and placement_done):
            block = min(ACTIVITY_INFO["assessment"]["min"], minutes_left)
            chosen.append(("assessment", block))
            minutes_left -= block
            dp.is_assessment_day = True

        # Medidor de fala semanal (mesma tarefa de 1 min) para ver a evolução da fala com números.
        if is_weekly_review and minutes_left >= 15:
            chosen.append(("speaking_check", 5))
            minutes_left -= 5

        for t, w in weights.items():
            credits[t] += w * minutes_left
        if is_weekly_review:
            credits["error_review"] += 5
            credits["conversation"] += 5

        # Revisão espaçada diária (5 min): o FSRS depende de revisões no dia em que vencem.
        if minutes_left >= 15:
            chosen.append(("vocab_review", 5))
            credits["vocab_review"] -= 5
            minutes_left -= 5

        used: set[str] = {t for t, _ in chosen}
        while minutes_left >= 3:
            candidates = [t for t in weights if t not in used and credits[t] > 0]
            if not candidates:
                break
            t = max(candidates, key=lambda k: credits[k])
            info = ACTIVITY_INFO[t]
            if t == "conversation":
                block = min(_conversation_target(day, total_days), info["max"], minutes_left)
            else:
                block = min(max(info["min"], _round5(credits[t])), info["max"], minutes_left)
            if block < info["min"] and t != "conversation":
                used.add(t)
                continue
            credits[t] -= block
            chosen.append((t, block))
            used.add(t)
            minutes_left -= block
        if minutes_left > 0 and chosen:  # sobra vai para atividades de produção oral, respeitando o máximo
            for i in sorted(range(len(chosen)), key=lambda i: ACTIVITY_INFO[chosen[i][0]]["mode"] != "output"):
                t, mins = chosen[i]
                # o Conversation Challenge mantém a duração da escada (3→5→10→15→30 min)
                room = 0 if t in ("conversation", "assessment") else ACTIVITY_INFO[t]["max"] - mins
                if room > 0 and minutes_left > 0:
                    add = min(room, minutes_left)
                    chosen[i] = (t, mins + add)
                    minutes_left -= add
            if minutes_left > 0:  # tudo no máximo: estende o maior bloco
                idx = max(range(len(chosen)), key=lambda i: chosen[i][1])
                chosen[idx] = (chosen[idx][0], chosen[idx][1] + minutes_left)

        # Ordem intercalada: aquecimento (revisão) → alterna input/output → fecha com produção ou erros
        order = {"assessment": 0, "speaking_check": 1, "vocab_review": 2}
        inputs = [c for c in chosen if ACTIVITY_INFO[c[0]]["mode"] == "input" and c[0] not in order]
        outputs = [c for c in chosen if ACTIVITY_INFO[c[0]]["mode"] == "output" and c[0] != "error_review"]
        head = sorted([c for c in chosen if c[0] in order], key=lambda c: order[c[0]])
        tail = [c for c in chosen if c[0] == "error_review"]
        mixed: list[tuple[str, int]] = []
        while inputs or outputs:
            if inputs:
                mixed.append(inputs.pop(0))
            if outputs:
                mixed.append(outputs.pop(0))
        sequence = head + mixed + tail

        for i, (t, minutes) in enumerate(sequence):
            info = ACTIVITY_INFO[t]
            params: dict = {}
            title = info["title_pt"]
            if t == "conversation":
                params["challenge_minutes"] = minutes
                if dest_accent:
                    params["accent"] = dest_accent
                params["mode"] = "no_native" if phase >= 2 and day % 2 == 0 else "natural"
                title = f"Conversation Challenge — {minutes} min" + (" (No Portuguese)" if params["mode"] == "no_native" else "")
            elif t == "scenario":
                pool = [s for s in SCENARIOS if s["phase"] <= phase and _level_ok(s["level"], learner_level)]
                pool.sort(key=lambda s: (s["phase"] != phase, s["domain"] not in focus_domains and s["category"] != "work", s["id"]))
                dest_pool = [s for s in pool if destination and s.get("country") == destination]
                general = [s for s in pool if not s.get("country")]
                k = rotation.get("scenario_count", 0)
                rotation["scenario_count"] = k + 1
                # proporção crescente de cenários no país de destino: 1/2 → 2/3 → 3/4 (fases 1 → 3)
                use_dest = bool(dest_pool) and k % (phase + 1) != phase
                sc = _pick_rotating(dest_pool if use_dest else (general or pool), rotation,
                                    f"scenario{phase}{'d' if use_dest else ''}")
                if sc:
                    params["scenario_id"] = sc["id"]
                    title = f"Simulação: {sc['title_pt']}"
            elif t == "listening":
                pool = [x for x in LISTENING_EN if x["phase"] <= phase and _level_ok(x["level"], learner_level)]
                pool.sort(key=lambda x: (x["phase"] != phase, x["id"]))
                dest_pool = [x for x in pool if dest_accent and dest_accent in x["accents"]]
                k = rotation.get("listening_count", 0)
                rotation["listening_count"] = k + 1
                use_dest = bool(dest_pool) and k % 3 != 2  # 2 de cada 3 com o sotaque do destino
                ls = _pick_rotating(dest_pool if use_dest else pool, rotation, f"listening{phase}{'d' if use_dest else ''}")
                if ls:
                    params["listening_id"] = ls["id"]
                    title = f"Listening: {ls['title']}"
            elif t in ("shadowing", "quick_response") and dest_accent:
                params["accent"] = dest_accent
                params["destination"] = destination
            elif t == "india_mission":
                k = rotation.get("mission_count", 0)
                rotation["mission_count"] = k + 1
                m = MISSIONS[k % len(MISSIONS)]
                params["mission_id"] = m["id"]
                title = (f"Missão Índia {m['order']}: {m['title_pt']}" if k < len(MISSIONS)
                         else f"Revisar missão {m['order']}: {m['title_pt']}")
            elif t == "us_mission":
                k = rotation.get("us_mission_count", 0)
                rotation["us_mission_count"] = k + 1
                m = MISSIONS_US[k % len(MISSIONS_US)]
                params["mission_id"] = m["id"]
                title = (f"Missão Wisconsin {m['order']}: {m['title_pt']}" if k < len(MISSIONS_US)
                         else f"Revisar missão Wisconsin {m['order']}: {m['title_pt']}")
            elif t == "mind_map":
                # Alterna mapa novo e reconstrução (de memória) do mapa anterior: espaçamento + recuperação.
                pool = [m for m in MAPS if m["track"] in ("work", "travel") or (m["track"] == "india" and "IN" in dest_codes)
                        or (m["track"] == "us" and "US" in dest_codes)]
                pool.sort(key=lambda m: (m["track"] in ("work", "travel"), m["order"]))
                k = rotation.get("map_count", 0)
                rotation["map_count"] = k + 1
                rebuild = k % 2 == 1
                m = pool[(k // 2) % len(pool)]
                params["map_id"] = m["id"]
                params["mode"] = "rebuild" if rebuild else "learn"
                title = f"Reconstruir de memória: {m['title_pt']}" if rebuild else f"Mapa mental: {m['title_pt']}"
            elif t == "core_words":
                k = rotation.get("core_count", 0)
                rotation["core_count"] = k + 1
                lv = CORE_LEVELS[k % len(CORE_LEVELS)]
                params["level"] = lv["level"]
                title = (f"Núcleo do inglês falado {lv['level']}: {lv['title_pt']}" if k < len(CORE_LEVELS)
                         else f"Revisar núcleo {lv['level']}: {lv['title_pt']}")
            elif t == "assessment":
                params["kind"] = "placement" if (day == 1 and not placement_done) else "checkpoint"
                title = "Avaliação inicial" if params["kind"] == "placement" else f"Avaliação de progresso (dia {day})"
            dp.activities.append({"id": f"d{day}-a{i}", "type": t, "title_pt": title, "minutes": minutes,
                                  "skills": info["skills"], "params": params, "done": False})
        out.append(dp)
    return out


def expected_outcomes(total_days: int, daily_minutes: int, level: str | None) -> dict:
    hours = total_days * daily_minutes / 60
    fraction = hours / 200
    if fraction < 0.25:
        progress = "um avanço perceptível dentro do nível atual"
    elif fraction < 0.6:
        progress = "cerca de um terço a metade de um nível CEFR"
    else:
        progress = "algo próximo de meio a um nível CEFR"
    return {
        "total_hours": round(hours, 1),
        "general_progress_pt": f"Com ~{hours:.0f} h de prática, a expectativa realista é {progress} em proficiência geral.",
        "task_readiness_pt": "Nas tarefas treinadas (reuniões, explicações técnicas, situações de viagem) o ganho tende a ser "
                             "maior, porque a prática é específica e repetida.",
        "basis_pt": "Referência: ~180–200 horas de aprendizagem guiada por nível CEFR (estimativa da Cambridge English); "
                    "a variação individual é grande.",
        "no_guarantee_pt": "Não há garantia de fluência. O progresso é medido a cada 15 dias e o plano se ajusta.",
        "current_level": level,
    }


def plan_length(start: date, trip_date: date | None, default: int = 90) -> int:
    if trip_date is None:
        return default
    return max(14, min(120, (trip_date - start).days))

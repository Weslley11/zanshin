import { router, useLocalSearchParams, useNavigation } from "expo-router";
import { useEffect, useRef, useState } from "react";
import { View } from "react-native";
import Animated, { FadeInRight } from "react-native-reanimated";
import { AnswerBox } from "../../components/AnswerBox";
import { Celebration, Enter, PressableScale, ProgressRing } from "../../components/motion";
import { Banner, Button, Card, ErrorText, Icon, Loading, Pill, ProgressBar, Row, Screen, Stack, Text } from "../../components/ui";
import { api } from "../../lib/api";
import { tap } from "../../lib/haptics";
import { answerMatches } from "../../lib/local/text";
import { speak, stopSpeaking } from "../../lib/speech";
import { radius, useTheme } from "../../lib/theme";
import { answerRecall, recallDone, recallRating, startRecall, type Recall, type RecallState } from "../../lib/turbo";
import { prefetchRecorded } from "../../lib/webAudio";

type Word = { id: string; en: string; pt: string; ex_en: string; ex_pt: string };
type Level = { level: number; title_pt: string; icon: string; words: Word[] };
type Step = "listen" | "speak" | "done";

/** Um nível do núcleo: 1) ouvir e repetir as 20 frases; 2) do português, falar a frase em inglês (recuperação); 3) FSRS. */
export default function CoreLevel() {
  const { level, planDay, planActivity } = useLocalSearchParams<{ level: string; planDay?: string; planActivity?: string }>();
  const navigation = useNavigation();
  const { c } = useTheme();
  const [lv, setLv] = useState<Level | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [step, setStep] = useState<Step>("listen");
  const [rec, setRec] = useState<RecallState | null>(null);
  const [revealed, setRevealed] = useState(false);
  const [typed, setTyped] = useState<string | null>(null);
  const [result, setResult] = useState<any>(null);
  const [saving, setSaving] = useState(false);
  const startedAt = useRef(Date.now());

  useEffect(() => {
    api<Level>(`/core/levels/${level}`).then((l) => {
      setLv(l);
      navigation.setOptions({ title: `Núcleo ${l.level}` });
      prefetchRecorded(l.words.map((w) => w.ex_en));
    }).catch((e) => setError(e.message));
    return () => { stopSpeaking(); };
  }, [level]);

  if (!lv) return <Screen><ErrorText error={error} />{!error ? <Loading /> : null}</Screen>;
  const byId = Object.fromEntries(lv.words.map((w) => [w.id, w]));
  const say = (t: string, rate = 0.95) => speak(t, { language: "en", accent: "US", rate });

  const save = async (st: RecallState) => {
    setStep("done");
    setSaving(true);
    try {
      setResult(await api(`/core/levels/${lv.level}/complete`, { body: {
        results: lv.words.map((w) => ({ word_id: w.id, rating: recallRating(st.attempts[w.id]) })),
        duration_seconds: Math.round((Date.now() - startedAt.current) / 1000),
        ...(planDay && planActivity ? { plan_day: Number(planDay), plan_activity_id: planActivity } : {}) } }));
    } catch (e: any) {
      setError(e.message);
    } finally {
      setSaving(false);
    }
  };

  // ------------------------------- 1. ouvir e repetir -------------------------------
  if (step === "listen") {
    return (
      <Screen>
        <Card style={{ gap: 4 }}>
          <Text variant="label" muted>Nível {lv.level} · {lv.title_pt}</Text>
          <Text weight="800">1. Ouça cada frase e repita em voz alta.</Text>
          <Text variant="small" muted>Depois você vai dizer as 20 frases a partir do português. Toque numa frase para ouvir.</Text>
        </Card>
        {lv.words.map((w, k) => (
          <Enter key={w.id} index={Math.min(k, 6)}>
            <PressableScale onPress={() => say(w.ex_en, 0.9)} accessibilityLabel={`Ouvir: ${w.ex_en}`}>
              <Card style={{ gap: 4, paddingVertical: 12 }}>
                <Row gap={8}>
                  <Pill label={w.en} />
                  <Text variant="small" muted style={{ flex: 1 }}>{w.pt}</Text>
                  <Icon name="volume-high" size={20} color={c.primary} />
                </Row>
                <Text weight="700">{w.ex_en}</Text>
                <Text variant="small" muted>{w.ex_pt}</Text>
              </Card>
            </PressableScale>
          </Enter>
        ))}
        <Button title="Ouvi e repeti — agora falar" size="lg" icon="mic" onPress={() => {
          tap();
          startedAt.current = Date.now();
          setRec(startRecall(lv.words.map((w) => w.id)));
          setRevealed(false);
          setTyped(null);
          setStep("speak");
        }} />
      </Screen>
    );
  }

  // ------------------------------- 2. falar (recuperação) -------------------------------
  if (step === "speak" && rec && !recallDone(rec)) {
    const w = byId[rec.queue[rec.pos]];
    const seen = Object.keys(rec.attempts).length;
    const reveal = () => { setRevealed(true); say(w.ex_en); };
    const suggested: Recall | null = typed == null ? null : answerMatches(typed, [w.ex_en])[0] ? "ok" : answerMatches(typed, [w.ex_en], 0.6)[0] ? "almost" : "miss";
    const answer = (r: Recall) => {
      tap(r === "ok" ? "success" : "warning");
      const st = answerRecall(rec, r);
      setRec(st);
      setRevealed(false);
      setTyped(null);
      if (recallDone(st)) save(st);
    };
    return (
      <Screen scrollKey={`s-${rec.pos}`}>
        <ProgressBar value={rec.pos / rec.queue.length} gradient="vocab" />
        <Text variant="label" muted>2. Falar · {seen}/{lv.words.length} frases · o que não sair volta daqui a pouco</Text>
        <Animated.View key={`${w.id}-${rec.pos}`} entering={FadeInRight.springify().damping(18)}>
          <Card style={{ gap: 10, alignItems: "center", paddingVertical: 20 }}>
            <Text variant="small" muted>Diga em inglês:</Text>
            <Text variant="h2" center>{w.ex_pt}</Text>
            <Pill label={`use: ${w.en}`} icon="key" />
            {revealed ? (
              <Stack gap={6} style={{ alignItems: "center" }}>
                <Text variant="h2" center color={c.primary}>{w.ex_en}</Text>
                {typed ? <Text variant="small" muted center>Você: “{typed}”</Text> : null}
                <Button title="Ouvir de novo" icon="volume-high" size="sm" variant="secondary" onPress={() => say(w.ex_en, 0.85)} />
              </Stack>
            ) : null}
          </Card>
        </Animated.View>
        {!revealed ? (
          <>
            <AnswerBox placeholder="Fale ou digite a frase em inglês" onSubmit={(t) => { setTyped(t); reveal(); }} />
            <Button title="Já falei — mostrar" variant="secondary" icon="eye" onPress={reveal} />
          </>
        ) : (
          <Row gap={8}>
            {([["miss", "Não saiu", "close-circle", c.danger], ["almost", "Quase", "remove-circle", "#D99A00"], ["ok", "Saiu!", "checkmark-circle", c.success]] as const).map(([r, label, icon, col]) => (
              <PressableScale key={r} onPress={() => answer(r)} accessibilityLabel={label} style={{ flex: 1 }}>
                <View style={{ alignItems: "center", gap: 4, paddingVertical: 12, borderRadius: radius.md, borderWidth: 2, borderBottomWidth: 4,
                               borderColor: suggested === r ? col : c.border, backgroundColor: c.card }}>
                  <Icon name={icon} size={26} color={col} />
                  <Text variant="small" weight="800">{label}</Text>
                </View>
              </PressableScale>
            ))}
          </Row>
        )}
      </Screen>
    );
  }

  // ------------------------------- 3. resultado -------------------------------
  const score = result?.score ?? 0;
  const nextLevel = lv.level < 10 ? lv.level + 1 : null;
  const hardest = rec ? lv.words.filter((w) => recallRating(rec.attempts[w.id]) < 3) : [];
  return (
    <Screen scrollKey="done" overlay={<Celebration show={!saving && !!result && score >= 0.7} />}>
      {saving ? <Loading /> : null}
      <ErrorText error={error} />
      {result ? (
        <>
          <Card style={{ alignItems: "center", gap: 8 }}>
            <Text variant="label" muted>Nível {lv.level} concluído</Text>
            <ProgressRing value={score} size={116}><Text variant="h1">{Math.round(score * 100)}%</Text></ProgressRing>
            <Text variant="small" muted center>frases que saíram de primeira</Text>
          </Card>
          <Banner tone="success" icon="albums" title="Na sua revisão espaçada">
            {`${result.reviewed} frases agendadas (${result.added} novas). As que não saíram voltam antes.`}
          </Banner>
          {hardest.length ? (
            <Card style={{ gap: 6 }}>
              <Text variant="label" muted>Para treinar mais</Text>
              {hardest.map((w) => (
                <PressableScale key={w.id} onPress={() => say(w.ex_en, 0.9)} accessibilityLabel={`Ouvir: ${w.ex_en}`}>
                  <Row gap={8}><Icon name="volume-high" size={18} color={c.primary} /><Text variant="small" style={{ flex: 1 }}>{w.ex_en} — {w.ex_pt}</Text></Row>
                </PressableScale>
              ))}
            </Card>
          ) : null}
          <Banner icon="chatbubbles" title="Use hoje">Escolha 3 dessas frases e diga numa conversa real, numa call ou em voz alta para você mesmo. Usar é o que fixa.</Banner>
          <Stack gap={10}>
            {nextLevel ? <Button title={`Nível ${nextLevel}`} size="lg" icon="arrow-forward" onPress={() => router.replace({ pathname: "/nucleo/[level]", params: { level: String(nextLevel) } })} /> : null}
            <Button title="Todos os níveis" variant="secondary" icon="list" onPress={() => router.replace("/nucleo")} />
          </Stack>
        </>
      ) : null}
    </Screen>
  );
}

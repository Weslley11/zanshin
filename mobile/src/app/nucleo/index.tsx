import { router, useFocusEffect } from "expo-router";
import { useCallback, useState } from "react";
import { View } from "react-native";
import { Enter, ProgressRing } from "../../components/motion";
import { Card, Collapsible, ErrorText, Gradient, Icon, Loading, ModuleHero, Pill, Row, Screen, SectionHeader, Stack, Text } from "../../components/ui";
import type { IconName } from "../../components/ui";
import { api } from "../../lib/api";
import { useTheme } from "../../lib/theme";

/** Núcleo do inglês falado: 10 níveis de 20 palavras muito frequentes, cada uma numa frase pronta. */
export default function CoreWords() {
  const { c } = useTheme();
  const [ov, setOv] = useState<any>(null);
  const [error, setError] = useState<string | null>(null);

  useFocusEffect(useCallback(() => {
    api("/core").then(setOv).catch((e) => setError(e.message));
  }, []));

  if (!ov) return <Screen><ErrorText error={error} />{!error ? <Loading /> : null}</Screen>;
  const next = ov.levels.find((l: any) => l.level === ov.next_level);
  const open = (n: number) => router.push({ pathname: "/nucleo/[level]", params: { level: String(n) } });

  return (
    <Screen>
      <ModuleHero title="Núcleo do inglês falado" icon="text" gradient="vocab"
        subtitle="As 200 palavras que mais aparecem na conversa, cada uma dentro de uma frase que você já pode usar hoje."
        right={(
          <ProgressRing value={ov.words_practiced / ov.words_total} size={84} stroke={9} colors={["#FFFFFF", "#C9F7DF"]} track="rgba(255,255,255,0.25)">
            <Text weight="800" color="#fff">{ov.words_practiced}</Text>
            <Text variant="tiny" color="#fff">/ {ov.words_total}</Text>
          </ProgressRing>
        )}>
        <Row gap={6} wrap>
          <Pill label={`${ov.practiced}/${ov.total} níveis treinados`} icon="layers" color="#fff" bg="rgba(255,255,255,0.22)" />
        </Row>
      </ModuleHero>

      {next ? (
        <Enter index={1}>
          <Card onPress={() => open(next.level)} accessibilityLabel={`Treinar nível ${next.level}`} style={{ gap: 6, borderColor: c.primary, borderWidth: 1.5 }}>
            <Text variant="label" color={c.primary}>{next.sessions ? "Revisar o nível mais difícil" : "Próximo nível"}</Text>
            <Row gap={12}>
              <Gradient name="vocab" style={{ width: 52, height: 52, borderRadius: 16, alignItems: "center", justifyContent: "center" }}>
                <Text variant="h3" color="#fff">{next.level}</Text>
              </Gradient>
              <View style={{ flex: 1 }}>
                <Text weight="800">{next.title_pt}</Text>
                <Text variant="small" muted numberOfLines={1}>{next.preview.join(" · ")}…</Text>
              </View>
              <Icon name="play-circle" size={36} color={c.primary} />
            </Row>
          </Card>
        </Enter>
      ) : null}

      <Collapsible title="187 palavras = 80% do inglês? O que a pesquisa diz">
        <Stack gap={6}>
          {ov.evidence_pt.map((t: string) => <Text key={t} variant="small">• {t}</Text>)}
        </Stack>
      </Collapsible>

      <SectionHeader title="Níveis" />
      {ov.levels.map((l: any, k: number) => (
        <Enter key={l.level} index={k + 2}>
          <Card onPress={() => open(l.level)} accessibilityLabel={`Nível ${l.level}: ${l.title_pt}`} style={{ gap: 6 }}>
            <Row gap={12}>
              <View style={{ width: 40, height: 40, borderRadius: 20, alignItems: "center", justifyContent: "center",
                             backgroundColor: l.sessions ? c.success : c.surfaceAlt }}>
                {l.sessions ? <Icon name="checkmark" size={22} color="#fff" /> : <Text weight="800" color={c.textMuted}>{l.level}</Text>}
              </View>
              <View style={{ flex: 1 }}>
                <Row gap={6}><Icon name={l.icon as IconName} size={16} color={c.textMuted} /><Text weight="800">{l.title_pt}</Text></Row>
                <Text variant="small" muted numberOfLines={1}>{l.preview.join(" · ")}…</Text>
              </View>
              <Icon name="chevron-forward" size={20} color={c.textMuted} />
            </Row>
            {l.sessions ? <Pill label={`melhor: ${Math.round(l.best_score * 100)}% de primeira`} icon="trophy" color={c.success} /> : null}
          </Card>
        </Enter>
      ))}
    </Screen>
  );
}

# 16. Núcleo do inglês falado: 200 palavras em frases prontas

<p>
  <img src="screenshots/39-nucleo-lista.jpg" width="190" alt="Níveis do núcleo">
  <img src="screenshots/40-nucleo-ouvir.jpg" width="190" alt="Ouvir e repetir">
  <img src="screenshots/41-nucleo-falar.jpg" width="190" alt="Falar a partir do português">
</p>

Módulos → **Núcleo: 200 palavras** (também entra no plano diário, um nível por vez, no primeiro mês).

## A ideia (e o que é exagero)

Anúncios como "187 palavras formam 80% do inglês falado" partem de um fato real e exageram a conclusão:

- **Fato:** poucas palavras aparecem o tempo todo. No Oxford English Corpus, os 100 lemas mais frequentes somam cerca de
  metade de todas as palavras dos textos; na conversa, pronomes, verbos básicos e palavras como "yeah", "well" e "so"
  se repetem ainda mais.
- **Exagero:** reconhecer muitas palavras de uma frase não é entender a frase. Para compreender bem a fala, estudos
  indicam ~95% das palavras conhecidas, o que pede 2.000–3.000 famílias de palavras (van Zeeland & Schmitt, 2012;
  Schmitt & Adolphs, 2003). Não encontramos fonte para o número "187 = 80%".

Conclusão prática: começar pelas palavras mais frequentes é o melhor investimento inicial, **desde que dentro de frases**.

## Como funciona

- 200 palavras muito frequentes na conversa, em 10 níveis de 20 (pessoas e o básico, verbos que mais aparecem,
  conectores e reações, perguntas e preposições, tempo, pessoas e coisas, descrever, verbos do dia a dia, possessivos
  e modais, "cola" da conversa). A ordem é aproximada: listas de frequência variam conforme o corpus.
- Cada palavra vem numa **frase pronta e útil** (ex.: *think* → "What do you think?"), com áudio gravado.
- Cada nível tem duas etapas: **ouvir e repetir** as 20 frases, depois **falar** cada frase a partir do português, com a
  palavra-chave como dica. O que não sai volta 2 frases depois, o "quase" volta 4 depois, e o acerto ganha uma
  confirmação (mesma fila do Turbo).
- As frases entram na revisão espaçada (FSRS) com a nota da sessão. No fim, o app sugere usar 3 frases numa
  conversa real naquele dia.

API: `GET /core`, `GET /core/levels/{1–10}`, `POST /core/levels/{n}/complete` `{results: [{word_id, rating}], duration_seconds, plan_day?, plan_activity_id?}`.

## Fontes

- Oxford English Corpus — os 100 lemas mais frequentes somam cerca de 50% das palavras: [Most common words in English](https://en.wikipedia.org/wiki/Most_common_words_in_English).
- Schmitt, N. & Adolphs, S. (2003). Lexical coverage of spoken discourse. *Applied Linguistics*, 24(4), 425–438.
- van Zeeland, H. & Schmitt, N. (2012). Lexical coverage in L1 and L2 listening comprehension. *Applied Linguistics*, 34(4), 457–479.

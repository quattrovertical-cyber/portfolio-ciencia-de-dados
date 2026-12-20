# Spec A2 — Investigation Engine com Statistical Candles M5

**Versão:** 1.0.2
**Commit de referência:** `e434d51`
**Estado:** Aberta — substitui metodologicamente a Spec A1
**Revisão:** versão e commit serão atualizados somente quando tarefa aceita
entrar em commit Git. A spec encerra apenas com todas as tarefas A2 concluídas.

## Problem Statement

Como pesquisador, preciso investigar de forma causal, observável e
reexecutável se a estrutura intraperíodo dos ticks do US500 contém informação
preditiva para o comportamento futuro de candles brutos M5. A arquitetura A1
baseada em M1, 50/51/56/57 features e implementação parcial não representa
mais o problema definido. Ela não deve continuar como pipeline operacional,
nem seus resultados, pesos, previsões ou artefatos podem ser reutilizados.

## Solution

Construir um único Investigation Engine, invocado por CLI e configurado em
TOML, que usa duas bases locais independentes de 2026: ticks para gerar
Statistical Candles M5 e candles brutos M5 para a grade temporal e targets.
O engine executa WFA causal sobre o mesmo dataset de 34 entradas para a
referência empírica, GLM, Histogram Gradient Boosting e FanMLP 34→16→132,
produzindo evidência OOS e diagnósticos de coerência sem correções posteriores.

## User Stories

1. Como pesquisador, quero usar US500 como único instrumento, para manter uma
   investigação delimitada e observável.
2. Como pesquisador, quero identificar separadamente os Parquets de ticks e
   candles brutos M5, para preservar a autoridade independente de cada base.
3. Como pesquisador, quero que o candle bruto M5 defina a chave temporal, para
   que Statistical Candles existam mesmo em intervalos sem fluxo de ticks.
4. Como pesquisador, quero calcular quantis exatos dos ticks, para que nenhum
   resumo intermediário perca a distribuição observada.
5. Como pesquisador, quero registrar baixa atividade e validade por feature,
   para distinguir ausência de suporte matemático de falha de captura.
6. Como pesquisador, quero um vetor fixo de 34 features, para comparar os
   modelos sem variantes, seleção diferenciada ou caminhos paralelos.
7. Como pesquisador, quero calcular targets somente dos candles brutos M5,
   para não misturar a informação de entrada com a verdade observada futura.
8. Como pesquisador, quero preservar a duração temporal de horizontes
   intradiários e datas de negociação observadas para D1/W1, para não ocultar
   interrupções naturais da negociação.
9. Como pesquisador, quero que elegibilidade de feature e target seja
   independente, para não apagar informação temporal por uma restrição do
   modelo.
10. Como pesquisador, quero registrar previsão impossível no corte inelegível,
    para não substituir sua origem temporal silenciosamente.
11. Como pesquisador, quero que cada modelo use exatamente as mesmas origens,
    folds, targets e informação temporalmente disponível, para que a
    comparação OOS seja atribuível ao modelo.
12. Como pesquisador, quero manter referências empírica, GLM e HGB, para
    contextualizar a FanMLP sem custo computacional desproporcional.
13. Como pesquisador, quero a FanMLP com seis cabeças de 22 saídas, para
    estimar os seis horizontes sob o mesmo contrato de 132 saídas.
14. Como pesquisador, quero perdas probabilísticas e pesos adaptativos
    aprendidos somente em IS, para combinar tarefas sem pesos arbitrários.
15. Como pesquisador, quero treinar todo o orçamento de épocas e registrar
    curvas completas, para observar convergência e sobreajuste sem early
    stopping.
16. Como pesquisador, quero escolher checkpoint pela validação cronológica
    interna não ponderada, para manter OOS inteiramente independente.
17. Como pesquisador, quero medir cruzamentos, domínios e calibração no OOS
    sem corrigir previsões, para tornar as deficiências resultados observáveis.
18. Como pesquisador, quero executar a mesma pipeline sobre fixture e dados
    reais, para verificar contratos sem criar exceções de teste.
19. Como pesquisador, quero validar TOML antes da execução e copiá-lo para os
    artefatos, para reproduzir uma investigation run local.
20. Como pesquisador, quero persistir dados derivados mensalmente em Parquet,
    para processar 2026 localmente sem carregar tudo em memória.
21. Como pesquisador, quero benchmark de hardware no fold de maior carga,
    para definir orçamento fixo de épocas sem olhar para OOS.
22. Como pesquisador, quero que código novo e alterado siga PEP 8, para manter
    a implementação legível e consistente.

## Implementation Decisions

- Há um único pipeline operacional: ticks → Statistical Candles M5 → dataset
  causal com targets M5 → WFA → evidência. A infraestrutura existente de CLI,
  TOML e uv é adaptada, não duplicada.
- Ticks e candles brutos M5 têm identidades, hashes e auditorias independentes.
  Divergência entre Bid derivado de ticks e close bruto M5 é informação de
  auditoria, não exclusão, correção ou quebra de continuidade.
- Cada candle bruto M5 cria uma chave de Statistical Candle. Períodos sem
  candle bruto, inclusive fechamentos naturais auditados, não geram nenhum dos
  dois; não há imputação ou reconstrução nesta etapa.
- As 34 entradas, sua ordem, unidades, quantis exatos e convenções para
  N=0/1/2 são as do contrato técnico. Os campos de auditoria não entram no
  vetor. Não existem M1 ou outras granularidades preditivas, variantes
  50/51/56/57, volume relativo, seleção de feature ou compatibilidade A1.
- O dataset remove na geração somente origens com feature obrigatória
  explicitamente inválida. Validade de targets é independente. Não há filtro
  tardio, imputação artificial ou deslocamento da origem de previsão.
- Os targets usam exclusivamente OHLC/fechamentos M5 brutos. Para cada
  horizonte: direção é `sign(C_H-C0)`; excursão superior é
  `max(0,max(H_i)-C0)`; inferior é `min(0,min(L_i)-C0)`; amplitude é
  exatamente `ES-EI`; eficiência usa apenas a trajetória dos fechamentos M5 e
  vale zero com trajetória nula.
- Horizontes são 3, 6, 12 e 48 intervalos M5 consecutivos para 15m, 30m, 1h e
  4h, sem ignorar lacunas. D1 termina no último M5 da próxima data observada e
  W1 no último M5 da quinta data observada.
- A WFA preserva rolling 21 IS/5 OOS e anchored cíclico 21/42/63 IS por datas
  de negociação observadas; treino só usa targets integralmente realizados em
  IS. A emissão ocorre uma vez no corte e é congelada antes da associação OOS.
- Referência empírica incondicional, GLM, HGB e FanMLP recebem as mesmas 34
  features, origens, targets, folds e critérios OOS. Transformações exigidas
  por cada modelo são ajustadas só na IS.
- A FanMLP é 34→16→132. Por horizonte: três logits de direção, sete quantis de
  deslocamento assinado e três quantis para amplitude, eficiência, excursões
  superior e inferior. Softmax/Cross-Entropy é usado para direção e Pinball
  Loss individual para cada quantil contínuo.
- Não há penalidade de cruzamento, ordenação, truncamento ou reparo de saída.
  Uncertainty Weighting aprende 36 parâmetros `s` apenas na IS, por
  `exp(-s)L+s`, usando Cross-Entropy ou média das perdas Pinball conforme a
  tarefa. O termo `+s` evita a redução trivial do peso a zero.
- Escalas numéricas são estimadas somente no segmento de treino interno à IS.
  A validação cronológica interna escolhe o checkpoint pela média não
  ponderada das 36 perdas normalizadas. O orçamento de épocas é integral e
  fixado após benchmark local; early stopping não é usado.
- Avaliação OOS é individual por target e horizonte, sem ponderar métricas
  pelos pesos aprendidos. Ela mede perdas, calibração, cobertura, cruzamentos,
  violações de domínio, coerência, estabilidade e desempenho separado de
  targets integralmente observados e parcialmente imputados (se estes vierem
  a existir no futuro).
- Configurações TOML contêm somente parâmetros operacionais e de treinamento
  configuráveis; contratos matemáticos, arquiteturais e metodológicos ficam
  nesta spec e nos ADRs. O TOML validado é copiado integralmente aos
  resultados.
- A fixture determinística contém ticks e candles brutos M5, usa o mesmo
  engine e prova valores conhecidos para as 34 features, N=0/1/2, Bid/Ask
  parcial, fechamento natural, lacuna de captura simulada, seis horizontes,
  132 saídas e causalidade. Não demonstra qualidade preditiva.
- Dados brutos, derivados, pesos, previsões e logs completos são locais e
  ignorados pelo Git. Código novo ou modificado atende PEP 8.

## Task Plan

| ID | Estado | Tarefa | Critério de aceite |
|---|---|---|---|
| A21 | Concluída — #10 | Entrada e Investigation Engine | Uma execução CLI valida TOML, identidades das duas bases e copia a configuração aos artefatos. |
| A211 | Concluída — #10 | Contrato dual | Ticks e M5 bruto são lidos como autoridades independentes e suas auditorias são registradas. |
| A22 | Concluída — #11 | Statistical Candle M5 | O engine persiste Parquet mensal derivado na grade M5 bruta com auditoria e 28 features exatas. |
| A221 | Concluída — #11 | Baixa atividade | N=0/1/2 e Bid/Ask parcial seguem convenções determinísticas sem exclusão automática. |
| A23 | Aberta | Dataset causal | O dataset une 34 features e targets M5, conservando validade independente e origens inelegíveis explícitas. |
| A231 | Aberta | Targets multihorizonte | Os seis horizontes obedecem fórmulas, duração temporal e interrupções naturais auditadas. |
| A24 | Aberta | WFA e referências | Empírico, GLM e HGB executam os mesmos folds e emissões congeladas no dataset A2. |
| A241 | Aberta | Comparabilidade | Nenhum modelo recebe feature, origem, target, transformação temporal ou avaliação diferenciada. |
| A25 | Aberta | FanMLP probabilística | FanMLP 34→16→132 treina com perdas aprovadas, Uncertainty Weighting e checkpoint cronológico interno. |
| A251 | Aberta | Orçamento e benchmark | Hardware, estabilidade, recursos e curvas completas definem e documentam épocas fixas. |
| A26 | Aberta | Evidência OOS | Métricas individuais, calibração, cruzamentos, domínios e resultados negativos ficam observáveis. |
| A261 | Aberta | Artefatos reproduzíveis | Resultados preservam TOML, identidades, versões e configuração de hardware sem dados brutos. |
| A27 | Aberta | Verificação integrada | Fixture compacta percorre o mesmo CLI e prova os contratos externos A2. |
| A271 | Aberta | Testes de contrato | Testes focados verificam fórmulas, elegibilidade, emissão única e fronteiras de dados. |

## Testing Decisions

- O seam principal é uma invocação única do Investigation Engine por CLI sobre
  fixture determinística de ticks e candles brutos M5.
- Testes de contrato complementam esse seam apenas onde fórmulas, bordas de
  N=0/1/2, targets e causalidade não forem diagnosticáveis com precisão no
  resultado ponta a ponta.
- O mesmo caminho de produção é usado por fixture e dados reais; testes não
  validam detalhes internos, desempenho preditivo ou resultados legados.
- Antes de fixar o orçamento de épocas, um fold representativo de maior carga
  mede tempo por época, memória, CPU/GPU, estabilidade numérica e hardware.

## Out of Scope

- Reuso de código operacional, dados, modelos, previsões, pesos, métricas ou
  resultados do legado ou da arquitetura A1.
- Candles preditivos em M1, M15, M30, H1, H4 ou D1; múltiplos pipelines;
  variantes 50/51/56/57, volume relativo; seleção de features.
- Imputação/reconstrução de lacunas nesta etapa, trading, retorno financeiro,
  otimização por OOS, busca ampla de hiperparâmetros, GradNorm, early stopping,
  penalidade ou reparo de cruzamento de quantis.
- Publicação de dados locais, pesos, previsões integrais ou logs completos.

## Further Notes

- A1 e issues #2–#8 permanecem registro histórico e não satisfazem tarefas
  A2. O commit `b515cc4` permanece congelado como histórico, sem incorporação
  à arquitetura vigente.
- ADRs 0001, 0004, 0005, 0006 e 0009 continuam vigentes quando compatíveis;
  ADRs 0002, 0003, 0007 e 0008 são reconciliados por esta spec e ADRs A2.
- Esta spec é a fonte de escopo; o contrato técnico concentra as fórmulas para
  não duplicá-las nos demais documentos.


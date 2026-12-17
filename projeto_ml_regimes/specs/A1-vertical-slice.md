# Spec A1 — Vertical slice preditivo verificável

**Versão:** 0.2.5  
**Commit de referência:** `9964d76`  
**Estado:** Aberta  
**Revisão:** a versão e o commit de referência serão atualizados somente quando uma tarefa aceita entrar em commit Git.

## Problem Statement

Como pesquisador, preciso de uma vertical pequena, funcional e verificável que reconstrua o **multihorizon predictive problem** de US500 sem reutilizar datasets, pesos, previsões, métricas ou resultados do projeto anterior. Hoje o novo repositório possui apenas as decisões de domínio, sem um fluxo que permita observar, medir e reproduzir uma **investigation run**.

## Solution

Construir uma única vertical, conduzida por CLI e configuração TOML, que leia uma fixture sintética determinística e uma entrada local compatível com exportação MT5, produza **feature-valid observations**, treine os **reference models** e a FanMLP, execute **walk-forward analysis** curta e gere evidências compactas. A vertical não executará campanha de escala nem produzirá conclusões financeiras.

## User Stories

1. Como pesquisador, quero executar todo o fluxo por um único CLI, para não depender de scripts desconexos.
2. Como pesquisador, quero declarar uma investigation run em TOML, para que parâmetros, seed, período e geometria WFA não fiquem dispersos em comandos ou código.
3. Como pesquisador, quero adaptar exportações tabulares MT5 ao **market-data contract**, para que o restante do pipeline não dependa do formato do broker.
4. Como pesquisador, quero registrar a **input identity** de cada entrada local, para poder identificar exatamente os dados de uma execução sem versionar os dados brutos.
5. Como pesquisador, quero gerar deterministicamente os targets em todos os **forecast horizons**, para que o dataset possa ser verificado e reproduzido.
6. Como pesquisador, quero gerar as 50 features preservadas e as extensões aprovadas de contexto temporal e volume, para testar informação intradiária sem misturar hipóteses não declaradas.
7. Como pesquisador, quero que uma observação inválida seja explicitada na geração, para que o treino não oculte defeitos por filtragem silenciosa.
8. Como pesquisador, quero comparar variantes de 50, 51, 56 e 57 features nas mesmas previsões OOS, para identificar a contribuição de tempo e volume.
9. Como pesquisador, quero treinar referências empírica, linear e de boosting, para contextualizar qualquer resultado da FanMLP.
10. Como pesquisador, quero que cada fold de **walk-forward analysis** re-treine apenas com informação IS e emita previsões OOS antes de acessar seus targets, para preservar causalidade.
11. Como pesquisador, quero métricas probabilísticas e comparações pareadas por horizonte, para observar qualidade, calibração e estabilidade sem depender de métricas financeiras ou resultados anteriores.
12. Como pesquisador, quero uma única execução sintética ponta a ponta, para verificar o comportamento externo da vertical antes de usar dados reais ou recursos em escala.
13. Como pesquisador, quero um relatório compacto mesmo quando o resultado for negativo, para que a investigação tenha encerramento observável e não induza otimização retrospectiva.

## Implementation Decisions

- A vertical usa Python compatível com `>=3.12.13`, ambiente e lockfile gerenciados por `uv`, e um CLI único com subcomandos de ingestão, geração de dataset, treino, WFA e benchmark.
- Executáveis trazem cabeçalho com título, objetivo, versão e commit/revisão; módulos de produção usam docstrings e comentários que expliquem funções e execuções principais. O changelog detalhado permanece no Git.
- Configurações de investigation run são TOML versionados. Dados, datasets, pesos, previsões e logs integrais pertencem à área local ignorada; código, specs, testes e relatórios compactos são versionados.
- O primeiro adaptador aceita as colunas tabulares MT5 de data, hora, OHLC, tick volume, volume e spread. Ele normaliza timestamps para UTC, preserva volume e spread como metadados e exige OHLC ordenado.
- US500 é o identificador canônico; o símbolo do provedor pertence à configuração do adaptador.
- A IS completa de cada fold WFA é o universo de treino e contexto histórico permitido. A previsão é emitida uma vez no corte do fold para os horizons 15m, 30m, 1h, 4h, D1 e W1; D1 equivale ao próximo trading date e W1 aos próximos cinco trading dates observados.
- Uma origem histórica só compõe o treino do fold quando o intervalo completo de seu target termina no máximo no corte IS/OOS. Origens cujos targets cruzem o corte são inelegíveis para treino; a origem no corte é exclusivamente a previsão OOS.
- O dataset preserva os targets de direção, deslocamento assinado, amplitude, excursões superior/inferior e eficiência direcional. Mantém a semântica explícita de `zero_path` quando aplicável.
- O vetor de features suporta quatro variantes fixas para ablação: base 50; base mais **relative tick-volume feature** (51); base mais **temporal context block** (56); e ambas (57).
- A feature de volume é calculada exclusivamente com informação disponível na IS; sua escala é ajustada somente no IS pelo transformador do modelo.
- Uma **feature-valid observation** requer vetor finito. Gaps ou valores que inviabilizem o suporte de uma observação produzem rejeição explícita com motivo; a execução falha somente por violação do contrato ou ausência total de observações válidas.
- A suíte de **reference models** é: distribuição empírica incondicional; logística multinomial L2 para direção e Ridge para targets contínuos, ambos com calibração cronológica apropriada; e Histogram Gradient Boosting probabilístico/de localização com calibração cronológica de resíduos. ARIMA, GARCH, conformal, florestas e ensembles não pertencem à A1.
- A FanMLP usa camada oculta de 16 unidades e saída multitarefa de 132 componentes: seis cabeças de 22 saídas, uma para cada horizon (15m, 30m, 1h, 4h, D1 e W1) — direção com 3 probabilidades; deslocamento com 7 quantis; amplitude, eficiência direcional, excursão superior e excursão inferior com 3 quantis cada. A largura de entrada varia somente entre 50, 51, 56 e 57. Ela e todas as referências são treinadas novamente por fold.
- A WFA usa **trading dates**: datas civis UTC com pelo menos uma barra. Rolling usa 21 datas IS e 5 datas OOS; anchored cíclico usa 21, 42 e 63 datas IS, com reinício após 63. Fins de semana e datas sem dados não contam. A OOS deve comportar integralmente W1.
- Todo fold ajusta scaler, referências, calibrações e modelo apenas no IS. No corte entre IS e OOS, cada modelo emite e congela uma previsão por horizon; os targets são associados somente quando cada futuro se realiza integralmente na OOS.
- Avaliação inclui as métricas probabilísticas acordadas: log loss, Brier e seus diagnósticos; pinball, MAE, RMSE, viés, cobertura e interval score; coerência; estabilidade temporal; e diferenciais de perda pareados contra referências. CRPS e inferência dependente formal não pertencem à A1.
- Relatórios são compactos e distinguem resultado técnico, métricas OOS, limitações e resultado negativo. Não incluem p-valores/intervalos iid, métricas financeiras, estratégia de trading, rankings globais ou comparação com números do legado.

## Task Plan

| ID | Estado | Tarefa | Critério de aceite |
|---|---|---|---|
| A10 | Concluída — #2 | Fundação de execução | CLI, uv, TOML e convenções de revisão permitem declarar e iniciar uma investigation run. |
| A100 | Concluída — #2 | Configuração e dependências | O ambiente é resolvido por uv e os comandos documentados usam `uv run`. |
| A101 | Concluída — #2 | CLI e cabeçalhos | Um CLI único expõe os subcomandos previstos; executáveis obedecem à convenção de cabeçalho. |
| A20 | Concluída — #3 | Adaptador e contrato de dados | Entrada MT5 é normalizada e sua input identity é produzida. |
| A200 | Concluída — #3 | Leitura MT5 | O adaptador interpreta o esquema tabular aprovado e preserva metadados não-modelo. |
| A201 | Concluída — #3 | Normalização e identidade | UTC, ordenação, schema, intervalo, contagem e hash são verificáveis. |
| A30 | Em andamento — #4 | Dataset determinístico | Targets e quatro variantes de features são produzidos com rejeições explícitas. |
| A300 | Concluída — #4 | Targets multihorizonte | Os seis predictive targets e suas máscaras/semânticas são calculados nos horizons 15m, 30m, 1h, 4h, D1 e W1 a partir do corte WFA. |
| A301 | Aberta | Features e ablação | As variantes 50/51/56/57 são derivadas da mesma origem histórica elegível. |
| A302 | Em andamento — #4 | Qualidade de geração | Gaps e features inválidas são expostos por motivo; não há filtro corretivo tardio. |
| A40 | Concluída — #6 | Reference models | Empírico, GLM e boosting geram objetos preditivos comparáveis por fold. |
| A400 | Concluída — #5 | Empírico | Probabilidades e quantis incondicionais usam exclusivamente IS. |
| A401 | Concluída — #5 | GLM regularizado | Logística e Ridge usam transformação/calibração cronológica restrita ao IS. |
| A402 | Concluída — #6 | Boosting | Boosting limitado produz probabilidades/localização e calibração cronológica sem busca ampla. |
| A50 | Aberta | FanMLP | A rede multitarefa treina nas quatro larguras de entrada e preserva seis cabeças de 22 saídas, totalizando 132 componentes. |
| A60 | Em andamento — #5 | Walk-forward analysis | Folds por trading date re-treinam causalmente, emitem e congelam OOS antes da avaliação. |
| A600 | Concluída — #5 | Calendário WFA | Geometrias rolling e anchored seguem 21/5 e 21/42/63 datas observadas, com OOS suficiente para W1. |
| A601 | Concluída — #5 | Emissão e coleta OOS | Uma previsão por horizon é congelada no corte IS/OOS e associada somente ao target futuro realizado na OOS. |
| A70 | Aberta | Métricas e relatório | Métricas acordadas e relatório compacto tornam a investigação observável. |
| A700 | Aberta | Métricas e comparações | Métricas por horizonte/modelo/variante e diferenciais pareados são calculados nas mesmas linhas OOS. |
| A701 | Aberta | Relatório compacto | O relatório comunica configuração, input identity, suporte, resultados e limites sem interpretação financeira. |
| A80 | Aberta | Verificação | Testes unitários e uma execução única ponta a ponta validam comportamento externo. |
| A800 | Aberta | Fixture sintética | A fixture determinística cobre dados, targets, features, folds e resultados esperados. |
| A801 | Aberta | Testes unitários | Transformações, targets e causalidade WFA são testados por seus contratos externos. |
| A802 | Aberta | Teste de integração | Uma única invocação do CLI sobre a fixture produz dataset, treino, WFA e relatório verificáveis. |

## Testing Decisions

- O principal seam é uma invocação do CLI sobre a fixture sintética determinística. É o teste de maior nível e valida o comportamento observável da vertical completa.
- Testes unitários existem apenas para contratos de transformação, targets, elegibilidade de observações e causalidade WFA que não sejam diagnosticáveis com precisão no seam ponta a ponta.
- Testes não inspecionam detalhes internos, relatórios redundantes, manifests ou resultados de mercado anteriores.
- A fixture não é uma comparação de mercado: ela prova invariantes, identidades, emissão OOS congelada, equivalência de configurações e reprodutibilidade da geração.
- Benchmark de hardware, equivalência serial/paralela e projeção de recursos ficam fora desta spec e serão tratados pela Spec A2.

## Out of Scope

- Implementação de qualquer tarefa antes do aceite desta spec.
- Campanha WFA em escala, seleção de período real e execução de resultados de mercado.
- Benchmark de hardware, paralelismo produtivo, GPU e projeção de custo/armazenamento em escala.
- ARIMA, GARCH, conformal prediction, Random Forest, ensembles, CRPS, inferência temporal formal e qualquer busca ampla de hiperparâmetros.
- Estratégia financeira, métricas de rentabilidade, decisão de trading ou alegação de previsão/rentabilidade.
- Migração de código, artefatos, resultados ou referências numéricas do projeto anterior.
- Publicação de dados locais, pesos, previsões integrais ou logs de execução no Git.

## Further Notes

- Esta spec respeita os ADRs 0001 a 0009 e o vocabulário do glossário do projeto.
- A primeira amostra real MT5 pode ser usada localmente como demonstração manual, mas não integra a fixture versionada nem serve como comparação histórica.
- Ao encerrar A1, aplica-se o marco de continuidade: correções técnicas podem repetir A1; qualquer expansão metodológica exige nova spec numerada com hipótese e critério de encerramento.
- A spec está publicada como GitHub Issue #1 com o rótulo `ready-for-agent`.

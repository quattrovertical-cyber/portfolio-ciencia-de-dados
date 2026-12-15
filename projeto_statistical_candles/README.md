# Statistical Candles

[Localização de dados, publicações e reprodução](GOVERNANCE/ARTIFACT_PATHS.md)

[Reprodução e acervo](GOVERNANCE/PORTFOLIO.md) · [Plano de reorganização](GOVERNANCE/MIG_01.md) · [Estado vigente](GOVERNANCE/PROJECT_STATE.md)

**Política aprovada em 2026-12-15 (migração em andamento):** código, documentação e relatórios compactos por etapa/run_id permanecem versionados; todos os artefatos computacionais integrais têm base oficial local em `statistical_candles/artifacts/`. Extratores versionados em `statistical_candles/src/extract/` produzirão relatórios em `statistical_candles/reports/` (operacional inclusive falhas e retomadas, resultados e proveniência, síntese científica). Ver [AGENTS.md](AGENTS.md) e cursor. Caminhos de dados históricos neste documento referem-se à estrutura anterior; mapa físico v1 aplicado, não executar comandos históricos nem presumir disponibilidade remota. Critérios científicos inalterados.

Pipeline de ciência de dados para estimação probabilística multihorizonte do comportamento futuro do US500: localização terminal, deslocamento assinado, amplitude total, excursões superior/inferior e eficiência direcional em 5, 15, 30, 60 e 240 barras M1, com aprendizagem neural e backpropagation explícito.

## Objetivo científico

Investigar se a organização estatística dos movimentos passados contém informação condicional sobre movimentos futuros, mesmo sob equilíbrio marginal entre altas e baixas. Persistência direcional é hipótese científica ainda não demonstrada; a eficiência direcional passa a dimensão comportamental do novo contrato. A amplitude futura é a máxima menos a mínima das barras futuras; não equivale à volatilidade, deslocamento líquido ou lucro capturável.

Ver [contrato científico ilustrado — §0.15](PREDICTIVE_PIPELINE.md#015-contrato-científico-vigente--leque-probabilístico-do-movimento-2026-12-14). Bandas de localização e excursão em gráficos distintos, empilhados; resultados científicos do novo modelo ainda não interpretados.

## Dados e resultados

- Base histórica inicial MT5: 100.000 barras M1, 02/09–11/12/2026. Dataset integrado: 483.575 janelas, 50 features (distribuição 24, amplitude 9, trajetória 11, dinâmica 6) e 8 metadados. [Features](https://github.com/quattrovertical-cyber/portfolio-ciencia-de-dados/blob/9c35f5e8a9efb314758776d3e1eb8ca52b22f397/projeto_statistical_candles/statistical_candles/data/analysis/multiscale_features.parquet).
- Exploração estatística e reprodução SC-013 encerradas; evidências preservadas no [arquivo histórico](experiments/exploratory/README.md). Não demonstram previsão ou fractalidade.
- Experimento escalar histórico: MAE diagnóstico zero 1,7474, Ridge 1,7577, rede 1,9020. Resultado desfavorável preservado (§8.4); não é resultado dos novos alvos.
- Dataset multihorizonte histórico aceito: 98.978 candidatos, 84 colunas, 10 alvos, máscaras individuais; 81.458 elegíveis simultaneamente nos cinco horizontes. [Dataset](https://github.com/quattrovertical-cyber/portfolio-ciencia-de-dados/blob/9c35f5e8a9efb314758776d3e1eb8ca52b22f397/projeto_statistical_candles/statistical_candles/data/predictive/pred02r/20261213T205614Z_9b1512f9/supervised_multihorizon.parquet).
- Baselines probabilísticos históricos: aceite funcional sintético PASS 5/5. Logística e Ridge aprenderam relações artificiais; nenhuma evidência de previsão de mercado nesta etapa.

## Direção vigente

| Etapa | Estado |
|---|---|
| PRED-01R — contrato | Concluída |
| PRED-02R — dataset multihorizonte | Aceita |
| PRED-03R — baselines | Aceite funcional |
| PRED-04R — rede 50→16→30 | Treino real PASS 4/4; aceite operacional |
| PRED-05.1 — engenharia de entradas ampliadas | Aceita operacionalmente; elegibilidade aprovada |
| PRED-05.1 — geometria e suporte WFA | Protocolo, calendário e auditoria de suporte aceitos |
| PRED-05.1 — novo contrato e alvos | Receita aprovada; 2.758.655×65, construção integral aceita |
| PRED-05.1 — leitor causal | Fixture e metadados PASS; integração de campanha pendente |
| PRED-05.1 — referências | PASS 60/60, sintético |
| PRED-05.1 — rede 50→16→110 | PASS 11/11, sintético; 2686 parâmetros |
| PRED-05.1 — benchmark de aprendizagem | Serial/paralelo aceitos no escopo sintético; seis workers BLAS 1 |
| PRED-05.1 — integração e recuperação | PASS 8/8 e 6/6; retomada externa 2/4/0, referência serial equivalente |
| PRED-05.1 — pré-flight da campanha | 820 folds, PASS por metadados; projeção de parede 8,48 h |
| PRED-05.1 — núcleo produtivo e diagnósticos | Executado na campanha integral; reconciliação pendente |
| PRED-05 — WFA/WFO | PASS 820/820 e auditoria local 12/12 relatados; publicação e análise pendentes |

A rede anterior previa probabilidades de baixa/neutro/alta e quantis Q10/Q50/Q90 por horizonte. Treino real PRED-04R aceito operacionalmente por relatório e identidades (§0.14): loss 0,685081→0,450338, 46499 previsões janela/h. Diagnóstico: neural acurácia h240 59,21%, mas log loss inferior às referências em qualidade em todos h; amplitude pinball melhor que empírico 5/5, Ridge menor MAE 5/5. Calibração insuficiente e 517 inversões inter-horizonte. Evidência preliminar, sem generalização, persistência ou causalidade demonstradas. Validação principal futura: rolling e anchored cíclico inicialmente, cluster posterior conforme adaptação de Korotky, com métricas probabilísticas e calibração IS/OOS. Eventual refinamento de sinal separado; não há estratégia financeira nem alegação de rentabilidade.

WFA aprovada: rolling fixo mensal/semanal e incremental cíclico até três meses com reinício, motivados por hipótese de assimilação de informação econômica, CPU padrão e GPU opcional selecionável. Fonte ampliada 2019–2026 aceita: 2.800.304 barras M1 e 2.758.655 janelas M15×58, 50 features originais; 190 janelas com momentos indefinidos esperados, preservadas no dataset bruto e inelegíveis para modelos que exigem X finito, sem imputação. [Base M1](https://github.com/quattrovertical-cyber/portfolio-ciencia-de-dados/blob/9c35f5e8a9efb314758776d3e1eb8ca52b22f397/projeto_statistical_candles/statistical_candles/data/predictive/pred05_1_ingestion/20261213T232726Z_f3614e4a/dataset.parquet) e [features M15](https://github.com/quattrovertical-cyber/portfolio-ciencia-de-dados/blob/9c35f5e8a9efb314758776d3e1eb8ca52b22f397/projeto_statistical_candles/statistical_candles/data/predictive/pred05_1_features/20261213T234806Z_d237edf8/dataset.parquet). Aceite operacional, não evidência de previsão. Ver §§3.2.1–3.2.8; protocolo aprovado em §3; 410 folds de calendário por modalidade materializados e aceitos (não previsões); auditoria de suporte aceita (820 folds, 8200 registros, zero vazios).

A campanha planejada contém 820 ajustes neurais de 100 épocas (410 por modalidade), 33.129.938 participações IS na união dos horizontes e 5.457.232 emissões OOS acumuladas entre modalidades. Pré-flight: projeção serial 26,88 h, seis workers 8,48 h, previsões estimadas 10,62 GB; 456 folds fora da faixa do benchmark, CPU agregada e orçamento total de disco ainda não verificados. Os testes de integração e recuperação utilizaram fixtures, não resultados de mercado; recuperação externa controlada não comprova resistência a perda de energia. O treinamento real do contrato atual foi concluído conforme relato local; 37,268 h CPU e 9,397 h de execução, sem aceite científico ainda. Próxima ação exclusivamente no cursor.

## Organização e continuidade

- [Contrato e evidências](PREDICTIVE_PIPELINE.md): §§0.15–0.16 contrato vigente e aceites; §§0.5–0.14 evidências históricas; [§0.14 relatório do primeiro treino real](PREDICTIVE_PIPELINE.md#014-pred-04r--primeiro-treinamento-real-multihorizonte-relatório-científico-2026-12-13); §3 geometria WFO; §8.4 experimento escalar histórico.
- [Metodologia](METHODOLOGY.md): dados, features, suporte temporal e validação.
- [Contexto científico](GOVERNANCE/SCIENTIFIC_CONTEXT.md) e [redirecionamento](GOVERNANCE/STRATEGIC_REDIRECTION.md).
- [Índice](GOVERNANCE/PROJECT_INDEX.md) e [histórico](GOVERNANCE/CHECKPOINTS/INDEX.md).
- [AGENTS.md](AGENTS.md) e [cursor vigente](GOVERNANCE/PROJECT_STATE.md): leitura inicial obrigatória antes de executar. Ambiente uv na raiz do repositório.

# Índice seletivo

[Matriz de reprodução do legado e catálogo de 37 arquivos](MIG_01_LEGACY.md) — MIG-01.5.

[Conclusões e limites da exploração](../testes_e_validacoes/SCIENTIFIC_CONCLUSIONS.md) e [guia de reprodução](../testes_e_validacoes/REPRODUCTION.md) — MIG-01.6.

[Mapa físico e publicações propostas](MIG_01_MAP.md) — MIG-01.7.

[Reprodução e acervo](PORTFOLIO.md) · [Plano de reorganização](MIG_01.md) · [Estado vigente](PROJECT_STATE.md)

**Política aprovada em 2026-12-15 (migração em andamento):** código, documentação e relatórios compactos por etapa/run_id permanecem versionados; todos os artefatos computacionais integrais terão base oficial local em `statistical_candles/artifacts/`. Extratores versionados em `statistical_candles/src/extract/` produzirão relatórios em `statistical_candles/reports/` (operacional inclusive falhas e retomadas, resultados e proveniência, síntese científica). Ver [AGENTS.md](../AGENTS.md) e cursor. Caminhos de dados históricos neste documento referem-se à estrutura anterior; mapa de migração ainda pendente, não executar comandos históricos nem presumir disponibilidade remota. Critérios científicos inalterados.

Estado: [PROJECT_STATE.md](PROJECT_STATE.md). Instruções: [AGENTS.md](../AGENTS.md). Síntese: [SCIENTIFIC_CONTEXT.md](SCIENTIFIC_CONTEXT.md). Histórico por ID e intervalo: [CHECKPOINTS/INDEX.md](CHECKPOINTS/INDEX.md).

| Assunto | Fonte canônica | Checkpoints |
|---|---|---|
| Finalidade preditiva restaurada, inventário e planejamento aprovado | [STRATEGIC_REDIRECTION.md](STRATEGIC_REDIRECTION.md) | Revisão N3 e direção multihorizonte consolidada |
| Contrato vigente: leque probabilístico multihorizonte; WFA/WFO | [PREDICTIVE_PIPELINE.md](../PREDICTIVE_PIPELINE.md) §§0.15–0.16,3 | Receita aprovada; alvos, leitor, referências e rede aceitos nos escopos limitados; calendário e auditoria aceitos; §§0.5–0.14 históricos |
| Achados, hipótese de persistência, limites e direção | [PREDICTIVE_PIPELINE.md](../PREDICTIVE_PIPELINE.md) §0.11 | Síntese de marco, sem experimento novo |
| Rede vigente e referências | [PREDICTIVE_PIPELINE.md](../PREDICTIVE_PIPELINE.md) §0.16 | [FanMLP](../statistical_candles/src/predictive/neural_multihorizon.py), [validador](../statistical_candles/src/predictive/validate_fan_neural.py), [referências](../statistical_candles/src/predictive/probabilistic_baselines.py); PASS sintético 11/11 e 60/60; benchmark e integração aceitos nos escopos sintéticos |
| Núcleo causal e recuperação | [§0.16](../PREDICTIVE_PIPELINE.md) | [Leitor](../statistical_candles/src/predictive/read_wfa_fold.py), [integração](../statistical_candles/src/predictive/integrate_wfa_fold.py), [orquestração](../statistical_candles/src/predictive/orchestrate_wfa_folds.py), [coordenador](../statistical_candles/src/predictive/campaign_executor.py); escopos sintéticos, mercado bloqueado |
| Dimensionamento e plano de campanha | [§0.16](../PREDICTIVE_PIPELINE.md) | [Benchmark serial](../statistical_candles/src/predictive/benchmark_fan_learning.py), [paralelo](../statistical_candles/src/predictive/benchmark_fan_parallel.py), [pré-flight](../statistical_candles/src/predictive/preflight_wfa_campaign.py), [plano aceito](../statistical_candles/data/predictive/pred05_1_campaign_preflight/20261214T235612Z_a9588956/fold_plan.parquet); CPU agregada e disco integral pendentes |
| Alvos vigentes | [§0.16](../PREDICTIVE_PIPELINE.md) | [Construtor](../statistical_candles/src/predictive/build_multihorizon_dataset.py), [alvos selados](../statistical_candles/data/predictive/pred05_1_targets/20261214T175006Z_44159240/dataset.parquet); acesso causal por partição |
| Arquitetura neural probabilística anterior | [PREDICTIVE_PIPELINE.md](../PREDICTIVE_PIPELINE.md) §§0.10,0.12 | [Rede](../statistical_candles/src/predictive/neural_multihorizon.py), [verificador](../statistical_candles/src/predictive/check_neural_multihorizon.py); aceite funcional e treino real PASS |
| Decisões WFA, base ampliada e elegibilidade | [PREDICTIVE_PIPELINE.md §§3.2.1–3.2.8](../PREDICTIVE_PIPELINE.md) | PRED-05.1; rolling mensal/semanal e incremental trimestral cíclico aprovados, grade posterior, M1 e M15 aceitas, máscara X finita aprovada, protocolo §3, calendário e suporte aceitos |
| Base ampliada e features M15 | [M1](../statistical_candles/data/predictive/pred05_1_ingestion/20261213T232726Z_f3614e4a/dataset.parquet); [M15](../statistical_candles/data/predictive/pred05_1_features/20261213T234806Z_d237edf8/dataset.parquet) | 2800304×8 e 2758655×58; identidades e auditorias §§3.2.4–3.2.6 |
| Primeiro treino real multihorizonte | [PREDICTIVE_PIPELINE.md §0.14](../PREDICTIVE_PIPELINE.md) | PRED-04R; métricas, calibração, limitações e aceite operacional |
| Arquitetura neural e backpropagation (histórico) | [PREDICTIVE_PIPELINE.md](../PREDICTIVE_PIPELINE.md) §8 e [neural_model.py](../statistical_candles/src/predictive/neural_model.py) | PRED-04 escalar histórico, aceite e resultado §8.4; [executor](../statistical_candles/src/predictive/train_initial_model.py) publicado |
| Modelos de referência zero/Ridge | [PREDICTIVE_PIPELINE.md](../PREDICTIVE_PIPELINE.md) §7 e [baselines.py](../statistical_candles/src/predictive/baselines.py) | PRED-03 escalar histórico, §7.1 |
| Referências probabilísticas anteriores | [PREDICTIVE_PIPELINE.md](../PREDICTIVE_PIPELINE.md) §§0.8–0.9 | PRED-03R aceite funcional; [módulo](../statistical_candles/src/predictive/probabilistic_baselines.py) |
| Dataset multihorizonte anterior | [PREDICTIVE_PIPELINE.md](../PREDICTIVE_PIPELINE.md) §0.7 | PRED-02R aceita; executor histórico preservado no Git (blob 5bc6291d7a4c11457a4975de78ce8c33bbd7a65b); arquivo atual adaptado a §0.16 |
| Dataset supervisionado integral | [PREDICTIVE_PIPELINE.md](../PREDICTIVE_PIPELINE.md) §6 e [executor](../statistical_candles/src/predictive/build_supervised_dataset.py) | PRED-02 escalar histórico; aceite §6.1 |
| Objetivo, dados, janelas, features, ambiente | [METHODOLOGY.md](../METHODOLOGY.md), §§1–3,5,7–8,10–11 | SC-001–003 |
| Construção, integração, descritiva, escalonamento | [FOUNDATION.md](../testes_e_validacoes/EXPERIMENTS/FOUNDATION.md), §§6,11–13 | SC-001–006 |
| Nulos global, A/B, C e limitações | [NULL_MODELS.md](../testes_e_validacoes/EXPERIMENTS/NULL_MODELS.md), §§14.1–11 | SC-006–007 |
| Cobertura, oito métricas, lacunas | [BOUNDARY_AUDIT.md](../testes_e_validacoes/EXPERIMENTS/BOUNDARY_AUDIT.md), §§14.12–14.12.11 | CP-004/006/008/010/012/014/016/018/020/022/024/026/028 |
| Ambiente, algoritmo, critérios, lotes, eficiência | [INDEPENDENT_REPRODUCTION.md](../testes_e_validacoes/EXPERIMENTS/INDEPENDENT_REPRODUCTION.md), §§14.12.12–15 | CP-030/032/034/035a/036/038 |
| Preparação, preflight, implementação, benchmark, auditoria e retomada independente | [INDEPENDENT_REPRODUCTION.md](../testes_e_validacoes/EXPERIMENTS/INDEPENDENT_REPRODUCTION.md), §§14.12.16–21 | SC-013, preparação, proporcionalidade, produção e aceite integral |

Localizadores operacionais de SC-013 (não instruções de execução): [código histórico](../testes_e_validacoes/statistical_candles/src/analysis/), [evidências de preflight, testes, benchmark, auditoria e retomada](../testes_e_validacoes/statistical_candles/data/analysis/independent_reproduction/). Consultar a tabela de registros recentes no índice de checkpoints para localizar a revisão e a linha exatas, inclusive falhas e ressalvas. Ambiente vigente: METHODOLOGY.md §8; protocolo de codagem: AGENTS.md.

Dados e código: [statistical_candles/](../statistical_candles/). Manifesto de entradas e referências: CP-030. Processar dados volumosos programaticamente. Consultar seções por título, não carregar relatórios inteiros sem necessidade. Histórico anterior no Git, referência c7df9020b2c0e4225cf81d89d7b48a79df5d7e70. Decisões ficam junto ao experimento pertinente; não criar duplicatas.

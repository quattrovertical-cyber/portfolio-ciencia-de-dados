# MIG-01.5 — Reprodução da exploração histórica

Auditoria estática N2 de 15/12/2026. Referência [7b7f3bb](https://github.com/quattrovertical-cyber/portfolio-ciencia-de-dados/tree/7b7f3bb0d5c9fa3673f2e419e9b10e7c156665e3/projeto_statistical_candles/testes_e_validacoes). A comparação com o clone c9d33e5 afetou exclusivamente três documentos de governança. Os 37 arquivos Python da árvore local coincidiram com os blobs Git. Nenhum executor foi importado ou executado. [Plano](MIG_01.md) · [Política](PORTFOLIO.md).

**Decisão proposta para o mapa:** preservar os 37 códigos versionados e isolados. Há implementações dos métodos, validações, controles de execução e uma variante com atribuição ainda aberta. Nenhum descarte técnico foi demonstrado seguro. Os 2.688 arquivos de dados históricos seguem destinados ao acervo local após documentação suficiente e aceite. A busca literal pelos nomes dos módulos históricos no código Python vigente não encontrou referência direta. Isso não exclui chamadas dinâmicas ou dependências de dados.

## Matriz de reprodução

As letras de fonte indicam os documentos [F — Fundação](../experiments/exploratory/documentation/FOUNDATION.md), [N — Nulos](../experiments/exploratory/documentation/NULL_MODELS.md), [B — Fronteiras](../experiments/exploratory/documentation/BOUNDARY_AUDIT.md) e [I — Reprodução](../experiments/exploratory/documentation/INDEPENDENT_REPRODUCTION.md). Os números abaixo remetem ao catálogo. A ordem é um roteiro para reconstrução futura em ambiente isolado, sem autorização de execução. Cada linha herda as dependências dos módulos indicados.

| Grupo e evidência | Fonte | Código | Entrada e ordem de verificação | Limite |
|---|---|---|---|---|
| D · construção e consistência | F §§6,11 | 32–37 | Verificar janelas e índices (37,36), depois os quatro conjuntos de features (32–35) por escala. Usar M1 processada em 34 e 36 | Verificações de componentes. Associar cada resultado ao respectivo registro antes de alegar execução |
| F · 483.575 janelas integradas. Amplitude e dispersão próximas à raiz do tamanho da janela, queda da eficiência | F §§11–13 | 30,5,1 | Reconstruir a integração com o construtor vigente, conferir multiscale_features.parquet, produzir descritiva e verificar escalonamento | Dependência entre janelas e efeitos de construção, sem prova de fractalidade |
| V · verificações auxiliares e variante | N §§14.3–5 e F como contexto | 2,4,27 | Conferir CSVs de alternância e consistência contra a base integrada e M1. Para 27 conferir índices, réplicas e comparações próprias | Não atribuir os achados A/B a 27 sem demonstrar proveniência. A simples existência dos quatro CSVs não prova versão geradora |
| N · contraste com embaralhamento global | N §§14.1–2 | 29 | M1, índices e base integrada. Conferir domínio comum e réplicas globais | Percentis empíricos e sobreposição |
| AB · efeitos de permutar sinais e magnitudes | N §§14.3–6 | 28 | M1, índices e base integrada. Conferir invariantes e saídas conditional_shuffle | Preservar correção da alternância e distinguir variante 27 |
| C · eficiência original abaixo do nulo em M15–M120 até com blocos de 120 | N §§14.8–10 | 26 | M1, índices e integração. Localizar block_shuffle_replicates.csv antes de B | Fronteiras artificiais e dependência intrabloco |
| B · cobertura e oito métricas | B §14.12.1–11 | 3 | Entradas de C e CSV de réplicas. Conferir cobertura e métricas por grupo | SC-009 sem log/comando integral e verificação histórica completa das junções. SC-010 sem interpretação histórica integral recuperada |
| G · preparação, medições, falhas e retomada | I §§14.12.16–19 | 6–9,12–13,17,22–25 e módulos de R | Conferir CP-030, ambiente Windows e identidades. Separar testes sintéticos, benchmark, reentrada, validação do candidato e liberação | O candidato 12 é necessário para 23. Sucesso de fixture não demonstra sucesso produtivo |
| R · SC013_PROD_001, 100 lotes e 1.000 réplicas, consolidação aceita | I §§14.12.12–15,20–21 | 31,10–11,14–16,18–21 e dependências G | Conferir 11 identidades, critérios CP-034, autorização, registro de lotes, resumos e marcador final. Preservar ordem e RNG | Reprodução delimitada, sem inferência causal ou preditiva. SC-014 continua fora da execução autorizada |

## Catálogo e interfaces

Caminhos relativos a experiments/exploratory/src/. Todos ficam no GitHub por ora. Entrada indica guarda de execução principal. Direto indica processamento ao importar. Módulos devem ser examinados através dos consumidores. Os imports diretos externos à biblioteca padrão aparecem pelo nome ou pelo número do arquivo local. A leitura de Parquet via pandas também exige um mecanismo compatível. A coluna Citação identifica menção literal do nome do arquivo nos quatro documentos, sem presumir execução. Prefixos de blob referem-se à revisão fixada acima.

| ID | Arquivo | Grupo | Função | Interface | Imports diretos | Citação | Blob |
|---:|---|---|---|---|---|---|---|
| 1 | `analysis/analyze_multiscale_scaling.py` | F | Escalonamento das métricas por tamanho de janela | entrada | numpy, pandas | F | `fd980bef81a9` |
| 2 | `analysis/audit_alternation_rate.py` | V | Auditoria de limites e invariância da taxa de alternância. Executa no nível do módulo, inclusive ao importar | direto | numpy, pandas | — | `0b44b59733ca` |
| 3 | `analysis/audit_block_boundary_contamination.py` | B | Auditoria das fronteiras e reconstrução de réplicas em blocos | entrada | numpy, pandas | B | `1141a7483a44` |
| 4 | `analysis/audit_trajectory_consistency.py` | V | Recálculo de trajetória e sequências a partir dos fechamentos | entrada | numpy, pandas | — | `7d310e65c7dd` |
| 5 | `analysis/compute_multiscale_descriptive.py` | F | Descritiva multiescala | entrada | numpy, pandas | F | `058a38550535` |
| 6 | `analysis/sc013_audit_benchmark.py` | G | Auditoria do benchmark congelado | entrada | numpy, pandas, 8, 10, 15, 18, 19 | I | `80a8e9894899` |
| 7 | `analysis/sc013_benchmark.py` | G | Benchmark de G0 e controle de threads internas | entrada | numpy, pandas, pyarrow, 8, 9, 10, 15, 18, 19, threadpoolctl | I | `20c0451024ba` |
| 8 | `analysis/sc013_benchmark_inputs.py` | G | Preparação de lotes, ambiente, lock e identidades de código | módulo | numpy, pandas, 15, 18, 31 | I | `a7e536adab58` |
| 9 | `analysis/sc013_benchmark_resources.py` | G | Medições de recursos via API Windows | módulo | stdlib | I | `06ebe3790fe1` |
| 10 | `analysis/sc013_compare.py` | R | Comparador de resumos sem arredondamento CP-034 | módulo | numpy, pandas | I | `328e1a8d3f62` |
| 11 | `analysis/sc013_consolidate.py` | R | Consolidação do registro completo de lotes | módulo | numpy, pandas, 10, 15, 18, 19 | I | `d116a809cea5` |
| 12 | `analysis/sc013_driver.py` | G | Coordenador candidato, apenas validação. Chamado por subprocesso em 23 | entrada | 6, 7, 8, 13, 15, 19 | I | `dfb1c17f48ce` |
| 13 | `analysis/sc013_driver_gate.py` | G | Controle do coordenador candidato, usado em 12 | módulo | 19 | I | `c7866a97303c` |
| 14 | `analysis/sc013_final_driver.py` | R | Coordenador final, autorização e retomada | entrada | 6, 7, 8, 9, 11, 15, 17, 18, 19, 20, 21 | I | `4fe8d64914f9` |
| 15 | `analysis/sc013_integration.py` | R | Integração determinística e resumos de réplicas | módulo | numpy, pandas, 10, 16, 18 | I | `07986b5620ea` |
| 16 | `analysis/sc013_metrics.py` | R | Métricas independentes de janelas e pares | módulo | numpy | I | `9f8f7ac02e70` |
| 17 | `analysis/sc013_parallel_resume.py` | G | Teste de interrupção e retomada paralela | entrada | pandas, 6, 7, 8, 15, 18, 19 | I | `a0fbf7f9bdea` |
| 18 | `analysis/sc013_permutation.py` | R | Permutações independentes e geradores | módulo | numpy | I | `d6124d1b36d2` |
| 19 | `analysis/sc013_persistence.py` | R | Persistência de unidades, hashes e estados | módulo | 15, 18 | I | `7ac60baed6a5` |
| 20 | `analysis/sc013_production_ledger.py` | R | Registro de produção e controle de confirmação | módulo | 15, 18, 19, 21 | I | `7c20798115ae` |
| 21 | `analysis/sc013_release_anchor.py` | R | Hash de referência da autorização histórica | módulo | stdlib | I | `9126e6c5afa3` |
| 22 | `analysis/sc013_synthetic_tests.py` | G | Testes sintéticos do núcleo | entrada | numpy, pandas, 10, 15, 16, 18, 19 | I | `520760dfb2c0` |
| 23 | `analysis/sc013_validate_driver.py` | G | Validação do coordenador candidato por subprocesso | entrada | 6, 7, 8, 15, 17, 18, 19 | I | `87fca5fa2a9c` |
| 24 | `analysis/sc013_validate_ledger.py` | G | Validação do registro e consolidação em fixture | entrada | pandas, 6, 7, 8, 9, 10, 11, 15, 18, 19, 20, 22 | I | `266d5aac2030` |
| 25 | `analysis/sc013_validate_release.py` | G | Validação dirigida da liberação | entrada | 6, 8, 14, 18, 19, 20, 24 | I | `64dfcaec8f7e` |
| 26 | `analysis/test_block_shuffle_null_model.py` | C | Nulo C, permutação em blocos de incrementos | entrada | numpy, pandas | N | `1494aa15c860` |
| 27 | `analysis/test_component_shuffle.py` | V | Variante de permutação de sinais e magnitudes, saídas trajectory_component_shuffle_* | entrada | numpy, pandas | — | `f2aab79b66be` |
| 28 | `analysis/test_conditional_shuffle_null_models.py` | AB | Modelos A/B, saídas conditional_shuffle_* | entrada | numpy, pandas | N | `f759320e3529` |
| 29 | `analysis/test_shuffle_null_model.py` | N | Nulo global, saídas trajectory_shuffle_* | entrada | numpy, pandas | N | `ff2778ad69a9` |
| 30 | `analysis/validate_multiscale_dataset.py` | F | Validação da integração multiescala | entrada | numpy, pandas | F | `7b9ba379a454` |
| 31 | `analysis/validate_sc013_inputs.py` | R | Verificação de entradas e identidades CP-030 | entrada | numpy, pandas | I | `15fab0432a64` |
| 32 | `dataset/validate_amplitude.py` | D | Consistência das features de amplitude | entrada | numpy, pandas | — | `ca9b6461609e` |
| 33 | `dataset/validate_distribution.py` | D | Consistência das features de distribuição | entrada | numpy, pandas | — | `cf26d8de4fd1` |
| 34 | `dataset/validate_dynamics.py` | D | Validação de dinâmica com base M1 | entrada | numpy, pandas | — | `515be8a1ca91` |
| 35 | `dataset/validate_trajectory.py` | D | Consistência das features de trajetória | entrada | numpy, pandas | — | `4075c2c44937` |
| 36 | `dataset/validate_window_index.py` | D | Validação dos índices de janela contra M1 | entrada | numpy, pandas | — | `3773df93dbc5` |
| 37 | `dataset/validate_windows.py` | D | Validação das janelas materializadas | entrada | pandas | — | `570f7c6ebd8f` |

Convenção histórica de invocação para entradas simples em uma cópia reconstruída e isolada — `python src/<subpasta>/<arquivo>.py` na raiz histórica de statistical_candles. É uma interface inferida pela inspeção, sem validação de execução. Não rodar na árvore atual. O candidato 12 e o coordenador 14 recebem `--mode`, `--run-id` e `--limit`. O final também aceita `--approval` e modo de solicitação de autorização. O hash do JSON histórico SC013_PROD_001.authorization.json confere com a âncora 21. Não reutilizar essa autorização em nova execução. Os vínculos incluem arquivos referenciados por nome para verificação de hashes (7,8,14,22,24,25), além dos imports.

## Pendências registradas em 01.5 (histórico)

Tratamento em 01.6 — [Conclusões e limites da exploração](../experiments/exploratory/SCIENTIFIC_CONCLUSIONS.md) e [guia de reprodução](../experiments/exploratory/REPRODUCTION.md). Links corrigidos nos quatro documentos. Lacunas de proveniência permanecem explícitas. Revalidar localizadores no mapa.

1. Os 11 blobs do manifesto de 31 conferem com HEAD. A raiz histórica esperada está dividida. No pipeline principal statistical_candles/ estão data/processed/m1.parquet, os cinco índices M5/M15/M30/M60/M120 em data/processed/window_index/ e data/analysis/multiscale_features.parquet. No legado estão os três CSVs em data/analysis/null_models/ (block_shuffle_replicates, block_boundary_contamination_coverage e block_boundary_contamination_metrics) e src/analysis/audit_block_boundary_contamination.py. Documentar a reconstrução em árvore separada, sem misturar com a série ampliada PRED-05. Para D incluir também data/processed/windows/ e data/features/ do principal.
2. O módulo 8 resolve uv.lock e .venv via ROOT.parents[1]. A partir da raiz arquivada isso aponta para projeto_statistical_candles/, enquanto os recursos estão na raiz do portfólio. O SHA-256 do uv.lock na raiz confere com LOCK_SHA256 do módulo 8. Reconstruir a hierarquia original e conferir a versão congelada do lock antes de qualquer teste autorizado. Preservar módulos vizinhos, hashes, identificadores e controles históricos.
3. Dos 59 links Markdown relativos simples examinados nos quatro documentos, dez não resolvem no clone. Em todos corrigir PROJECT_STATE e PROJECT_INDEX para ../../GOVERNANCE/. Em I corrigir também CHECKPOINTS/INDEX.md sob essa raiz. Em F apontar o construtor para ../../statistical_candles/src/analysis/build_multiscale_dataset.py. Revisar novamente após o mapa. Não houve validação de URLs externas ou âncoras.
4. Nove arquivos sem citação nominal nesses documentos (2,4,27,32–37). Vincular resultados e comandos às versões recuperáveis e manter lacunas explícitas. Registrar evidências compactas antes da retirada dos dados. Rever menções históricas a próximas etapas sem reabrir a exploração. Alteração física e desversionamento dependem de 01.8.

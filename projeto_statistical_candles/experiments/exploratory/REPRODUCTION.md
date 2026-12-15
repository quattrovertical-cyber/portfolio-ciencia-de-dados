# Guia de reprodução da etapa exploratória

Revisão documental MIG-01.6. [Conclusões](SCIENTIFIC_CONCLUSIONS.md) · [Catálogo por ID](../GOVERNANCE/MIG_01_LEGACY.md) · [Protocolo](../AGENTS.md)

## Escolher o nível de reprodução

- **Revisão pela web.** Ler as conclusões e seguir os quatro relatórios em EXPERIMENTS. Usar o catálogo para localizar o código, conferir a versão e distinguir validações auxiliares das séries usadas nas conclusões.
- **Reprodução histórica exata.** Requer a fonte original, dependências e versões correspondentes ao estágio, ambiente compatível e confronto com as identidades aceitas. A referência de estrutura é o [snapshot anterior ao arquivamento](https://github.com/quattrovertical-cyber/portfolio-ciencia-de-dados/tree/b897204801d259d3d16cac4473513c81dd5d4b9a/projeto_statistical_candles). Os 2.725 blobs de código e dados sob testes_e_validacoes/statistical_candles/ coincidem com os caminhos equivalentes desse snapshot. Também coincidem a fonte inicial, os dois pyproject.toml, uv.lock e o JSON de autorização. Isso demonstra preservação de versões, sem garantir a execução a partir de um clone novo.
- **Repetição metodológica.** Uma nova exportação pode divergir por fornecedor, calendário, fuso, correções ou histórico disponível. Identificar a nova base, calcular seus hashes e publicar diferenças separadamente. Não substituir referências congeladas ou relaxar verificações para obter PASS.

## Fonte e ambiente

A fonte inicial é a exportação MT5 do US500 em M1, 02/09 a 11/12/2026, 100.000 barras. Para obter uma base equivalente, exportar barras de um minuto do mesmo instrumento e período, conservar o horário original do servidor e documentar fornecedor, fuso e convenção de timestamp. Não assumir UTC sem confirmação. Conservar o texto bruto tabulado, com cabeçalho DATE, TIME, OPEN, HIGH, LOW, CLOSE, TICKVOL, VOL e SPREAD entre sinais de menor e maior. Não publicar dados sem permissão de redistribuição. O acesso futuro ao mesmo histórico não é garantido.

Entrada relativa ao diretório statistical_candles/ original — `data/raw/US500_M1.csv`. SHA-256 dos bytes locais com CRLF em c9d33e5 — `d5471139900e6786a5aa0416ef1580537f09bda095a2b90057093a7848894652`. Distinguir conversão de finais de linha de mudança de observações. Não usar a base ampliada de 2019–2026. Ver [metodologia](../METHODOLOGY.md) e [fundação](EXPERIMENTS/FOUNDATION.md) sobre segmentos e suporte.

Para a versão SC-013, o módulo sc013_benchmark_inputs.py exige Windows 11 AMD64, Python 3.13.18, NumPy 2.5.5, pandas 3.1.2 e PyArrow 26.0.1. O uv.lock da raiz do portfólio deve ter SHA-256 `1cd5064383180178e680d2fee0eca32587a18b842c42f1749534082199f7c9e6`. A referência `ROOT.parents[1]` deve alcançar essa raiz e sua .venv. O endereço relativo mudou com o arquivamento.

## Roteiro para ambiente isolado

Instruções condicionadas à autorização do experimento. Nenhum comando abaixo foi executado nesta revisão. Usar uma cópia isolada da revisão b897204, preservando o acervo aceito em separado. Manter o layout portfólio → projeto_statistical_candles → statistical_candles. Na raiz do portfólio preparar o ambiente com `uv sync --locked --all-packages` e verificar versões. No diretório statistical_candles dessa cópia, a forma histórica de chamada é `python src/<pasta>/<arquivo>.py` com o Python da .venv da raiz. Conferir saídas preexistentes antes de qualquer escrita. Para geração, usar uma árvore de trabalho isolada com somente as entradas necessárias e destinos novos. Para inspeção de versões, manter as referências originais intactas.

| Ordem | Código relativo a src/ | Verificação antes de seguir |
|---|---|---|
| 1 | ingestion/load_data.py | Fonte tabulada, cronologia, lacunas e data/processed/m1.parquet |
| 2 | features/multiscale_windows.py e features/build_window_index.py | Janelas e índices M5, M15, M30, M60 e M120, sem atravessar segmentos. Validadores 37 e 36 |
| 3 | features/compute_distribution.py, compute_amplitude.py, compute_trajectory.py e compute_dynamics.py na mesma pasta | Validadores 33, 32, 35 e 34. Conferir chaves por escala antes de integrar |
| 4 | analysis/build_multiscale_dataset.py e IDs 30, 5, 1 | Conferir 483.575 × 58 em data/analysis/multiscale_features.parquet. Separar os 91.313 inícios comuns |
| 5 | analysis/ com IDs 4, 2, 29, 28, 26 e 3 | Conferir trajetória, alternância, nulos global, A/B e C e fronteiras. Preservar saídas distintas de 27 |
| 6 | analysis/validate_sc013_inputs.py e módulos G/R do catálogo | Conferir manifesto CP-030 de 11 entradas, critérios CP-034, código, ambiente e IDs. Parar em divergência |

O catálogo discrimina as sete entradas do núcleo e quatro do legado. Para auditar séries antigas, preferir os arquivos aceitos. Saídas regeneradas exigem nova validação. A sequência de SC-013 está em [§§14.12.12–21](EXPERIMENTS/INDEPENDENT_REPRODUCTION.md). O coordenador candidato serve à validação. O final exige controles de liberação. Não reutilizar SC013_PROD_001 ou sua autorização. Este guia não libera produção.

## Rastreabilidade dos nove scripts sem menção nominal anterior

Os links de código abaixo apontam para o arquivo histórico. Os commits abreviados identificam a primeira inclusão encontrada com git log --follow. Uma inclusão conjunta vincula versões, mas sozinha não comprova a execução.

| ID e código | Origem | Entrada, validação e alcance da evidência |
|---|---|---|
| 37 [validate_windows.py](statistical_candles/src/dataset/validate_windows.py) | 0a0af71 | Janelas por escala, colunas obrigatórias, ausências e duplicatas |
| 36 [validate_window_index.py](statistical_candles/src/dataset/validate_window_index.py) | b06298e | Índices por escala, limites contra M1 e IDs duplicados |
| 33 [validate_distribution.py](statistical_candles/src/dataset/validate_distribution.py) | 2b24595 | Distribuição e índices, correspondência das linhas, chaves e escala |
| 32 [validate_amplitude.py](statistical_candles/src/dataset/validate_amplitude.py) | 2b24595 | Amplitude e índices, limites e tolerância implementada |
| 35 [validate_trajectory.py](statistical_candles/src/dataset/validate_trajectory.py) | 2b24595 | Trajetória e índices, unicidade, ordenação e escala |
| 34 [validate_dynamics.py](statistical_candles/src/dataset/validate_dynamics.py) | 27f2bab | Dinâmica, índices e M1, confronto por proximidade numérica |
| 2 [audit_alternation_rate.py](statistical_candles/src/analysis/audit_alternation_rate.py) | f152976 | Base integrada. O arquivo executa ao importar. CSV com cinco escalas, duas janelas inválidas em M5, zero erros de invariância ou limites |
| 4 [audit_trajectory_consistency.py](statistical_candles/src/analysis/audit_trajectory_consistency.py) | 6e5dc96 | M1 e integração. CSV com 85 registros de controle e soma de mismatch_count igual a zero |
| 27 [test_component_shuffle.py](statistical_candles/src/analysis/test_component_shuffle.py) | 51121fb | Permutações de sinais e magnitudes, semente 20261214, 100 simulações por experimento. 8.000 linhas de réplicas e 160 comparações |

Para 32–37 as descrições refletem o código. Não foi comprovado um log primário individual de aprovação para cada validador. Para 2, 4 e 27, os CSVs e os scripts correspondentes entraram juntos nos respectivos commits. Os resumos acima vêm da leitura dos CSVs existentes, sem recálculo do experimento.

Arquivos de referência sob [data/analysis na revisão auditada](https://github.com/quattrovertical-cyber/portfolio-ciencia-de-dados/tree/7b7f3bb0d5c9fa3673f2e419e9b10e7c156665e3/projeto_statistical_candles/testes_e_validacoes/statistical_candles/data/analysis) — audits/alternation_rate_audit.csv, audits/trajectory_consistency_audit.csv e null_models/trajectory_component_shuffle_{replicates,comparison}.csv. Para os resultados oficiais de [A/B, §14.3](EXPERIMENTS/NULL_MODELS.md), usar o ID 28, conditional_shuffle_{replicates,comparison}.csv e 200 simulações por modelo. A coincidência da semente não torna equivalentes as duas versões. Não incorporar a variante 27 aos resultados corrigidos de alternância por inferência.

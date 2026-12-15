# Testes e validações — arquivo histórico

[Conclusões e limites da exploração](SCIENTIFIC_CONCLUSIONS.md) e [guia de reprodução](REPRODUCTION.md) — MIG-01.6. Para a continuidade atual, consultar o [cursor](../../GOVERNANCE/PROJECT_STATE.md).

**Política aprovada em 2026-12-15 (migração em andamento):** código, documentação e relatórios compactos por etapa/run_id permanecem versionados; todos os artefatos computacionais integrais têm base oficial local em `statistical_candles/artifacts/`. Extratores versionados em `statistical_candles/src/extract/` produzirão relatórios em `statistical_candles/reports/` (operacional inclusive falhas e retomadas, resultados e proveniência, síntese científica). Ver [AGENTS.md](../../AGENTS.md) e cursor. Caminhos de dados históricos neste documento referem-se à estrutura anterior; mapa físico v1 aplicado, não executar comandos históricos nem presumir disponibilidade remota. Critérios científicos inalterados.

Esta pasta reúne a etapa exploratória encerrada, incluindo estatística descritiva, escalonamento, modelos nulos, auditorias de dados e fronteiras, testes sintéticos, benchmarks e reprodução independente SC-013. Não é dependência de execução do pipeline preditivo.

Movimentação autorizada em 2026-12-13, commit a8de174bd8216aedab8d6f794478681354296175. Foram movidos 2729 arquivos, todos com o mesmo blob Git; inventários antes/depois não truncados, 2785 arquivos no projeto em ambos, nenhuma perda ou alteração de conteúdo nessa movimentação. Os dados brutos/processados, features, dataset integrado e executores de ingestão/extração/integração reutilizáveis permanecem no diretório principal statistical_candles/.

Os arquivos históricos foram preservados byte a byte. Seus caminhos relativos, comandos e referências internas podem apontar para a estrutura anterior; não são instruções vigentes e não devem ser executados diretamente nesta estrutura arquivada. Para reprodução histórica, consultar o snapshot anterior à movimentação (b897204801d259d3d16cac4473513c81dd5d4b9a), incluindo ambiente e caminhos originais. Não foi realizado novo teste de execução após a movimentação, nem reaberta a exploração. O índice do projeto e cursor vigentes na raiz são os localizadores atuais.

- documentation/: relatórios científicos históricos.
- src/analysis/: executores de exploração, auditoria e reprodução.
- src/dataset/: validadores históricos.
- Acervo local em statistical_candles/artifacts/exploratory/analysis/ (consultar o mapa também para _p/): resultados, testes, logs, evidências e consolidações históricas.

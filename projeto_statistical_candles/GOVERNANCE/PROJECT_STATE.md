# Statistical Candles — estado operacional

## CURSOR CANÔNICO — leitura inicial obrigatória
- CP-038 e histórico anterior preservados. SC-013.G0 ACEITO e SC-013 CONCLUÍDA em 2026-12-13, com aceite científico no escopo CP-034 e aprovação do pesquisador. Execução SC013_PROD_001: 100/100 lotes, 1000 réplicas, consolidação PASS, 6000 linhas de cobertura, 80000 de métricas e 80000 contagens pareadas adicionais. Relatório final §14.12.21, blob 49dfb739e5427bfb9b68cbd44f18199e4ee2c81e; sessão final eac6cc0045f95426db43f3ab074889564832f918, consolidação d93c565e0b162229e97f20f3c6868a275d2c5bd7, árvore de produção a337c4ddf73629a39d1d6ebee15334cc60d5665d, árvore de consolidação 6be75c7f87cd5dafdf1d77fc8cd81e35abe2c6a9. Estado RNG final 8bcb9f293aa5918e14123f0f563508e3d2f7c416631fe5b617d8769057c698e8, marcador L100 blob 36bd1533a87688e9e18e492cb8ca515f5b9147cc. Evidência negativa L01 preservada. Verificação remota por inventário e relatórios, não recálculo integral de hashes/comparações. Nenhuma repetição de produção necessária.
- Ambiente uv Windows 11 AMD64, CPython 3.13.18, NumPy 2.5.5, pandas 3.1.2, PyArrow 26.0.1, lock congelado, CP-030, PCG64 seed 20261215, configuração 4 workers/batch 2048, critérios CP-034 preservados. Sessão principal 588,52 s, pico RSS agregado 744,68 MiB, consolidação 11,65 s. Autorização histórica delimitada SC013_PROD_001 permanece preservada; não reutilizar para iniciar nova execução. Proporcionalidade §§14.12.17–18: não ampliar infraestrutura sem lacuna material.
- PAUSA EXPRESSAMENTE DETERMINADA PELO PESQUISADOR: SC-014 NÃO INICIADA, aguarda autorização explícita. Nenhuma unidade científica ativa. Não iniciar análise, especificação, implementação ou execução SC-014 por instrução genérica de retomada. Próxima ação: aguardar decisão do pesquisador; após autorização explícita, recuperar contexto e especificar análise de sensibilidade de cobertura, seleção, grupos vazios e dependência, conforme backlog e fontes. SC-015/016/017 permanecem dependentes.
- SC-001–008 e SC-011/012/013 concluídas; SC-009/010 registradas (lacunas CP-004/006 e contagem pareada histórica CP-022). Janelas sobrepostas dependentes, percentis não são p-valores, grupos diagnósticos. Reprodução de resumos não prova identidade de todas as fronteiras históricas; não inferir causalidade, fractalidade, memória ou previsão. ML não autorizado.
- TCC único | pausa pré-SC-014 | N2: origem SC-012/013, reprodução da auditoria de fronteiras do modelo C, próxima questão de sensibilidade somente após autorização. Fontes: EXPERIMENTS/INDEPENDENT_REPRODUCTION.md §§14.12.12–21 (blob 49dfb739e5427bfb9b68cbd44f18199e4ee2c81e), GOVERNANCE/SCIENTIFIC_CONTEXT.md (blob d22022ab39a4492b25488f32fcbcce4153d39783), GOVERNANCE/CHECKPOINTS/INDEX.md (blob 66cd7705cc6b1f3f6a9ad6192373fc335e923364), GOVERNANCE/PROJECT_INDEX.md (blob e4b63e441fe0093b0e5032710dbea7d0c48fc113). Condição de avanço: autorização expressa do pesquisador, recuperação contextual suficiente e critérios científicos especificados antes de execução. Revisão documental direcionada concluída; README, síntese e índices verificados na main, metodologia/AGENTS preservados. Não se alega auditoria exaustiva de links nem teste de retomada independente.
## FIM DO CURSOR CANÔNICO

## Backlog vigente
SC-001–008 CONCLUÍDAS; SC-009/010 REGISTRADAS; SC-011/012/013 CONCLUÍDAS.
- SC-014 (dep. SC-013): sensibilidade de cobertura, seleção, grupos vazios e dependência. NÃO INICIADA — aguarda autorização expressa.
- SC-015 (dep. SC-014): decidir necessidade e critérios de nulo alternativo.
- SC-016 (dep. SC-015): alternativa somente se autorizada; senão NÃO APLICÁVEL.
- SC-017 (dep. SC-015/016): consistência documental incremental e próximo marco.

## Localizadores e ressalvas
- [Índice de checkpoints](CHECKPOINTS/INDEX.md): histórico preservado, HC-001/002 e conclusão SC-013.
- [Relatório de reprodução](../EXPERIMENTS/INDEPENDENT_REPRODUCTION.md) §§14.12.12–21: critérios, evidências, decisões, limitações e aceite.
- [Síntese científica](SCIENTIFIC_CONTEXT.md) e [índice do projeto](PROJECT_INDEX.md): navegação; estado vigente exclusivamente neste cursor.
- Ressalvas históricas de HC-001/002 e verificações direcionadas permanecem nos registros versionados; nenhuma nova auditoria exaustiva, execução científica ou alteração de metodologia neste fechamento.

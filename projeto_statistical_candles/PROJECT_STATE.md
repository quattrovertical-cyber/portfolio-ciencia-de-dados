# Statistical Candles — estado operacional

## CURSOR CANÔNICO — leitura inicial obrigatória
- CP-038 congelado (commit 636626046d9743cdab6fcc3ccc77e912830b9451). HC-001 EM EXECUÇÃO; DOCUMENTAÇÃO PENDENTE até aceite. Única unidade operacional: HC-001.5 PENDENTE — verificadores essenciais (testes positivos/negativos). Depois HC-001.6 teste independente e aceite.
- SC-013.G0 PENDENTE, suspensa até aceite HC. Antes de qualquer réplica validar ambiente, oito entradas CP-030, código independente, testes sintéticos, equivalência e benchmark conforme CP-032/034/035a/036/038 e EXPERIMENTS/INDEPENDENT_REPRODUCTION.md §§14.12.12–15. Ambiente alvo não validado; L01–L50: 0/50 confirmados.
- Referências CP-030 (relativas a statistical_candles/): data/analysis/null_models/block_boundary_contamination_coverage.csv blob 8170d976e9e444325d9bb9729e7e31ff1c7508f0; block_boundary_contamination_metrics.csv blob 79cc9787f207d5ae1d56a34a5ac393289b58b8d5; src/analysis/audit_block_boundary_contamination.py blob 1141a7483a44f87b0f66392ee0dbef08994542b1.
- SC-011 concluída (6/6; .6 8/8); SC-012 especificada (4/4), não executada. SC-009/010 REGISTRADAS: lacunas CP-004/006, contagem pareada de alternância ausente CP-022. Recuperação não equivale a reprodução. Janelas dependentes, percentis não são p-valores, grupos diagnósticos; median_difference é mediana das diferenças. Não inferir causalidade, fractalidade, memória ou previsão; não iniciar ML.
- Fontes: PROJECT_INDEX.md, SCIENTIFIC_CONTEXT.md, CHECKPOINTS/INDEX.md. Arquivo histórico imutável blob 085e286e308306f0c2e19840dd79e22cca4a82a4. Bloquear divergências e seguir AGENTS.md.
- TCC ativo | HC-001.5 | N1 (operação de governança): origem HC-001 — reduzir contexto sem perda científica; verificar integridade, referências, cursor único e continuidade contextual. Fontes obrigatórias: AGENTS.md (seção Continuidade contextual), PROJECT_INDEX.md, CHECKPOINTS/INDEX.md, registro HC abaixo e estado pré-migração no commit 3f2f273752fc602e4df897dd8cdd38283ca970bd apenas se necessário à comparação; protocolo científico permanece congelado. Revisão retrospectiva: dependências e finalidade conferidas no estado atual; N2/N3 se surgir lacuna científica, contradição ou alteração metodológica. Aceite: verificadores mínimos com testes positivos/negativos, incluindo ticket ausente/incoerente e fonte obrigatória inválida; não confundir validação estrutural com compreensão. Sem execução científica.
## FIM DO CURSOR CANÔNICO

## Backlog vigente
SC-001–008 CONCLUÍDAS; SC-009/010 REGISTRADAS; SC-011/012 CONCLUÍDAS. Dependências e aceites integrais anteriores preservados no Git (estado commit 1071b1c8dd9d204b248bc48e73bc71975549106b) e checkpoints. Pendentes:
- SC-013 (dep. SC-012): reprodução independente, G0 antes de L01; zero discrepâncias inexplicadas; protocolo citado no cursor.
- SC-014 (dep. SC-013): sensibilidade de cobertura, seleção, grupos vazios, dependência e robustez dos contrastes.
- SC-015 (dep. SC-014): decidir e justificar necessidade de nulo alternativo, propriedades e critérios.
- SC-016 (dep. SC-015): implementar/validar alternativa somente se autorizada; senão NÃO APLICÁVEL.
- SC-017 (dep. SC-015/016): consistência documental incremental e próximo marco.

## HC-001 — registro vigente
- .1–.4 CONCLUÍDAS; .4a.1/.2 CONCLUÍDAS: classificação e migração atômica 1071b1c8dd9d204b248bc48e73bc71975549106b; cinco documentos científicos verificados por comparação literal após normalização de links/cabeçalhos. README original íntegro no commit c7df9020b2c0e4225cf81d89d7b48a79df5d7e70; README 91538 → 1429 bytes; índice 2724 → 1411 bytes. Dados/código inalterados.
- .4a.3 CONCLUÍDA: compactação atômica 138d7215603448d557e50ba803b2f25d3d28f637; releitura confirmou consistência do cursor, governança e blobs dos documentos científicos, índice e árvore de dados/código. Verificação exaustiva de links integra HC-001.5. Histórico HC anterior preservado no Git (commit 3f2f273752fc602e4df897dd8cdd38283ca970bd); não acumular detalhes aqui. .5/.6 PENDENTES. Medir contexto efetivo, consultas e qualidade da retomada no aceite, sem presumir economia de tokens. Teste independente ainda não executado. TCC e revisão retrospectiva N1/N2/N3 autorizados e incorporados sem nova unidade; .5 valida estrutura e .6 valida recuperação intelectual, gatilhos de ampliação, omissões e custo contextual.

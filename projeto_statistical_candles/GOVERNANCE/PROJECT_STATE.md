# Statistical Candles — estado operacional

## CURSOR CANÔNICO — leitura inicial obrigatória
- CP-038 congelado (commit 636626046d9743cdab6fcc3ccc77e912830b9451). HC-001 CONCLUÍDA COM RESSALVAS, aceite de 2026-12-13. Única unidade operacional: SC-013.G0 EM EXECUÇÃO — integração determinística e planejamento de lotes publicados e documentados, testes pendentes; próxima unidade: coordenador de persistência e retomada.
- Ambiente principal uv Windows 11 AMD64, CPython 3.13.18, NumPy 2.5.5, pandas 3.1.2, PyArrow 26.0.1; lock e preflight PASS local persistido, PCG64 relatado. CP-030: 7 blobs exatos, 4 textos CRLF→LF; 91.313 inícios comuns, 99.927 incrementos válidos. Módulos de permutação, métricas, comparador e integração publicados, não testados funcionalmente. Evidências e blobs em §14.12.16 do relatório.
- Produção bloqueada; L01–L50 0/50. RNG único PCG64 seed 20261215, ordem congelada. Comparação por chaves, inteiros/máscaras exatos, reais 1e-9 + 1e-12×|referência|; fechamento interno 1e-12. Pendentes coordenador de persistência, sintéticos, equivalência e benchmark.
- SC-011 concluída; SC-012 concluída como especificação. SC-009/010 REGISTRADAS: lacunas CP-004/006 e contagem pareada histórica ausente CP-022. Recuperação não é reprodução; janelas dependentes, percentis não são p-valores, grupos diagnósticos. Não inferir causalidade, fractalidade, memória ou previsão; ML não autorizado.
- TCC ativo | SC-013.G0 | N2: origem SC-012/CP-030–038, reprodução independente da auditoria de fronteiras do modelo C. Fontes obrigatórias: EXPERIMENTS/INDEPENDENT_REPRODUCTION.md §§14.12.12–16 (blob 81018a0ebdade402479adfb6a18d911c56c859c6), GOVERNANCE/SCIENTIFIC_CONTEXT.md, GOVERNANCE/CHECKPOINTS/INDEX.md (CP-030/032/034/035a/036/038 e histórico recente). Revisão retrospectiva: preservar realização RNG, máscaras e lacunas; preflight não confirma contrastes. Próxima ação: implementar coordenador de persistência e retomada, sem produção; integração e planejamento publicados (§14.12.16). Aceite: cadeia de estados RNG e ordens verificáveis, tentativas e diagnósticos duráveis, bloqueio de concorrência e confirmação somente após verificação; G0 exige ambiente, entradas, implementação, sintéticos, equivalência e benchmark aprovados, zero discrepâncias inexplicadas.
## FIM DO CURSOR CANÔNICO

## Backlog vigente
SC-001–008 CONCLUÍDAS; SC-009/010 REGISTRADAS; SC-011/012 CONCLUÍDAS.
- SC-013 (dep. SC-012): reprodução independente.
- SC-014 (dep. SC-013): sensibilidade de cobertura, seleção, grupos vazios e dependência.
- SC-015 (dep. SC-014): decidir necessidade e critérios de nulo alternativo.
- SC-016 (dep. SC-015): alternativa somente se autorizada; senão NÃO APLICÁVEL.
- SC-017 (dep. SC-015/016): consistência documental incremental e próximo marco.

## Localizadores e ressalvas
- [Índice de checkpoints](CHECKPOINTS/INDEX.md): arquivo legado imutável e histórico HC-001/SC-013.G0 até commit 2b23db463fac00d42c88171ca3c5084df996ef72, blob f463e1e5bcc89d0f61f2553f20369558a061ffdf. Aceite HC-001 não certifica independência estrita, economia contextual ou CLI local.
- [Relatório de reprodução](../EXPERIMENTS/INDEPENDENT_REPRODUCTION.md) §14.12.16: evidências primárias, decisões e limitações vigentes. Relatos Linux anteriores não comprovados instrumentalmente; não usados como evidência.
- Reconciliação documental autorizada: início bc5d293c5b2bb8af799db4cf4396fca47c5123e7; relatório 0fb938f1fb3cf37725edcd154a62a5ddd1c8390b; síntese ce7e970fe977bcd27a2bd2350fed8b5e3fe9e3e8; índice histórico 6f676929d903f50220c64b1790c112e6269873ae; índice seletivo dd916836909001fd5320c5623b7581a675bcc077. Correção do índice 3b9baba6ffe6d3155e6f297b6107a164bd250da9: separação entre intervalos do Git e arquivo legado. Verificação direcionada: cursor/TCC únicos e coerentes, blob do relatório e dois históricos conferidos, 51 intervalos legados e 6 recentes válidos; diff até c6c23e8 restrito aos cinco documentos, correção posterior apenas no índice. Primeira aferição de verificação: 10 consultas, 138094 bytes de texto documental (incluiu histórico integral para checagem; não custo de retomada normal), mais 4 consultas para corrigir e rever intervalos; bytes da segunda aferição não medidos. CLI validate_context e teste de retomada externa não executados; não alegar validação estrutural exaustiva ou independência. Nenhum dado ou código experimental alterado.

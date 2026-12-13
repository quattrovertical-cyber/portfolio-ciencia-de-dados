# Statistical Candles — estado operacional

## CURSOR CANÔNICO — leitura inicial obrigatória
- Checkpoint científico: CP-038 (congelado); intervenção operacional HC-001 EM EXECUÇÃO; DOCUMENTAÇÃO PENDENTE; SC-012 concluída.
- Cursor científico único: SC-013.G0 PENDENTE — pré-verificação obrigatória de ambiente, entradas, código independente, testes sintéticos, equivalência serial/paralela e benchmark conforme CP-038; nenhuma réplica autorizada antes do gate. SC-012: 4/4. SC-011.6: 8/8; SC-011: 6/6.
- Entradas de referência: statistical_candles/data/analysis/null_models/block_boundary_contamination_metrics.csv (blob 79cc9787f207d5ae1d56a34a5ac393289b58b8d5), block_boundary_contamination_coverage.csv (blob 8170d976e9e444325d9bb9729e7e31ff1c7508f0); script statistical_candles/src/analysis/audit_block_boundary_contamination.py (blob 1141a7483a44f87b0f66392ee0dbef08994542b1). Manifesto de oito entradas diretas fixado em CP-030; conferir blobs antes da execução.
- Aceite SC-012: fixar versões, entradas, ambiente, seed, algoritmo independente, invariantes, tolerâncias justificadas e critérios de comparação antes de executar SC-013.
- Registro científico: EXPERIMENTS/BOUNDARY_AUDIT.md e EXPERIMENTS/INDEPENDENT_REPRODUCTION.md; SC-009/010 REGISTRADAS por lacunas históricas CP-004/006; recuperação delimitada concluída, não reprodução independente. Alternância sem contagem pareada (CP-022).
- Contexto intelectual: grupos limpos/contaminados diagnósticos; janelas sobrepostas dependentes; percentis empíricos não são p-valores; median_difference é mediana das diferenças. Não inferir causalidade, fractalidade, horizonte de memória ou previsão; não iniciar ML.
- Próxima ação: HC-001.4a.3 EM EXECUÇÃO — verificar migração e compactar governança/estado; SC-013.G0 suspensa; lotes L01–L50 não iniciados. Ambiente alvo CP-032 não comprovado; nenhum ajuste silencioso.
- Governança: AGENTS.md; histórico pré-compactação em CHECKPOINTS/LEGACY_CP000_CP038.md; índice CHECKPOINTS/INDEX.md. Atualizar cursor e registro operacional no mesmo commit; bloquear divergências. Teste de retomada documental aprovado após CP-020.


## FIM DO CURSOR CANÔNICO

## Backlog científico vigente (congelado)
| ID | Tarefa | Dependência | Estado | Aceite |
|---|---|---|---|---|
| SC-001 | Ingestão M1 | — | CONCLUÍDA | README §§2,5,8; base M1 processada |
| SC-002 | Janelas e índices | SC-001 | CONCLUÍDA | README §§3,6; 483.575 janelas auditadas |
| SC-003 | Distribution, Amplitude, Trajectory, Dynamics | SC-002 | CONCLUÍDA | README §§5–6; validações registradas |
| SC-004 | Integração multiescala | SC-003 | CONCLUÍDA | README §§9,11; 58 colunas, 50 métricas |
| SC-005 | Descritiva e escalonamento | SC-004 | CONCLUÍDA | README §§9,13; 91.313 inícios pareados |
| SC-006 | Nulos global e A/B, correção de alternância | SC-005 | CONCLUÍDA | README §§13.6,14.2–14.7; invariâncias registradas |
| SC-007 | Nulo C | SC-006 | CONCLUÍDA | README §§14.8–14.11; 40.000/400 linhas registradas |
| SC-008 | Execução da auditoria de fronteiras | SC-007 | CONCLUÍDA | Dois CSVs existentes, blobs acima; existência confirmada, não recálculo |
| SC-009 | Auditoria estrutural dos resultados de fronteiras | SC-008 | REGISTRADA | Último chat relata validação; recuperar relatório, verificações e divergências |
| SC-010 | Interpretação inicial da auditoria | SC-009 | REGISTRADA | Último chat relata consolidação; recuperar conclusões quantitativas e ressalvas |
| SC-011 | Recuperar e fixar evidências de SC-009/010 | SC-008 | CONCLUÍDA | Registrar fonte, resultados por bloco/escala, cobertura limpa, diferenças pareadas e lacunas; se registro indisponível, extrair apenas resumos faltantes dos CSVs, sem reexecutar pipeline |
| SC-012 | Especificar reprodução independente | SC-011 | CONCLUÍDA | Fixar versões, entradas, ambiente, seed, algoritmo independente, invariantes, tolerâncias numéricas justificadas e critérios de comparação antes de executar |
| SC-013 | Executar reprodução independente delimitada | SC-012 | PENDENTE | Registrar comando, ambiente, hashes, resultados e discrepâncias; conferir cobertura e métricas pareadas conforme protocolo; nenhuma discrepância inexplicada para declarar reprodução bem-sucedida |
| SC-014 | Consolidar sensibilidade e limitações | SC-013 | PENDENTE | Comparar grupos limpos/contaminados e cobertura por escala/bloco; explicitar seleção, casos sem janelas limpas, dependência e limites de interpretação; registrar quais conclusões resistem |
| SC-015 | Decidir necessidade de nulo alternativo | SC-014 | PENDENTE | Decisão justificada por evidência; se necessário, especificar hipótese, propriedades preservadas/destruídas e critérios de validação; se não, justificar encerramento |
| SC-016 | Implementar e validar alternativa, se aprovada | SC-015 | PENDENTE | Somente se SC-015 autorizar; protocolo e resultados versionados; caso contrário marcar NÃO APLICÁVEL |
| SC-017 | Revisão final de consistência documental | SC-015, SC-016 | PENDENTE | Conferir documentação incremental já persistida, links, estados e próximo marco; não acumular documentação até esta tarefa |

SC-013.G0 precede execução conforme CP-038; subdivisões históricas no arquivo acima são subordinadas ao cursor vigente. SC-009/010 permanecem REGISTRADAS conforme CP-028.

## Registro operacional HC-001
- HC-001.1 CONCLUÍDA: inventário e referência verificados (commit 5c814a8ee265f17bb15066f9adadddc265d5eaf7).
- HC-001.2 CONCLUÍDA: migração atômica 205d8c597e31a05f2f3f557a303e3b13c38a16a5; arquivo histórico, índice, estado e governança relidos e conferidos; README e árvore de código/dados inalterados. Arquivo histórico deve ter blob 085e286e308306f0c2e19840dd79e22cca4a82a4. Referência imediatamente anterior: 8589ae108a6eac3ae94b9d1a9b0235cdb05ebc0f. Referência científica CP-038: 636626046d9743cdab6fcc3ccc77e912830b9451.
- HC-001.3 CONCLUÍDA: síntese científica em SCIENTIFIC_CONTEXT.md, commit f6fd60ead08b2b3ccfd5ccc3cb1d43489fb07c34, blob 1b058ebd8b5f7565c237fbe89d3551e9779ba75b; releitura confirmada. HC-001.4 CONCLUÍDA: índice e governança publicados e conferidos (commit 454e99204f14a2e4ecd457c0b58a932b293a5a95); HC-001.4a EM EXECUÇÃO: migração publicada, reconciliação e verificação pendentes; HC-001.5–.6 PENDENTES: verificadores essenciais; teste independente e aceite. SC-013.G0 suspensa até aceite.

- HC-001.2: tamanho PROJECT_STATE pré-HC 61634 bytes; versão compactada publicada 6097 bytes (redução 90.11%); não equivale a redução de tokens nem ao núcleo completo. Histórico recuperável pelo blob idêntico; índice de intervalos publicado; teste independente ainda pendente. HC-001: 2/6.

- HC-001.3 início: recuperar do README versionado objetivo, desenho, resultados e limitações; confrontar CP-028/030/032/034/036/038. Produzir SCIENTIFIC_CONTEXT.md conciso, com referências e distinção entre fatos, hipóteses, interpretação, decisões e lacunas. Não reanalisar dados. Aceite: rastreabilidade, coerência CP-038, orçamento indicativo 3000 tokens; sem mudança científica.

- HC-001.3 fechamento: síntese de 7962 caracteres com fontes README §§1–14.12.15 e CP relevantes; distingue evidência documentada, hipótese, interpretação, decisão e lacuna; conserva limites, resultados não uniformes e dependências. Sem reanálise, alteração do README, dados ou código. Orçamento de 3000 tokens indicativo ainda não medido com tokenizer identificado; validar no aceite HC-001.6. HC-001: 3/6. Próxima HC-001.4: indexação mínima, evitar duplicar registros canônicos e incorporar leitura adaptativa da síntese na governança. CP-038 congelado.

- HC-001.4 início: criar PROJECT_INDEX.md como mapa de referências por assunto e decisão, reutilizar índice histórico; não duplicar decisões existentes em DECISIONS/ sem necessidade. Integrar leitura adaptativa de SCIENTIFIC_CONTEXT.md e índice ao AGENTS. Aceite: referências/intervalos conferidos, ausência de alteração científica e navegação seletiva demonstrada.

- HC-001.4 fechamento: PROJECT_INDEX.md blob d9f20f1c91e15eebe42acb31d6f3721ba3ac06f1; 14 intervalos README conferidos contra títulos e blob fixado; teste seletivo recuperou §14.12.13 e CP-034 sem carregar histórico. AGENTS atualizado para leitura adaptativa. DECISIONS/ adiado por ausência de necessidade de duplicação; decisões permanecem nas fontes canônicas. README, arquivo histórico e árvore de dados/código inalterados. Teste independente e medição de tokens ainda pendentes. HC-001: 4/6. Próxima HC-001.5: verificadores mínimos, testes positivos/negativos e evidência de execução; CP-038 congelado.

- HC-001.4a início (autorização do pesquisador): ampliar HC-001 para arquitetura da informação, engenharia de contexto e harness engineering. Preservar .1–.4 concluídas; inserir .4a antes de .5. Referência reversível c7df9020b2c0e4225cf81d89d7b48a79df5d7e70; README blob bd2943380b74746d20f84208987e599f4a9bc392. Unidade .4a.1: inventário e classificação de seções por responsabilidade; .4a.2: migração literal verificável e README de entrada; .4a.3: reconciliar AGENTS, síntese, índices e cursor e verificar links, preservação e ausência de fontes concorrentes. Minimizar arquivos, separar ciência de execução, não alterar método ou dados. HC-001.5 bloqueada até fechamento de .4a. CP-038 congelado. Medir economia de contexto e custo de recuperação, não apenas tamanho de arquivos.

- HC-001.4a.1 CONCLUÍDA: inventário do README blob bd2943380b74746d20f84208987e599f4a9bc392, 1366 linhas, 14 seções principais. Mapa de migração mínimo, intervalos inclusivos da versão original: METHODOLOGY.md §§1–3 (L3–63), §5 (L144–258), §7–8 (L341–403), §10 (L455–471); relatório de base/integração e descritiva EXPERIMENTS/FOUNDATION.md §6 (L259–340), §§11–13 (L472–735); EXPERIMENTS/NULL_MODELS.md §§14.1–11 (L736–994); EXPERIMENTS/BOUNDARY_AUDIT.md §§14.12–14.12.11 (L995–1321); EXPERIMENTS/INDEPENDENT_REPRODUCTION.md §§14.12.12–15 (L1322–1366), protocolo vigente sem resultados. Arquivo histórico original integral por identidade de blob, incluindo §4 estrutura antiga (L64–143), §9 estado antigo (L404–454), cabeçalho (L1–2). Preservar números de seção para rastreabilidade; os relatórios experimentais reúnem método específico, resultado e interpretação (alta coesão); não criar RESULTS.md nem DECISIONS/ concorrentes neste momento. Marcar indicações históricas de retomada como não operacionais, sem apagar texto original; adaptar links relativos e referências cruzadas de forma rastreável. README novo: apresentação concisa e mapa, sem cursor ou histórico cumulativo. Reconciliar instruções permanentes que hoje exigem atualizar README a cada achado, substituindo por fonte científica pertinente. Aceite: cobertura exata de intervalos originais, arquivo integral idêntico, conteúdo migrado comparável após normalização explícita de links/cabeçalhos, links e referências atualizados, nenhum dado/código científico modificado; teste independente permanece .6. Próxima ação .4a.2; .5 bloqueada.

- HC-001.4a.2 início: estratégia subtrativa autorizada; preservar README integral pelo commit pré-migração c7df9020b2c0e4225cf81d89d7b48a79df5d7e70, sem cópia ativa redundante. Publicar migração e atualização de referências atomicamente; compactar governança e estado na reconciliação, usando Git para histórico. Não acrescentar nova família de tarefas.

# Statistical Candles — estado operacional

## CURSOR CANÔNICO — leitura inicial obrigatória
- Checkpoint científico: CP-038 (congelado); intervenção operacional HC-001 EM EXECUÇÃO; DOCUMENTAÇÃO PENDENTE; SC-012 concluída.
- Cursor científico único: SC-013.G0 PENDENTE — pré-verificação obrigatória de ambiente, entradas, código independente, testes sintéticos, equivalência serial/paralela e benchmark conforme CP-038; nenhuma réplica autorizada antes do gate. SC-012: 4/4. SC-011.6: 8/8; SC-011: 6/6.
- Entradas de referência: statistical_candles/data/analysis/null_models/block_boundary_contamination_metrics.csv (blob 79cc9787f207d5ae1d56a34a5ac393289b58b8d5), block_boundary_contamination_coverage.csv (blob 8170d976e9e444325d9bb9729e7e31ff1c7508f0); script statistical_candles/src/analysis/audit_block_boundary_contamination.py (blob 1141a7483a44f87b0f66392ee0dbef08994542b1). Manifesto de oito entradas diretas fixado em CP-030; conferir blobs antes da execução.
- Aceite SC-012: fixar versões, entradas, ambiente, seed, algoritmo independente, invariantes, tolerâncias justificadas e critérios de comparação antes de executar SC-013.
- Registro científico: README §§14.12.1–15, último commit 91e9d515d578e83974d8bf16acfe405ce72a18d1; SC-009/010 REGISTRADAS por lacunas históricas CP-004/006; recuperação delimitada concluída, não reprodução independente. Alternância sem contagem pareada (CP-022).
- Contexto intelectual: grupos limpos/contaminados diagnósticos; janelas sobrepostas dependentes; percentis empíricos não são p-valores; median_difference é mediana das diferenças. Não inferir causalidade, fractalidade, horizonte de memória ou previsão; não iniciar ML.
- Próxima ação: HC-001.2 EM EXECUÇÃO — compactar estado e arquivar histórico integral, com verificação de equivalência e reversibilidade; SC-013.G0 suspensa; lotes L01–L50 não iniciados. Ambiente alvo CP-032 não comprovado; nenhum ajuste silencioso.
- Governança: AGENTS.md; histórico preservado abaixo, consultar trechos pertinentes. Atualizar cursor e checkpoint no mesmo commit; bloquear divergências. Teste de retomada documental aprovado após CP-020.

## FIM DO CURSOR CANÔNICO

## Histórico preservado (não usar como cursor atual)

# Statistical Candles — estado operacional
Atualizado em 2026-12-13.

## Protocolo obrigatório de retomada
Ler também [AGENTS.md](AGENTS.md), instruções permanentes de condução para qualquer sessão.
- Ler este arquivo primeiro. Consultar apenas as seções pertinentes do README e os artefatos necessários à próxima ação.
- Não repetir etapas concluídas sem divergência concreta, mudança de dados/metodologia ou reprodução independente explicitamente delimitada.
- Trabalhar uma questão por vez; resumir resultados, evidências, limitações e decisão. Não despejar CSVs completos no chat.
- Atualizar este arquivo ao concluir cada etapa ou antes de trocar de conversa. Registrar caminhos, versões, comandos, resultados e próxima ação. Não depender da memória do chat.
- Preservar código, dados e resultados existentes; alterações científicas devem ser justificadas e documentadas.

## Estado
README.md (blob a53fb38ea346afdceb1ccc565ad517a96d4f0dbb) documenta ingestão, janelas, índices, quatro classes de características, integração, descrição, escalonamento e modelos nulos global, A/B e C concluídos. 483.575 janelas; 91.313 inícios pareados; modelo C: 40.000 linhas de réplicas, 400 de comparação, 200 réplicas por tamanho de bloco. Não reexecutar essas etapas por padrão.
O último chat informa auditoria estrutural validada e interpretação científica inicial consolidada; reprodução independente e decisão sobre modelo alternativo pendentes. Os detalhes dessa interpretação ainda precisam ser recuperados do registro anterior, não inventados.
A seção 14.12 do README está desatualizada quanto à existência das saídas: ambas foram localizadas no GitHub e seus cabeçalhos e primeiras linhas conferidos:
- statistical_candles/data/analysis/null_models/block_boundary_contamination_coverage.csv (blob 8170d976e9e444325d9bb9729e7e31ff1c7508f0)
- statistical_candles/data/analysis/null_models/block_boundary_contamination_metrics.csv (blob 79cc9787f207d5ae1d56a34a5ac393289b58b8d5)
Essa conferência parcial não é nova auditoria estrutural nem reprodução independente.

## Próxima ação única
Recuperar a interpretação já consolidada da auditoria de fronteiras e delimitar a reprodução independente, usando os CSVs existentes e o script statistical_candles/src/analysis/audit_block_boundary_contamination.py. Caso o registro anterior não seja recuperável, extrair somente os resumos necessários à decisão, sem repetir o pipeline. Quantificar cobertura limpa e diferenças pareadas por escala/bloco apenas na medida necessária para verificar as conclusões. Decidir sobre modelo alternativo somente após esse marco. Registrar cada achado científico no README no mesmo ciclo de trabalho em que for verificado, conforme o protocolo de documentação incremental abaixo.

## Restrições e decisões
Janelas sobrepostas e dependentes; percentis empíricos exploratórios, não p-valores; fronteiras artificiais e posição dos blocos podem afetar resultados; grupos limpos/contaminados são diagnósticos, não correção inferencial. Não inferir horizonte de memória, causalidade, fractalidade ou capacidade preditiva. Não iniciar ML/previsão.
Decisão operacional: usar este arquivo único como checkpoint; README permanece histórico científico. Nenhum código, dado ou README alterado nesta intervenção.

## Backlog executável e dependências
Estados: CONCLUÍDA (documentada), REGISTRADA (relato anterior, evidência detalhada a recuperar), PENDENTE, EM EXECUÇÃO, BLOQUEADA, NÃO APLICÁVEL (justificativa obrigatória). IDs imutáveis. Apenas uma tarefa ativa. Não confundir relato anterior com verificação independente.

| ID | Tarefa | Dependência | Estado | Critério de aceite / evidência |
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

## Cursor de execução
- Próxima tarefa: SC-011. Nenhuma outra tarefa ativa.
- Bloqueio potencial: acesso ao registro integral da interpretação anterior. Se indisponível, documentar tentativa e usar somente resumos necessários dos artefatos versionados.
- SC-009/010 não devem ser reiniciadas automaticamente. Alterar para CONCLUÍDA quando a evidência detalhada for registrada; manter REGISTRADA quando não recuperável, explicitando a lacuna.
- SC-012 em diante são planejamento operacional, não resultados já obtidos. Não iniciar previsão/ML.

## Checkpoint obrigatório por tarefa
Ao iniciar, registrar ID, estado EM EXECUÇÃO, escopo e versão das entradas. Ao obter resultado parcial relevante, persistir progresso e próximo passo antes de prosseguir. Ao terminar, atualizar a linha do backlog, o cursor e acrescentar registro abaixo. Se bloqueada, registrar motivo, evidência e ação de desbloqueio; não marcar concluída. Se uma tarefa exigir subtarefas, criar IDs derivados (ex.: SC-013.1), com critérios de aceite, sem renumerar o histórico. Não alterar critérios retroativamente sem decisão registrada.

Modelo de registro (preencher, não tratar como evidência):
- Checkpoint ID / tarefa / data:
- Estado anterior → novo estado:
- Escopo e dependências:
- Entradas (caminhos, commit/blob, configuração):
- Ação executada (comando ou procedimento; ambiente):
- Evidência de saída (caminho, hash, resumo quantitativo):
- Critério de aceite: atendido / não atendido / parcial, com justificativa:
- Divergências, limitações e decisões:
- Próxima ação exata / ID:
- Commit de evidência, quando disponível (o próprio commit do checkpoint é rastreável pelo histórico Git).

## Histórico de checkpoints
### CP-000 — 2026-12-13 — baseline operacional
- Estado: backlog inicial estabelecido; SC-001–008 concluídas conforme documentação/existência de artefatos, SC-009/010 registradas, SC-011 próxima.
- Evidência: README e blobs dos dois CSVs listados acima; commit inicial do estado 9ab3f59acd0516bf23d7897de09638e21ccd9abe.
- Limitação: não houve nova execução científica, nem recuperação integral da interpretação anterior nesta intervenção.
- Decisão: backlog sequencial com gate para alternativa; critérios de reprodução a especificar em SC-012, sem inventar tolerâncias.
- Próxima ação: SC-011.

## Protocolo de documentação incremental (obrigatório; prevalece sobre instruções anteriores)
- PROJECT_STATE.md é o controle operacional; README.md é o registro científico canônico. CSVs, scripts e relatórios versionados são evidência primária.
- Antes de iniciar cada unidade: persistir ID ativo, escopo, entradas, critério de aceite e próximo passo no PROJECT_STATE.
- Durante a unidade: persistir cada resultado parcial útil e sua referência assim que obtido; não esperar fim de conversa. Achado ainda não verificado fica explicitamente preliminar no checkpoint ou relatório de evidência, não como conclusão no README.
- Assim que um achado científico for verificado contra o critério de aceite, atualizar a seção pertinente do README, com método, resultado quantitativo, referência aos artefatos, limitações e status. Registrar também resultados negativos, divergências e decisões metodológicas relevantes. Não esperar SC-017.
- Ordem de fechamento: persistir evidência primária → atualizar README (quando houver conteúdo científico novo ou correção) → atualizar checkpoint e backlog com referências aos commits → verificar leitura dos trechos alterados. Preferir commit atômico quando disponível; se commits separados, registrar estado DOCUMENTAÇÃO PENDENTE até completar ambos. Se interrupção, retomar a escrita pendente antes de nova análise.
- Nenhuma unidade científica é CONCLUÍDA sem documentação correspondente. Unidade puramente operacional pode dispensar README, com justificativa no checkpoint. Não duplicar dados brutos no README; usar tabelas resumidas e links. Não reescrever seções históricas sem necessidade.
- SC-017 é revisão de consistência, não primeira documentação.

## Granularidade e orçamento operacional
Cada unidade executável deve responder a uma única pergunta, produzir uma saída verificável, ter entradas delimitadas e um critério de aceite. Tarefas-pai são agrupadores, não unidades de execução. Apenas uma subtarefa ativa. Uma unidade deve caber em um ciclo curto de trabalho, com checkpoint após cada operação relevante; meta de até 3–5 operações substantivas de leitura/análise por unidade, excluídas escritas e verificações de persistência. Se exceder, subdividir antes de continuar. Não é uma estimativa garantida de tokens ou duração.
- Ler apenas cursor, tarefa ativa e trechos pertinentes; não carregar README integral, CSV integral ou histórico completo por padrão. Processar dados programaticamente e trazer apenas agregados, exceções e referências. Se processamento integral for necessário, fazê-lo fora do texto do chat.
- Antes de uma operação volumosa, registrar estado e dividir por arquivo, escala, bloco ou lote de réplicas conforme a pergunta. Para execução longa, persistir manifesto de lotes, entradas, seed, saídas e último lote confirmado; retomar do primeiro lote não confirmado. Não prometer execução em segundo plano sem recurso disponível.
- Não existe medidor confiável de contexto restante nesta conversa. Por isso, persistir preventivamente a cada unidade e antes de operações grandes; encerrar ciclo em fronteira de checkpoint, não esperar aviso de limite. Se ferramenta ou ambiente indisponível, marcar BLOQUEADA com ação concreta.
- Estados adicionais: DOCUMENTAÇÃO PENDENTE (evidência obtida, README/checkpoint ainda não reconciliados). Tarefa-pai só encerra após filhas obrigatórias e documentação.

## Unidades executáveis da fase atual
| ID | Unidade / saída verificável | Dependência |
|---|---|---|
| SC-011.1 | Recuperar registro anterior da auditoria estrutural; registrar fonte ou ausência — CONCLUÍDA (CP-004) | SC-008 |
| SC-011.2 | Recuperar interpretação anterior; registrar conclusões, números e ressalvas ou ausência — CONCLUÍDA (recuperação parcial, CP-006) | SC-011.1 |
| SC-011.3 | Resumo de cobertura limpa por bloco/escala — CONCLUÍDA (CP-008) | SC-011.2 |
| SC-011.4 | Diferenças pareadas de eficiência direcional — CONCLUÍDA (CP-010) | SC-011.3 |
| SC-011.5 | Diferenças pareadas de distância por incremento — CONCLUÍDA (CP-012) | SC-011.4 |
| SC-011.6 | Recuperar ou resumir demais métricas necessárias, uma métrica por subunidade derivada se necessário; reconciliar evidências e atualizar README §14.12 com status real e achados verificados — CONCLUÍDA (CP-028) | SC-011.5 |
| SC-012.1 | Fixar manifesto de entradas, versões, ambiente e seed | SC-011 |
| SC-012.2 | Especificar algoritmo independente para fronteiras e classificação; definir invariantes | SC-012.1 |
| SC-012.3 | Especificar comparação de métricas, tolerâncias justificadas e plano de lotes; registrar protocolo antes de execução | SC-012.2 |
| SC-013.1 | Implementar verificador independente e testar casos pequenos controlados | SC-012 |
| SC-013.2 | Verificar reconstrução de fronteiras por tamanho de bloco, em subunidades .1–.5 para 5/15/30/60/120; subdividir réplicas em lotes se necessário | SC-013.1 |
| SC-013.3 | Verificar cobertura e classificação por tamanho de bloco, em cinco subunidades; registrar divergências | SC-013.2 |
| SC-013.4 | Verificar métricas pareadas por tamanho de bloco e família de métricas; criar subunidades antes de executar cada lote | SC-013.3 |
| SC-013.5 | Reconciliar divergências, registrar resultado da reprodução e atualizar README | SC-013.4 |
| SC-014.1 | Avaliar cobertura e viés de seleção dos grupos | SC-013 |
| SC-014.2 | Avaliar robustez da eficiência direcional | SC-014.1 |
| SC-014.3 | Avaliar robustez da distância por incremento | SC-014.2 |
| SC-014.4 | Avaliar demais métricas relevantes, uma por subunidade se necessário; consolidar limites e atualizar README | SC-014.3 |
| SC-015.1 | Definir quais lacunas científicas permanecem após sensibilidade | SC-014 |
| SC-015.2 | Comparar desenhos alternativos pertinentes ou justificar ausência de necessidade; registrar decisão no README | SC-015.1 |
| SC-016 | Condicional: decompor desenho, implementação, testes controlados, execução em lotes, análise e documentação somente após decisão SC-015 | SC-015 |
| SC-017 | Revisar consistência entre README, evidências e checkpoints | SC-015, SC-016 |

Todas as unidades acima começam PENDENTES, exceto as que forem justificadamente NÃO APLICÁVEIS. Critério de aceite: saída indicada na linha, evidência rastreável, dependências satisfeitas e fechamento documental conforme protocolo. Antes de executar lotes, fixar IDs, intervalos e critérios no checkpoint; não presumir resultados nem tolerâncias.

### CP-001 — 2026-12-13 — governança incremental
- Estado: planejamento refinado, sem nova análise científica.
- Decisão: README incremental obrigatório por achado verificado; SC-017 apenas revisão final; orçamento operacional e subtarefas definidos.
- Cursor atualizado: SC-011.1 (pendente); nenhuma tarefa ativa. Este cursor substitui o cursor de tarefa-pai SC-011 acima.
- Próxima ação exata: recuperar exclusivamente o registro anterior da auditoria estrutural, persistir fonte ou ausência e fechar SC-011.1 antes de avançar.
- Limitação: plano de lotes e tolerâncias dependem da especificação SC-012; não há garantia de tamanho de contexto nem de acesso ao histórico anterior.

### CP-002 — 2026-12-13 — instruções autônomas de retomada
- AGENTS.md criado no commit 6c0fd2dd8358966063655b9916902b681fb86389; protocolo de comportamento separado do estado operacional.
- Cursor permanece SC-011.1; nenhuma análise científica nova.
- Em nova conversa, ler AGENTS.md e este arquivo antes de executar.

### CP-003 — 2026-12-13 — início SC-011.1
- Estado: EM EXECUÇÃO; cursor SC-011.1.
- Escopo: recuperar registro anterior da auditoria estrutural, sem recálculo.
- Entradas: CP-002 e blobs de cobertura/métricas registrados acima.
- Aceite: fonte e verificações recuperadas ou ausência explicitamente registrada.

### CP-004 — 2026-12-13 — SC-011.1 concluída (recuperação documental)
- Fonte: resposta anterior do assistente de 2026-12-13 11:05:45 UTC, recuperada do histórico; não é log primário de execução.
- Auditoria relatada sem reexecução: 1.000 réplicas, 6.000 registros de cobertura, 80.000 de métricas, cinco escalas, cinco tamanhos de bloco, oito métricas. Soma limpas + contaminadas consistente, ausência de chaves duplicadas, grupos correspondentes e junções coerentes com block_shuffle_replicates.csv.
- Evidência primária associada: blobs dos dois CSVs já registrados neste documento. Não foi recuperado comando/log integral nem versão exata usada na auditoria anterior. contexto.txt contém somente planejamento, não confirmação da execução.
- Aceite SC-011.1 atendido: registro anterior recuperado e lacunas explicitadas. SC-009 permanece REGISTRADA, não reproduzida independentemente. Nenhuma nova análise científica; README dispensado nesta unidade exclusivamente documental, sem prejuízo da atualização científica incremental na próxima unidade pertinente.
- Cursor: SC-011.2 PENDENTE; recuperar interpretação anterior e persistir achados verificáveis. Nenhuma tarefa ativa.

### CP-005 — 2026-12-13 — início SC-011.2
- Estado: EM EXECUÇÃO; cursor SC-011.2.
- Escopo: recuperar interpretação anterior, números e ressalvas; distinguir relato de evidência primária.
- Entradas: CP-004 e CSVs versionados registrados acima.
- Aceite: registrar fonte, conclusões e lacunas ou ausência de recuperação.

### CP-006 — 2026-12-13 — SC-011.2 concluída (recuperação parcial)
- Busca no histórico recuperou resposta do assistente de 2026-12-13 11:05:45 UTC com cobertura limpa média relatada (%; M5/M15/M30/M60/M120): bloco 5: 40,26/0,001/0/0/0; 15: 80,23/14,33/0,16/0/0; 30: 90,22/57,63/8,77/0,20/~0; 60: 95,22/79,30/55,42/7,68/0,34; 120: 97,62/89,69/77,80/[não recuperado]/[não recuperado]. Trecho truncado; valores relatados, não verificados contra CSV nesta unidade.
- Não recuperadas diferenças pareadas, conclusões completas nem ressalvas específicas da interpretação anterior. contexto.txt registra planejamento, não resultados da auditoria. SC-010 permanece REGISTRADA.
- Aceite documental atendido pela recuperação parcial e identificação explícita das lacunas. README não alterado nesta unidade: nenhum achado novo verificado contra evidência primária; não promover números relatados a resultados confirmados. Atualizar README incrementalmente a partir de SC-011.3 quando verificados.
- Cursor: SC-011.3 PENDENTE; agregar exclusivamente cobertura limpa por bloco/escala a partir do CSV versionado, conferir denominadores e ausência de janelas limpas, reconciliar números recuperados e persistir resultado no README. Nenhuma tarefa ativa.

### CP-007 — 2026-12-13 — início SC-011.3
- EM EXECUÇÃO: agregar cobertura limpa do CSV versionado, verificar denominadores e zeros por bloco/escala; comparar CP-006 e documentar README.

### CP-008 — 2026-12-13 — SC-011.3 concluída
- Entrada: CSV cobertura blob 8170d976e9e444325d9bb9729e7e31ff1c7508f0. Procedimento: agregação JavaScript por bloco/escala de clean_fraction, contagem clean_windows=0, conferência denominadores, soma e fração (1e-9).
- 6.000 linhas, 30 grupos de 200, denominador 91.313, zero linhas inválidas ou inconsistências nos critérios conferidos. Matriz completa e contagens de ausência publicadas no README §14.12.1; commit ba98797bf67a3baeb4299a42b6cc759a76b669e7. Valores anteriores compatíveis por arredondamento; lacunas bloco 120 M60/M120 preenchidas (54,029569%/10,045612%).
- Aceite atendido; README conferido. Não é reprodução independente; não reexecutado modelo C. Cursor SC-011.4 PENDENTE: diferenças pareadas de eficiência direcional por grupo/bloco/escala. Nenhuma tarefa ativa.

### CP-009 — 2026-12-13 — início SC-011.4
- EM EXECUÇÃO: agregar diferenças pareadas de eficiência direcional por grupo/bloco/escala; verificar contagens e diferenças; publicar README. Entrada: blob de métricas registrado acima.

### CP-010 — 2026-12-13 — SC-011.4 concluída
- Entradas: métricas blob 79cc9787f207d5ae1d56a34a5ac393289b58b8d5; cobertura blob 8170d976e9e444325d9bb9729e7e31ff1c7508f0. Agregação JavaScript por grupo/bloco/escala, peso igual por réplica não vazia; conferência de chaves, contagens e diferença de médias (1e-9).
- 10.000 registros, 1.345 vazios, zero duplicatas ou inconsistências nos critérios de média. 18 combinações limpas completas com módulo da média <=0,00112; 25 contaminadas positivas em média, 4.996/5.000 diferenças positivas. README §14.12.2 publicado e conferido, commit a2aa901fbe20e622fe62ee2139b1a084a735f699.
- Pendência SC-011.6: confirmar semântica de median_difference no script; 8.561/8.655 não vazios diferem da diferença de medianas. Não declarar erro sem conferir definição. Sem reprodução independente ou alteração de dados/código.
- Aceite atendido para diferenças médias. Cursor SC-011.5 PENDENTE: distância por incremento. Nenhuma tarefa ativa.

### CP-011 — 2026-12-13 — início SC-011.5
- EM EXECUÇÃO; cursor SC-011.5. Escopo: resumir diferenças médias pareadas de distância por incremento por grupo/bloco/escala, peso igual por réplica não vazia, sem recálculo do modelo C.
- Entradas: blobs de métricas e cobertura registrados em CP-010. Aceite: conferir chaves, contagens e diferença de médias (1e-9, critério de consistência de CP-010), publicar agregados e limitações no README.
- Próxima ação: inspecionar cabeçalho e definição da métrica, agregar registros pertinentes programaticamente.

### CP-011a — 2026-12-13 — SC-011.5, evidência agregada
- DOCUMENTAÇÃO PENDENTE: 10.000 registros da métrica path_length_per_increment, 1.345 vazios, zero duplicatas, zero inconsistências de médias/contagens válidas (1e-9); divergências de contagem frente à cobertura: 0. Blobs conferidos conforme CP-011. Agregação JavaScript, peso igual por réplica não vazia.
- Achados: contaminadas M5 crescem de +0,014522 a +0,183310 conforme bloco 5 a 120; M120 contaminadas negativas em média nos cinco blocos. Limpas com cobertura completa: módulo da média até 0,018394; grupos esparsos exigem ressalva. Próxima ação: publicar matriz no README e verificar escrita.

### CP-012 — 2026-12-13 — SC-011.5 concluída
- Aceite atendido: agregação e conferências CP-011a; matriz completa de 25 combinações e ressalvas no README §14.12.3, commit c86bfcaad1dfa1fdfb03f41bba575b67a4d0a629, leitura confirmada. Evidência primária: CSVs versionados com blobs de CP-010; definição da métrica no script blob 1141a7483a44f87b0f66392ee0dbef08994542b1.
- Sem reprodução independente, alteração de código/dados ou inferência causal. Documentação reconciliada. Grupos limpos esparsos e seleção de janelas limitam interpretação.
- Cursor: SC-011.6 PENDENTE; nenhuma tarefa ativa. Próxima ação: confirmar semântica de median_difference e delimitar demais métricas necessárias em subunidades, uma por vez. Não iniciar SC-012 antes de fechar SC-011.

### CP-013 — 2026-12-13 — início SC-011.6.1
- EM EXECUÇÃO; única unidade ativa SC-011.6.1 (definição de median_difference e inventário de métricas); dependência CP-012.
- Entrada: script audit_block_boundary_contamination.py, blob esperado 1141a7483a44f87b0f66392ee0dbef08994542b1; discrepância CP-010.
- Aceite: confirmar expressão e população no código, delimitar métricas restantes sem recálculo; registrar evidência e README se houver correção científica.
- Próxima ação: inspecionar script versionado.

### CP-013a — SC-011.6.1 — DOCUMENTAÇÃO PENDENTE
- Script conferido: blob 1141a7483a44f87b0f66392ee0dbef08994542b1. summarize_group acumula simulated - observed por janela de mesmo início e aplica safe_median (np.nanmedian se houver valor finito, senão NaN). median_difference é mediana das diferenças, não diferença das medianas. A discrepância CP-010 não é teste válido dessa coluna; valores não reproduzidos independentemente.
- Seis métricas restantes: positive_move_rate, negative_move_rate, zero_move_rate, alternation_rate, max_positive_run_ratio, max_negative_run_ratio. Alternância indefinida se menos de dois incrementos não nulos; médias marginais podem ter populações distintas.
- Próxima ação: publicar definição e ressalva no README §14.12; conferir escrita; fechar SC-011.6.1 e delimitar unidades individuais para as seis métricas.

### CP-014 — 2026-12-13 — SC-011.6.1 concluída
- Aceite atendido por inspeção estática do script versionado (CP-013a); README §14.12.2 corrigido e §14.12.4 publicado no commit f77cdf0c4849867f9c0cf0d98711c4537160c97f, blob 877ceb7e562401e8701faab20a84da8283fe6dcf, leitura confirmada.
- Documentação reconciliada; nenhuma tarefa ativa. Sem recálculo ou reprodução independente. SC-011.6 permanece pendente como agrupador.
- Unidades derivadas pendentes: SC-011.6.2 positive_move_rate; .3 negative_move_rate; .4 zero_move_rate; .5 alternation_rate; .6 max_positive_run_ratio; .7 max_negative_run_ratio; .8 reconciliação final SC-011.6/SC-011 e status SC-009/010. Executar sequencialmente, uma por vez. Para cada métrica: agregar mean_difference por bloco/escala/grupo com peso igual por réplica válida, conferir chaves e cobertura, contagens e consistência aplicável, publicar resumo e limitações no README. Para alternância, não exigir igualdade de médias marginais quando populações válidas não coincidem; registrar lacuna de contagem pareada no CSV. .8 deve conferir documentação e lacunas sem repetir auditoria.
- Cursor: SC-011.6.2 PENDENTE. Próxima ação exata: registrar início e agregar exclusivamente positive_move_rate dos CSVs de CP-010, sem recálculo. SC-011 permanece 5/6 unidades principais concluídas.

### CP-015 — 2026-12-13 — início SC-011.6.2
- EM EXECUÇÃO: positive_move_rate exclusivamente; entradas CSVs de CP-010 (blobs 79cc9787f207d5ae1d56a34a5ac393289b58b8d5 e 8170d976e9e444325d9bb9729e7e31ff1c7508f0). Aceite conforme CP-014, consistência de médias 1e-9 conforme CP-010. Agregação JavaScript, sem recálculo das janelas. Próxima ação: ler e agregar CSVs programaticamente.

### CP-015a — SC-011.6.2 — DOCUMENTAÇÃO PENDENTE
- Blobs conferidos conforme CP-015. Agregação JavaScript: 10.000 registros, 1.345 vazios, zero duplicatas, zero inconsistências de contagem frente à cobertura, contagens válidas e diferença de médias (1e-9). Peso igual por réplica não vazia.
- M5 contaminadas: diferenças médias -0,000127986/-0,003259480/-0,004932155/-0,004954207/-0,006882453 nos blocos 5/15/30/60/120; limpas M5 positivas, 0,000151419 a 0,000886518. Demais escalas contaminadas módulo máximo 0,000325550. Próxima ação: publicar matriz e ressalvas no README.

### CP-016 — 2026-12-13 — SC-011.6.2 concluída
- Aceite atendido conforme CP-015a; README §14.12.5 publicado e conferido, commit e16aa3c16377b82f7e967980532a8917a23a7048. Documentação reconciliada; nenhuma tarefa ativa. Sem reprodução independente.
- Cursor SC-011.6.3 PENDENTE: agregar exclusivamente negative_move_rate, mesmos CSVs e critérios CP-015. SC-011.6: 2/8 subunidades concluídas.

### CP-017 — início SC-011.6.3
- EM EXECUÇÃO: negative_move_rate exclusivamente; entradas e critérios CP-015; agregar por bloco/escala/grupo com peso igual por réplica válida, conferir cobertura e consistência 1e-9, publicar README. Sem recálculo.

### CP-017a — SC-011.6.3 — DOCUMENTAÇÃO PENDENTE
- Agregação JavaScript dos CSVs CP-015: 10.000 registros, 1.345 vazios, zero duplicatas ou inconsistências de cobertura, contagens válidas e diferença de médias (1e-9). Peso igual por réplica não vazia.
- M5 contaminadas, blocos 5/15/30/60/120: -0,000151226/+0,002811530/+0,004524098/+0,004572274/+0,006521149. Limpas M5 negativas em todos os blocos. Demais escalas contaminadas módulo máximo 0,000426224. Próxima ação: publicar matriz no README e verificar escrita.

### CP-018 — SC-011.6.3 concluída
- Aceite atendido conforme CP-017a; README §14.12.6 publicado e conferido, commit 9b72b1905955ef2e628810f669aa66dab40d24c3. Documentação reconciliada; nenhuma tarefa ativa. Sem reprodução independente ou alteração de scripts/dados.
- Cursor SC-011.6.4 PENDENTE: agregar exclusivamente zero_move_rate, mesmos CSVs e critérios CP-015, verificar fechamento das três taxas de sinal. SC-011.6: 3/8 subunidades concluídas.

### CP-019 — início SC-011.6.4
- EM EXECUÇÃO: zero_move_rate e fechamento das três taxas de sinal, conforme CP-018. Entradas: blobs CP-015; peso igual por réplica válida, chaves, cobertura, contagens, diferença de médias e fechamento por chave (1e-9). Sem recálculo.
- Cursor explícito: SC-011.6.4; próxima ação: agregar CSVs programaticamente. CP-018 é o último fechamento efetivamente persistido; a indicação de .5 no chat não substitui o cursor.

### CP-019a — SC-011.6.4 — DOCUMENTAÇÃO PENDENTE
- Agregação JavaScript dos CSVs com blobs CP-015 conferidos. Evidência agregada: {"n":10000,"empty":1345,"dup":0,"coverage":0,"valid":0,"mean":0,"range":0,"closure":0,"missing":0,"maxClosure":1.000088900582341e-12,"keys":10000}. Peso igual por réplica válida; fechamento das três taxas nas médias original/sintética e diferenças por chave, tolerância 1e-9.
- Matriz (bloco, escala, média limpa, n limpo, média contaminada, n positivo contaminado):
| 5 | M5 | 0.000220619 | 200 | 0.000279212 | 200 |
| 5 | M15 | 0.000811688 | 44 | 0.000250650 | 200 |
| 5 | M30 | — | 0 | 0.000257542 | 200 |
| 5 | M60 | — | 0 | 0.000321621 | 200 |
| 5 | M120 | — | 0 | 0.000332447 | 200 |
| 15 | M5 | 0.000204891 | 200 | 0.000447950 | 197 |
| 15 | M15 | 0.000220844 | 200 | 0.000256788 | 198 |
| 15 | M30 | 0.000498052 | 200 | 0.000258480 | 199 |
| 15 | M60 | — | 0 | 0.000322109 | 200 |
| 15 | M120 | — | 0 | 0.000334056 | 200 |
| 30 | M5 | 0.000237890 | 200 | 0.000408057 | 175 |
| 30 | M15 | 0.000250724 | 200 | 0.000257578 | 190 |
| 30 | M30 | 0.000190388 | 200 | 0.000268923 | 197 |
| 30 | M60 | 0.000510297 | 200 | 0.000324530 | 200 |
| 30 | M120 | 0.006541253 | 11 | 0.000336735 | 200 |
| 60 | M5 | 0.000236382 | 200 | 0.000381933 | 157 |
| 60 | M15 | 0.000276459 | 200 | 0.000116785 | 140 |
| 60 | M30 | 0.000286208 | 200 | 0.000203932 | 180 |
| 60 | M60 | 0.000006863 | 200 | 0.000338952 | 200 |
| 60 | M120 | 0.000236651 | 200 | 0.000330801 | 200 |
| 120 | M5 | 0.000236634 | 200 | 0.000361304 | 120 |
| 120 | M15 | 0.000296295 | 200 | -0.000282562 | 62 |
| 120 | M30 | 0.000311292 | 200 | -0.000003502 | 108 |
| 120 | M60 | 0.000140443 | 200 | 0.000479728 | 194 |
| 120 | M120 | 0.000067046 | 200 | 0.000342068 | 199 |
- Próxima ação: publicar matriz e interpretação no README, verificar escrita e fechar SC-011.6.4.

### CP-020 — 2026-12-13 — SC-011.6.4 concluída
- Aceite atendido conforme CP-019a: 10.000 registros, 1.345 vazios, zero inconsistências nos critérios conferidos; fechamento por chave não vazia das três médias originais, sintéticas e diferenças a 1e-9, resíduo máximo 1,000089e-12. Evidência agregada persistida no commit ba4716f28f652e4c0e67ead1acfc6a03c0697e88.
- README §14.12.7 publicado no commit 5677d6f67187b7af633e0cb0e27a8dd721528d8e, blob 75d1c0ee894f0a89c2de4929e8b4781ac2417e7c, leitura confirmada. Documentação reconciliada. Sem reprodução independente ou alteração de scripts/dados.
- Cursor explícito: SC-011.6.5 PENDENTE (alternation_rate); nenhuma tarefa ativa. SC-011.6: 4/8 subunidades concluídas. Próxima ação: registrar início e agregar exclusivamente alternation_rate conforme CP-014, respeitando populações válidas distintas, ausência de oportunidades e lacuna de contagem pareada no CSV.

### Registro operacional de continuidade — após CP-020
- Cursor científico inalterado. Bloco canônico introduzido no commit 2d12e6305b91e1fcbf753bbcd2dc7c9142a2de09; AGENTS.md alinhado no commit 491630864762a0f4cee489edd072b280fa08c5cb; leitura de ambos conferida. Histórico anterior preservado. README, scripts e dados não alterados nesta intervenção operacional.
- Teste de retomada em sessão nova ainda pendente; não confundir conferência nesta sessão com teste independente. Próxima ação operacional: teste de leitura sem execução científica.

### Registro operacional — teste de retomada em conversa nova — 2026-12-13
- APROVADO para recuperação documental: sessão iniciada apenas com pedido de continuidade, sem reconstrução de histórico pelo usuário. Leitura na branch main: AGENTS.md blob 43794ab927063f26546be5b3604bb1615081ca6a; PROJECT_STATE.md antes deste registro blob bc3d7d2031ac6cbc0191211d009dc9af4479ed27. Cursor comparado ao fechamento CP-020 e critérios CP-014/015; concordância de tarefa, dependências, entradas versionadas, critérios, restrições e ausência de escrita científica pendente.
- Teste somente leitura até a aprovação; nenhuma análise, recálculo ou alteração de README, scripts ou dados. Blobs das entradas recuperados do cursor, não conferidos diretamente nos artefatos neste teste; conferência efetiva reservada à unidade científica. A primeira leitura retornou também histórico além do bloco solicitado; sem execução de instruções históricas. README dispensado por natureza operacional.
- Checkpoint científico permanece CP-020; SC-011.6.5 PENDENTE. Próxima ação autorizada: persistir início da unidade e agregar exclusivamente alternation_rate conforme cursor, sem recálculo.

### CP-021 — 2026-12-13 — início SC-011.6.5
- EM EXECUÇÃO: exclusivamente alternation_rate; entradas e critérios CP-014/015 e cursor canônico; peso igual por réplica com mean_difference definida. Conferir blobs, chaves, cobertura, contagens e consistência aplicável a 1e-9; não impor igualdade de médias marginais quando populações válidas diferem. Registrar ausência de contagem pareada. Sem recálculo.
- Próxima ação: ler e agregar programaticamente os CSVs versionados, conferir definição no script; persistir evidência antes do README.

### CP-021a — SC-011.6.5 — DOCUMENTAÇÃO PENDENTE
- Agregação JavaScript dos CSVs versionados CP-015 e inspeção estática de summarize_group no script; três blobs conferidos conforme cursor. Peso igual por réplica com mean_difference finita. 10.000 registros, 1.345 grupos sem janelas e sem diferença definida; 8.655 diferenças definidas. Zero chaves duplicadas/ausentes, divergências de cobertura, inconsistências de contagens marginais e limites das médias/taxa; zero duplicatas na cobertura. 7.654 registros não vazios com ambas contagens marginais iguais à cobertura: zero discrepâncias acima de 1e-9 entre diferença pareada e diferença de médias, resíduo máximo 1,0001084162214458e-12. Outros 1.001 registros não vazios têm pelo menos uma contagem marginal parcial, todos com diferença pareada definida; 977 diferem da diferença de médias marginais acima de 1e-9, comparação não exigível nessa população. CSV não fornece contagem pareada nem interseção exata das máscaras válidas; não é possível auditar integralmente denominador pareado ou atribuir discrepâncias a uma configuração específica das máscaras.
- Matriz de média de mean_difference (sintético − original), n de réplicas válidas limpas e n positivo contaminado (200 válidas contaminadas em cada célula):
| Bloco | Escala | Média limpa | n limpa | Média contaminada | n positivo contaminado |
|---:|---|---:|---:|---:|---:|
| 5 | M5 | 0.000690270 | 200 | 0.001064401 | 155 |
| 5 | M15 | 0.015085293 | 44 | 0.000920065 | 166 |
| 5 | M30 | — | 0 | 0.000866457 | 164 |
| 5 | M60 | — | 0 | 0.000659941 | 152 |
| 5 | M120 | — | 0 | 0.000693736 | 156 |
| 15 | M5 | 0.000495507 | 200 | 0.004159012 | 189 |
| 15 | M15 | 0.000773533 | 200 | 0.001295603 | 196 |
| 15 | M30 | 0.000341541 | 200 | 0.001153372 | 197 |
| 15 | M60 | — | 0 | 0.000932862 | 190 |
| 15 | M120 | — | 0 | 0.000956457 | 192 |
| 30 | M5 | 0.000091916 | 200 | 0.006951161 | 193 |
| 30 | M15 | 0.000212718 | 200 | 0.001595699 | 189 |
| 30 | M30 | -0.000055354 | 200 | 0.000789435 | 182 |
| 30 | M60 | -0.002152235 | 200 | 0.000505209 | 165 |
| 30 | M120 | -0.010666958 | 11 | 0.000530157 | 170 |
| 60 | M5 | 0.000262537 | 200 | 0.003848735 | 154 |
| 60 | M15 | 0.000561336 | 200 | -0.000021166 | 95 |
| 60 | M30 | 0.000671660 | 200 | -0.000020770 | 100 |
| 60 | M60 | -0.000558398 | 200 | 0.000178924 | 122 |
| 60 | M120 | -0.001806473 | 200 | 0.000133459 | 125 |
| 120 | M5 | 0.000372852 | 200 | 0.002880318 | 127 |
| 120 | M15 | 0.000808065 | 200 | -0.002639093 | 45 |
| 120 | M30 | 0.001065383 | 200 | -0.001932472 | 41 |
| 120 | M60 | 0.001091223 | 200 | -0.000869591 | 54 |
| 120 | M120 | 0.000129751 | 200 | 0.000242145 | 124 |
- M5 contaminadas positivas em média nos cinco blocos, pico bloco 30; 20/25 médias contaminadas positivas, cinco negativas; limpas esparsas bloco 5 M15 e bloco 30 M120 exigem cautela. Sem inferência ou reprodução independente. Próxima ação: publicar matriz e ressalvas no README, verificar e fechar.

### CP-022 — 2026-12-13 — SC-011.6.5 concluída
- Aceite atendido no escopo agregado conforme CP-021a; evidência persistida no commit 9d73f3faa7c5ab2731c8446e0da02bfa6696a0a0. 10.000 registros, 8.655 diferenças definidas, zero inconsistências nos critérios aplicáveis; 977 divergências de médias marginais em populações potencialmente distintas não constituem teste válido de diferença pareada. Lacuna de contagem pareada preservada.
- README §14.12.8 publicado e conferido, commit e1c23e5761da86dda337da73b53ea966be48e8e4, blob 3fba19e3e3480a23cf8c092fee543d09039b5743. Documentação reconciliada. Sem alteração de scripts/dados, recálculo ou reprodução independente.
- Cursor SC-011.6.6 PENDENTE: max_positive_run_ratio exclusivamente; mesmas entradas e critérios CP-014/015, confirmar definição e população válida antes de aplicar testes de consistência. SC-011.6: 5/8 subunidades concluídas; SC-011: 5/6 unidades principais. Nenhuma tarefa ativa.

### CP-023 — 2026-12-13 — início SC-011.6.6
- EM EXECUÇÃO: exclusivamente max_positive_run_ratio; entradas e critérios CP-014/015 e cursor canônico; confirmar definição e população válida no script, agregar com peso igual por réplica válida, conferir chaves, cobertura, contagens e consistência aplicável a 1e-9. Sem recálculo.
- Próxima ação: conferir blobs e processar CSVs programaticamente; persistir evidência antes do README.

### CP-023a — SC-011.6.6 — DOCUMENTAÇÃO PENDENTE
- Agregação JavaScript de CSVs versionados CP-015, blobs conferidos; definição no script blob 1141a7483a44f87b0f66392ee0dbef08994542b1: maior sequência contígua de sinais +1 dividida por w−1, zero quando ausente; finita em todas as janelas. Peso igual por réplica válida; diferença sintético − original, tolerância 1e-9. Contagens e testes: {"n":10000,"empty":1345,"dup":0,"coverage":0,"valid":0,"mean":0,"range":0,"missing":0,"coverageDup":0,"maxResidual":1.000053989272387e-12,"coverageMissing":0,"coverageInvalid":0}. Cobertura ALL_SCALES excluída da matriz por escala. Sem recálculo ou reprodução independente.
| Bloco | Escala | Média limpa | n limpa | Média contaminada | n contaminada | n positivo contaminado |
|---:|---|---:|---:|---:|---:|---:|
| 5 | M5 | 0.000899280 | 200 | -0.001145395 | 200 | 9 |
| 5 | M15 | -0.015016234 | 44 | 0.001224715 | 200 | 198 |
| 5 | M30 | — | 0 | 0.001650719 | 200 | 199 |
| 5 | M60 | — | 0 | 0.001403533 | 200 | 199 |
| 5 | M120 | — | 0 | 0.001182952 | 200 | 199 |
| 15 | M5 | 0.000832870 | 200 | -0.004437421 | 200 | 0 |
| 15 | M15 | 0.000685226 | 200 | 0.000393825 | 200 | 161 |
| 15 | M30 | 0.001684793 | 200 | 0.000820589 | 200 | 194 |
| 15 | M60 | — | 0 | 0.000756810 | 200 | 198 |
| 15 | M120 | — | 0 | 0.000699935 | 200 | 200 |
| 30 | M5 | 0.000747977 | 200 | -0.007074180 | 200 | 0 |
| 30 | M15 | 0.000305952 | 200 | 0.000029243 | 200 | 108 |
| 30 | M30 | 0.000492914 | 200 | 0.000379163 | 200 | 163 |
| 30 | M60 | 0.000941536 | 200 | 0.000299329 | 200 | 168 |
| 30 | M120 | 0.007639419 | 11 | 0.000342771 | 200 | 187 |
| 60 | M5 | 0.000351095 | 200 | -0.005211183 | 200 | 10 |
| 60 | M15 | 0.000208415 | 200 | 0.000868768 | 200 | 166 |
| 60 | M30 | 0.000149074 | 200 | 0.000801179 | 200 | 189 |
| 60 | M60 | 0.000143273 | 200 | 0.000309263 | 200 | 169 |
| 60 | M120 | -0.000084197 | 200 | 0.000344288 | 200 | 194 |
| 120 | M5 | 0.000094724 | 200 | -0.007068737 | 200 | 26 |
| 120 | M15 | 0.000103472 | 200 | 0.000918556 | 200 | 132 |
| 120 | M30 | 0.000173801 | 200 | 0.000692013 | 200 | 133 |
| 120 | M60 | 0.000170629 | 200 | 0.000337662 | 200 | 144 |
| 120 | M120 | 0.000178502 | 200 | 0.000274237 | 200 | 183 |
- Próxima ação: avaliar aceite, publicar matriz e ressalvas no README, conferir escrita e fechar unidade.

### CP-024 — SC-011.6.6 concluída
- Aceite atendido conforme CP-023a; evidência agregada persistida no commit 5017d2f200799cbaa3134c4e7a4d6d5e6c43737f. 10.000 registros, 8.655 diferenças definidas, zero inconsistências nos critérios conferidos; resíduo máximo 1,000054e-12.
- README §14.12.9 publicado e conferido, commit b4569bb4d7d1493c0c43f47fa80520f3c58484d8, blob 7ec3d1954b37fa028bd98dc952a17a8a55d88652. Documentação reconciliada. Sem recálculo, reprodução independente ou alteração de scripts/dados. Ressalvas de seleção e lacuna de contagem pareada de alternância preservadas.
- Cursor SC-011.6.7 PENDENTE: max_negative_run_ratio exclusivamente, mesmos CSVs e critérios CP-014/015. SC-011.6: 6/8; SC-011: 5/6 unidades principais. Nenhuma tarefa ativa.

### CP-025 — 2026-12-13 — início SC-011.6.7
- EM EXECUÇÃO: exclusivamente max_negative_run_ratio; entradas e critérios CP-014/015 e cursor canônico; confirmar definição e população válida no script, agregar com peso igual por réplica válida, conferir chaves, cobertura, contagens e consistência aplicável a 1e-9. Sem recálculo.
- Próxima ação: conferir blobs e processar CSVs programaticamente; persistir evidência antes do README.

### CP-025a — SC-011.6.7 — DOCUMENTAÇÃO PENDENTE
- Agregação JavaScript dos CSVs CP-015, três blobs conferidos. Definição no script: maior sequência contígua de sinais -1 dividida pelo número de incrementos, zero quando ausente; finita em todas as janelas. Peso igual por réplica válida, sintético − original. Testes: 10.000 registros, 1.345 vazios, 8.655 definidos; zero duplicatas, chaves esperadas ausentes, divergências de cobertura, contagens válidas, limites e consistência de médias a 1e-9; zero duplicatas, chaves esperadas ausentes ou contagens inválidas na cobertura por escala. Resíduo máximo 1.0000493272030453e-12. ALL_SCALES excluída.
| Bloco | Escala | Média limpa | n limpa | Média contaminada | n contaminada | n positivo contaminado |
|---:|---|---:|---:|---:|---:|---:|
| 5 | M5 | -0.001334563 | 200 | -0.000939297 | 200 | 21 |
| 5 | M15 | -0.016233766 | 44 | -0.000287099 | 200 | 66 |
| 5 | M30 | — | 0 | -0.000033430 | 200 | 93 |
| 5 | M60 | — | 0 | 0.000023851 | 200 | 100 |
| 5 | M120 | — | 0 | -0.000057235 | 200 | 84 |
| 15 | M5 | -0.001301951 | 200 | 0.000931126 | 200 | 150 |
| 15 | M15 | -0.000934781 | 200 | -0.000577584 | 200 | 20 |
| 15 | M30 | -0.001575676 | 200 | -0.000495776 | 200 | 16 |
| 15 | M60 | — | 0 | -0.000437100 | 200 | 15 |
| 15 | M120 | — | 0 | -0.000382289 | 200 | 17 |
| 30 | M5 | -0.000959862 | 200 | 0.001858240 | 200 | 158 |
| 30 | M15 | -0.000666658 | 200 | -0.000252428 | 200 | 68 |
| 30 | M30 | -0.000479517 | 200 | -0.000548163 | 200 | 14 |
| 30 | M60 | -0.000536806 | 200 | -0.000493126 | 200 | 8 |
| 30 | M120 | -0.001480138 | 11 | -0.000353262 | 200 | 8 |
| 60 | M5 | -0.000699529 | 200 | 0.001902800 | 200 | 138 |
| 60 | M15 | -0.000502246 | 200 | -0.000047527 | 200 | 101 |
| 60 | M30 | -0.000332374 | 200 | -0.000453324 | 200 | 49 |
| 60 | M60 | 0.000044595 | 200 | -0.000436829 | 200 | 14 |
| 60 | M120 | 0.000068952 | 200 | -0.000284638 | 200 | 13 |
| 120 | M5 | -0.000526499 | 200 | 0.004461413 | 200 | 156 |
| 120 | M15 | -0.000505656 | 200 | 0.001729827 | 200 | 144 |
| 120 | M30 | -0.000205949 | 200 | -0.000321086 | 200 | 79 |
| 120 | M60 | 0.000008819 | 200 | -0.000404459 | 200 | 53 |
| 120 | M120 | -0.000036166 | 200 | -0.000114162 | 200 | 58 |
- M5 limpas negativas em todos os blocos; contaminadas negativas no bloco 5 e positivas nos demais, máximo no 120. Seis médias contaminadas positivas e 19 negativas. Grupos limpos esparsos (44 e 11 réplicas) e seleção limitam interpretação. Sem recálculo ou reprodução independente. Próxima ação: publicar matriz e ressalvas no README e conferir escrita.

### CP-026 — SC-011.6.7 concluída
- Aceite atendido conforme CP-025a, evidência persistida no commit 63ebadf1fb78ff6c3585b80b7ac6946c38c36241. 10.000 registros, 8.655 diferenças definidas, zero inconsistências nos critérios conferidos; resíduo máximo 1,000049e-12.
- README §14.12.10 publicado e conferido, commit 23dc02d3fd8a3e9cefd1d5c3d534c755c6b19af2, blob e6ca3f2e851cdeafb7b56fdb7da01d01aa219ab2. Documentação reconciliada; sem recálculo, reprodução independente ou alteração de scripts/dados.
- Cursor SC-011.6.8 PENDENTE: reconciliação final conforme CP-014, conferir documentação e lacunas sem repetir auditoria. SC-011.6: 7/8; SC-011: 5/6 unidades principais. Nenhuma tarefa ativa.

### CP-027 — início SC-011.6.8
- EM EXECUÇÃO: reconciliação documental final conforme CP-014 e CP-026, sem repetir auditoria; conferir README §§14.12.1–10, lacunas e critérios SC-009/010; entradas versionadas conforme cursor. Próxima ação: confrontar registros e documentar decisão.

### CP-028 — 2026-12-13 — SC-011.6.8, SC-011.6 e SC-011 concluídas
- Aceite CP-014 atendido por reconciliação documental: README §§14.12.1–10 e checkpoints correspondentes localizados, cobertura e oito métricas documentadas; status geral desatualizado corrigido e §14.12.11 publicada no commit 22edce91e6867dbc244639c3aaa75b3b6d8d064b, blob bf0817134b9c98414c9af90d3d46b27b64846701, leitura confirmada.
- SC-009/010 permanecem REGISTRADAS: log/comando integral e verificação histórica de junções não recuperados (CP-004); interpretação histórica integral não recuperada (CP-006). Resumos verificados suprem lacunas para SC-011, sem equivaler a reprodução. Lacuna de contagem pareada de alternância preservada. Sem recálculo ou alteração de scripts/dados.
- SC-011.6: 8/8; SC-011: 6/6. Documentação reconciliada. Próxima ação única SC-012 PENDENTE: especificar reprodução independente conforme backlog, sem execução.

### CP-029 — início SC-012.1
- EM EXECUÇÃO: inventário das entradas e dependências diretas da reprodução independente. SC-012 subdividida em .1 manifesto de entradas e dependências; .2 ambiente, seed e reconstrução independente; .3 invariantes, tolerâncias e critérios de comparação; .4 reconciliação e manifesto de lotes. Apenas .1 ativa. Aceite .1: identificar caminhos, blobs e papéis de entradas efetivamente consumidas, saídas de referência e código, registrando lacunas sem executar pipeline. Próxima ação: inspeção estática do script e dependências diretas.

### CP-030 — SC-012.1 concluída — manifesto de entradas
- Inspeção estática do script blob 1141a7483a44f87b0f66392ee0dbef08994542b1 e metadados de quatro diretórios via GitHub na branch main. Caminhos relativos a statistical_candles/; oito entradas efetivamente consumidas:
| Caminho | Blob Git | Bytes | Papel |
|---|---|---:|---|
| data/processed/m1.parquet | 9fd32720f1780fc8654d37c51212a9ee995277f1 | 2482046 | close, datetime; incrementos e segmentos |
| data/processed/window_index/m5.parquet | 0b022de352cba94d85d67b52f92551175a00e024 | 3436650 | start_index M5 |
| data/processed/window_index/m15.parquet | 7aa57f9cb8dc61f0202b8c421b48838b68627af3 | 3403696 | start_index M15 |
| data/processed/window_index/m30.parquet | dc0a57079aec247ab3e3cd111bf38f822e924f5a | 3366172 | start_index M30 |
| data/processed/window_index/m60.parquet | 49bc0fc67b1afd102c33ef4e0b22bf743b4a0fc1 | 3295415 | start_index M60 |
| data/processed/window_index/m120.parquet | 729226b14b610a35dfdfa6ad900c2f4dcd27909b | 3142113 | start_index M120 |
| data/analysis/multiscale_features.parquet | 95eb4ec3d7d1bdfeb81f7b06839d56a063713b52 | 86172572 | start_index, scale; seleção de inícios comuns |
| data/analysis/null_models/block_shuffle_replicates.csv | e4d3eb926d0a56b334f8ba3f3dfe6c78f98a9a48 | 3323520 | metadados esperados por bloco/réplica |
- Referências de comparação (não entradas do cálculo): data/analysis/null_models/block_boundary_contamination_coverage.csv, blob 8170d976e9e444325d9bb9729e7e31ff1c7508f0, 730997 bytes; block_boundary_contamination_metrics.csv, blob 79cc9787f207d5ae1d56a34a5ac393289b58b8d5, 10817040 bytes. Concordam com cursor CP-028. Código de referência: src/analysis/audit_block_boundary_contamination.py, blob acima; imports pathlib, numpy, pandas; backend Parquet necessário, versão a fixar em .2. Não há import de módulos locais no script.
- Aceite .1 atendido no escopo de inventário: metadados Git conferidos, não conteúdo binário, esquema real ou hashes recalculados localmente; verificar bytes, colunas e tipos antes de SC-013. Não se afirma ambiente histórico recuperado. README dispensado nesta unidade exclusivamente operacional de inventário; consolidar especificação científica em .4. Sem alteração de dados/scripts ou execução.
- SC-012: 1/4; próxima ação única .2 PENDENTE: ambiente, seed, ordem de consumo RNG e algoritmo independente.

### CP-031 — início SC-012.2
- EM EXECUÇÃO: especificar ambiente, seed, ordem de consumo RNG e algoritmo independente, sem execução. Entradas CP-030 e script de referência. Aceite: versões alvo explícitas (distintas de versões históricas não comprovadas), sequência determinística e algoritmo alternativo definido para cobertura e oito métricas, com lacunas registradas. Próxima ação: localizar registros de ambiente e conferir código.

### CP-032 — SC-012.2 concluída (especificação)
- .python-version blob 24ee5b1be9961e38a503c8e764b7385dbb6ba124 indica 3.13; pyproject.toml blob 5374f7fa3cf89d95708f79a03a9dc087cc279504 declara mínimos NumPy 2.5.5, pandas 3.1.2, PyArrow 26.0.1. Ambiente alvo escolhido: CPython 3.13.0, essas versões exatas, Linux x86_64; não comprovado como histórico nem instalado. Disponibilidade e compatibilidade exigem pré-verificação; falha bloqueia execução até revisão explícita. Lock transitivo e plataforma efetiva devem ser registrados antes de SC-013.
- Algoritmo separado especificado: RNG único seed 20261215, confirmar PCG64, mesma ordem bloco/réplica/segmento e chamadas permutation somente para múltiplos blocos; fronteiras por indicadores e prefixos, oito métricas por varredura/prefixos, contagem pareada adicional para alternância, saída separada. Metadados iguais não provam identidade de fronteiras. Preservar estado RNG nos lotes. Sem execução.
- Evidência: README §14.12.12, commit d8aab2e173521219d886686776fe997d548d39df, blob bcbbb91d638bf69de1cfc79d95ed0803b57f55f4, releitura confirmada. Aceite de especificação .2 atendido; nenhuma alteração de scripts/dados. SC-012: 2/4. Próxima ação única .3 PENDENTE: invariantes, tolerâncias e critérios de comparação.

### CP-033 — início SC-012.3
- EM EXECUÇÃO: fixar invariantes, tolerâncias e critérios de comparação antes da reprodução. Entradas CP-030/032, script e CSVs de referência; conferir esquemas e precisão de exportação por inspeção, sem recálculo. Aceite: regras exatas, tolerâncias justificadas por classe de campo, tratamento de ausências e discrepâncias, critérios de aprovação e limites de interpretação documentados.

### CP-034 — SC-012.3 concluída (especificação)
- Blobs dos CSVs e script conferidos conforme CP-030; cabeçalhos e exportação %.12f inspecionados. Critérios pré-especificados: chaves/inteiros/máscaras/metadados exatos; 6.000 linhas cobertura e 80.000 métricas, 91.313 inícios por escala; invariantes de segmentos, fronteiras, cobertura, métricas, populações válidas e casos sintéticos. Comparação de todos os campos reais por erro absoluto <= 1e-9 + 1e-12*|referência|; fechamento interno de taxas por janela 1e-12 absoluto. Justificativa operacional baseada em precisão de exportação e tolerância anterior; não garantia universal. Ausência de discrepâncias inexplicadas exigida; congelar critérios, registrar e investigar falhas sem ajuste retrospectivo silencioso.
- README §14.12.13 publicado, commit 78472a137aea7a1ead1a0c0619eb03f1069120c7, blob 8dcc86b2544c9cdcf0e4cf577faf7ff29b85aaf8, releitura confirmada. Aceite de especificação .3 atendido; sem reprodução, alteração de scripts/dados ou validação empírica do limiar. SC-012: 3/4. Próxima ação única .4 PENDENTE: reconciliar especificação, fixar lotes, estados RNG e critérios de retomada; manter gate de execução.

### CP-035 — início SC-012.4
- EM EXECUÇÃO: reconciliar CP-030/032/034 e fixar manifesto de lotes, continuidade RNG e critérios de retomada, sem execução. Gate de ambiente e entradas permanece obrigatório.

### CP-035a — SC-012.4 — DOCUMENTAÇÃO PENDENTE
- Reconciliação documental CP-030/032/034 e README §§14.12.12–13; inspeção estática confirma blocos 5,15,30,60,120, réplicas 1–200 e seed 20261215. Manifesto operacional pré-fixado: 50 lotes L01–L50, dez réplicas consecutivas por lote. Para b=0..4 na ordem dos cinco blocos e j=0..9, ID L(10b+j+1) com dois dígitos, intervalo inclusivo [10j+1,10j+10]. Cada lote espera 60 linhas de cobertura e 800 de métricas; totais 6.000 e 80.000. Granularidade operacional escolhida, não alteração científica; custo não medido.
- Gate G0 antes de qualquer réplica: conferir oito entradas, dois CSVs de referência e script pelos blobs CP-030; validar bytes/esquemas, ambiente alvo CP-032, disponibilidade e lock transitivo, plataforma, PCG64, código independente versionado, casos sintéticos CP-034 e diretório de saída separado. Registrar comandos, versões e hashes; falha bloqueia, sem substituição silenciosa. G0 não executado.
- Cada lote conserva estado completo PCG64 pré/pós, serializado sem perda de inteiros, hash do estado, hash das ordens por réplica/segmento (codificação canônica documentada antes de executar), hashes dos insumos/código/ambiente e saídas, intervalo, contagens, discrepâncias e máximos de erro conforme CP-034. Sem reseed entre blocos; L01 começa no estado inicial da seed; demais usam exclusivamente estado pós do antecessor confirmado. Nenhum consumo aleatório externo. Registrar saídas e manifesto duráveis antes de confirmar lote; verificar leitura e hashes. Se interrompido ou falho, preservar tentativa, reiniciar lote inteiro desde estado pré confirmado, não avançar RNG nem concatenar duplicatas. Comparação por chaves e critérios congelados CP-034; só confirmar lote sem falhas ou discrepâncias inexplicadas. Consolidar união disjunta dos 50 lotes e conferir totais e chaves globais; nenhum lote executado.
- Próxima ação: publicar especificação no README §14.12.14, verificar e fechar SC-012; SC-013 começa exclusivamente por G0. Não afirmar viabilidade do ambiente, reprodução ou identidade histórica das fronteiras.

### CP-036 — SC-012.4 e SC-012 concluídas (especificação)
- Manifesto e critérios de retomada CP-035a persistidos no commit 099348856ecff16db53299342024868ac27640fe; README §14.12.14 publicado e relido, commit 9ab9c1e396ec7169404d93ab5396b622fb0a45b5, blob b0fc417074ff3e07bdb6cfde9c2f4a1d299c77d2. Documentação reconciliada; SC-012 4/4. Critérios CP-034 e entradas CP-030 preservados. A escolha de dez réplicas por lote é operacional; custo não aferido.
- Próxima ação única SC-013.G0 PENDENTE: registrar início e verificar ambiente, entradas, código independente versionado, casos sintéticos e saída separada conforme CP-035a; subdividir G0 se necessário. Nenhuma réplica antes da aprovação do gate. Ambiente alvo não validado, nenhuma reprodução, nenhum resultado empírico novo, nenhuma alteração de dados/scripts. L01–L50: 0/50 confirmados.

### CP-037 — início da intervenção operacional de eficiência computacional
- Autorizada pelo usuário antes de SC-013.G0: formalizar diretriz permanente em AGENTS.md, critérios técnicos no README e gate de equivalência/benchmark em G0. Nenhuma execução científica, alteração de tolerâncias, dados ou scripts. SC-013.G0 permanece pendente; L01–L50 não iniciados. Documentação pendente até releitura e fechamento.

### CP-038 — intervenção operacional de eficiência computacional concluída (diretriz)
- AGENTS.md atualizado e relido, commit 42d13ee378dd9c64d2925a15dabfa367a5c68d91, blob 7fdb2f1ba8bedb3d614ecc79caba4c750f25cbb5; README §14.12.15 publicado e relido, commit 91e9d515d578e83974d8bf16acfe405ce72a18d1, blob bd2943380b74746d20f84208987e599f4a9bc392. Documentação reconciliada. Preservados critérios CP-034, entradas CP-030 e manifesto CP-035a. Arquitetura candidata com coordenador RNG único e workers determinísticos; dimensionamento por CPU/RAM, baseline serial, benchmark e equivalência obrigatórios antes da adoção de configuração paralela; serial validado como alternativa justificada. Sem ganho medido, implementação ou testes realizados. Nenhum dado, script ou método científico alterado.
- Próxima ação única SC-013.G0 PENDENTE, agora inclui gate de eficiência conforme README §14.12.15; subdividir G0 conforme dependências, antes de L01. Ambiente alvo ainda não validado; L01–L50 0/50 confirmados. Nenhuma execução científica nova.

### HC-001.1 — início da reorganização de contexto (CP-038 congelado)
- Autorização do usuário: implementar incrementalmente a proposta de governança/harness engineering, medir qualidade de continuidade e economia de contexto, usar infraestrutura mínima. Etapas: .1 inventário e referência; .2 compactação e arquivo; .3 síntese científica rastreável; .4 índice/decisões sob demanda; .5 verificadores essenciais; .6 teste independente de retomada e aceite. Sem execução científica; nenhuma mudança de método, entradas ou tolerâncias. SC-013.G0 suspensa até aceite. Documentação pendente durante migração.
- Referência anterior: commit 636626046d9743cdab6fcc3ccc77e912830b9451; blobs AGENTS 7fdb2f1ba8bedb3d614ecc79caba4c750f25cbb5, estado 4412b4114034a7d39893201b29401058f439cf9a, README bd2943380b74746d20f84208987e599f4a9bc392. Inventário de entrada: 6516, 61634 e 91538 bytes, respectivamente. Medir bytes efetivamente entregues ao modelo e, quando disponível, tokens reais com tokenizer identificado; não confundir tamanho armazenado com contexto consumido. Avaliar erros de retomada, omissões, retrabalho e qualidade por critérios objetivos, não só economia de tokens.

### HC-001.1 — concluída: inventário e referência verificados
- Referência pré-migração 636626046d9743cdab6fcc3ccc77e912830b9451 recuperável: leitura por intervalo dos três arquivos confirmou os blobs registrados no início. Histórico pré-migração após o delimitador canônico é prefixo literal do histórico atual; 48 registros CP preservados. Leitura programática integral restrita à operação de migração, sem emitir histórico no contexto. Nenhuma mudança de dados/código/README.
- Baseline de armazenamento: AGENTS 6516 bytes, PROJECT_STATE 61634 bytes, README 91538 bytes. Não equivale a consumo de tokens. Leitura seletiva por intervalo verificada; medir payload comparável após compactação e na retomada independente. Próxima HC-001.2 PENDENTE: persistir início, copiar histórico integral para arquivo versionado com índice de IDs, verificar igualdade e atualizar estado/AGENTS de forma consistente; preferir commit atômico com lease, caso indisponível manter documentação pendente até reconciliação. CP-038 congelado; SC-013.G0 suspensa. HC-001: 1/6.

### HC-001.2 — início
- Compactar PROJECT_STATE.md preservando o arquivo pré-compactação integral por identidade de blob em CHECKPOINTS/LEGACY_CP001_CP038.md; indexar IDs e linhas, manter backlog e restrições vigentes acessíveis. Atualizar AGENTS.md e estado em commit atômico com verificação de head; não iniciar ciência. Aceite: arquivo histórico idêntico, cursor coerente, redução de bytes mensurável, README e árvore de dados/código inalterados.

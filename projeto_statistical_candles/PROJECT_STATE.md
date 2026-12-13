# Statistical Candles — estado operacional
Atualizado em 2026-12-13.

## Protocolo obrigatório de retomada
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
Recuperar a interpretação já consolidada da auditoria de fronteiras e delimitar a reprodução independente, usando os CSVs existentes e o script statistical_candles/src/analysis/audit_block_boundary_contamination.py. Caso o registro anterior não seja recuperável, extrair somente os resumos necessários à decisão, sem repetir o pipeline. Quantificar cobertura limpa e diferenças pareadas por escala/bloco apenas na medida necessária para verificar as conclusões. Decidir sobre modelo alternativo somente após esse marco. Registrar resultado aqui e atualizar a seção científica pertinente do README.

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
| SC-011 | Recuperar e fixar evidências de SC-009/010 | SC-008 | PENDENTE | Registrar fonte, resultados por bloco/escala, cobertura limpa, diferenças pareadas e lacunas; se registro indisponível, extrair apenas resumos faltantes dos CSVs, sem reexecutar pipeline |
| SC-012 | Especificar reprodução independente | SC-011 | PENDENTE | Fixar versões, entradas, ambiente, seed, algoritmo independente, invariantes, tolerâncias numéricas justificadas e critérios de comparação antes de executar |
| SC-013 | Executar reprodução independente delimitada | SC-012 | PENDENTE | Registrar comando, ambiente, hashes, resultados e discrepâncias; conferir cobertura e métricas pareadas conforme protocolo; nenhuma discrepância inexplicada para declarar reprodução bem-sucedida |
| SC-014 | Consolidar sensibilidade e limitações | SC-013 | PENDENTE | Comparar grupos limpos/contaminados e cobertura por escala/bloco; explicitar seleção, casos sem janelas limpas, dependência e limites de interpretação; registrar quais conclusões resistem |
| SC-015 | Decidir necessidade de nulo alternativo | SC-014 | PENDENTE | Decisão justificada por evidência; se necessário, especificar hipótese, propriedades preservadas/destruídas e critérios de validação; se não, justificar encerramento |
| SC-016 | Implementar e validar alternativa, se aprovada | SC-015 | PENDENTE | Somente se SC-015 autorizar; protocolo e resultados versionados; caso contrário marcar NÃO APLICÁVEL |
| SC-017 | Consolidar documentação científica | SC-015, SC-016 | PENDENTE | README atualizado com resultados, limitações, decisão e links; SC-016 concluída ou não aplicável; próximo marco definido |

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

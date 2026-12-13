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

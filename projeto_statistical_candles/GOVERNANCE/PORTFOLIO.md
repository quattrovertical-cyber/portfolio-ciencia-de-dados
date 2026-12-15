# Política de reprodução, publicação e preservação

Aprovada em 15/12/2026. O Statistical Candles é uma investigação experimental e um portfólio de Ciência de Dados com perspectiva de produção. A arquitetura abaixo é o destino aprovado. A implantação segue o [plano MIG-01](MIG_01.md) e o [cursor](PROJECT_STATE.md). Nenhuma decisão de armazenamento modifica a receita científica.

## Compromissos

1. Um avaliador deve conseguir entender a pergunta, inspecionar a implementação, preparar o ambiente, reproduzir o método e confrontar resultados com referências publicadas. A reprodução exata depende do acesso às mesmas entradas e versões.
2. Uma sessão web deve recuperar decisões e justificativas, hipóteses abertas, evidências favoráveis e negativas, limitações, dependências e próxima tarefa. O GitHub é a fonte oficial dessas informações. O histórico de conversa é complementar.
3. O computador do pesquisador conserva o acervo integral das execuções, inclusive falhas, tentativas parciais, retomadas e originais coexistentes com consolidados. A recuperação após perda física depende de cópia independente verificada. Hashes permitem conferir identidade, mas não restauram bytes.

## Critério de seleção

Perguntar se o item é necessário para reproduzir o método, sustentar ou avaliar um achado, ou retomar a investigação. Se qualquer resposta for positiva, publicar o conteúdo suficiente e verificável. Quando o original for volumoso, fornecer código, especificação e síntese rastreável, explicitando o que exige acesso local. Classificar pela função e pelo conjunto da rodada, inclusive quando milhares de arquivos pequenos formam a massa de dados.

| Material | GitHub e clone | Acervo local integral |
|---|---|---|
| Método | Código vigente, testes, fixtures redistribuíveis, extratores, ambiente, lock e instruções | Ambiente de execução e saídas geradas |
| Configuração | Receita congelada, sementes, hiperparâmetros, transformações, critérios e versões | Configuração efetiva completa por tentativa |
| Dados | Dicionário, aquisição e preparação, cobertura, exclusões e identidades | Fontes brutas, dados tratados, features e alvos |
| Aprendizado | Relatórios de ajuste e calibração, comparativos, tabelas compactas e figuras | Pesos de cada ajuste, previsões individuais, curvas e métricas detalhadas |
| Operação | Relatório por rodada, falhas, recursos, retomadas e manifesto compacto | Logs extensivos, checkpoints, intermediários, réplicas e consolidados |
| Legado | Código e dependências necessários à reprodução, achados, limitações e razões do encerramento | Evidências completas e scripts dispensáveis após análise individual |

Exemplo de aplicação. Uma calibração que gera 30 GB conserva os 30 GB localmente. Publicar a especificação, o procedimento executável, os critérios, as alternativas testadas, a comparação com referências, a decisão, a incerteza e os identificadores das fontes. Se for preciso um parâmetro aprendido para reproduzir a inferência, fornecer uma forma autorizada de obtê-lo ou reconstruí-lo e delimitar o que pode ser demonstrado.

## Organização pretendida

Caminhos relativos à raiz do projeto. Criar diretórios somente quando houver conteúdo. Evitar cópias concorrentes da mesma especificação.

- README orienta o avaliador. AGENTS e GOVERNANCE preservam o protocolo, os índices e o estado. METHODOLOGY e PREDICTIVE_PIPELINE continuam como referências científicas.
- documentation/{architecture,methodology,reproduction}/ recebe material complementar e instruções de reprodução conforme necessário.
- experiments/exploratory/ reúne README, src/ e documentation/ da exploração encerrada. Manter o código isolado do pipeline vigente, inclusive com instruções para localizar as entradas históricas.
- statistical_candles/src/ concentra a implementação e src/extract/ os extratores versionados. tests/ e configs/ sob statistical_candles/ recebem testes e configurações reutilizáveis.
- statistical_candles/reports/<etapa>/<run_id>/ reúne os resultados publicados. A síntese de etapa fica um nível acima da rodada. Reservar reports/exploratory/ para resultados históricos compactos.
- statistical_candles/artifacts/ é exclusivamente local. Ramos previstos incluem raw/, processed/, features/, exploratory/ e predictive/. O mapa físico deve distinguir análise integrada reutilizável, exploração arquivada e scripts auxiliares, sem colisões. Não aplicar automaticamente mapas anteriores.

## Contrato de reprodução

Registrar fornecedor, instrumento, intervalo, fuso e semântica dos timestamps, exportação, esquema, unidades, ordenação, duplicatas, lacunas, fronteiras e hashes. Indicar restrições de acesso e redistribuição. Documentar versão do código, ambiente, dependências, comandos na ordem de execução, entradas, saídas, recursos, critérios de validação e resultados esperados. Sinalizar instruções históricas. Não expor credenciais, caminhos pessoais ou dados sem permissão.

Distinguir reprodução com a base original, repetição metodológica com dados equivalentes e demonstração funcional com amostra pública ou sintética. Indicar quais foram efetivamente verificadas. Fixtures não validam desempenho de mercado. Preservar resultados negativos e lacunas de origem.

## Conteúdo publicável de uma rodada

Nomes ilustrativos. Reunir seções curtas em um documento quando isso reduzir duplicação. Referenciar especificações comuns pela versão efetiva. Para cada rodada relevante, inclusive FAIL ou BUDGET_STOP, registrar o que existe e identificar ausências.

- specification.md descreve pergunta, versões, condições, comparadores, critérios prévios e orçamento.
- operational.md identifica etapa, run_id, tentativas, intervenções, recursos medidos, CPU e tempo decorrido separados, validações, falhas e estado final.
- results.md registra suporte, exclusões, métricas, incerteza, resultados negativos e limites. calibration.md e comparisons.md detalham ajustes e comparações quando pertinentes. Separar seleção e avaliação, IS e OOS, respeitando dependência temporal.
- metrics.parquet e figures/ contêm apenas tabelas e visualizações necessárias à avaliação. Informar denominadores, unidades, agregação e filtros.
- manifest.parquet liga cada síntese às fontes por identificador, caminho relativo, versão, SHA-256, bytes, esquema e contagens aplicáveis. Se necessário, referenciar por hash um inventário detalhado local. Registrar versão do extrator e método.
- scientific_report.md integra rodadas por etapa, confronta hipóteses com evidências e explicita decisões, alternativas e perguntas abertas. Um PASS operacional isolado não autoriza conclusão científica.

Extratores determinísticos leem em lotes, validam identidade, mostram progresso real e geram Markdown legível e tabelas compactas Parquet. Preservar a persistência computacional definida em AGENTS. Aplicação retrospectiva sem retreino, após reestruturação. Para rodadas futuras, integrar a documentação operacional ao executor e validar antes de publicar. Não sobrescrever versões aceitas ou preencher medições ausentes por estimativa silenciosa.

## Continuidade

statistical_candles_local é o ambiente principal permanente. Pela web, começar por AGENTS e pelo cursor da main, seguir o TCC proporcional e usar índices e relatórios para aprofundamento. Identificar o que foi relatado, inspecionado, auditado ou reproduzido. Se faltar evidência integral, localizar o run_id e o extrator e executar diretamente no ambiente autorizado quando disponível. Registrar a limitação se indisponível. Nunca inferir uma execução pelo simples fato de existir um arquivo ou uma instrução.

# MIG-01 — plano de execução da reorganização

Plano aprovado em princípio pela decisão arquitetural de 15/12/2026. O mapa arquivo a arquivo e sua execução física aguardam aceite específico. [Política](PORTFOLIO.md) · [Estado vigente](PROJECT_STATE.md) · [Protocolo](../AGENTS.md).

## Como retomar

O cursor é a única fonte de estado. A lista abaixo define trabalho e critérios, sem diário paralelo. Cada ID depende do anterior, salvo indicação explícita. Ao iniciar, registrar ID, pergunta e saída. Ao fechar, vincular evidência e versão no índice de checkpoints, verificar leitura e SHA e atualizar o cursor e seu único TCC com o primeiro item não confirmado. Dividir lotes longos, preservar parciais e retomar pela primeira unidade sem confirmação. Um bloqueio mantém o ID aberto. Reavaliar dependências quando mudar o HEAD ou o inventário.

## Evidência de partida

Medição anterior no clone d67786f, anterior à reorganização. O GitHub em 1254160 continha dez commits adicionais, limitados a oito documentos. A referência local origin/main já alcançou 1254160 na inspeção seguinte. A tentativa de avanço linear não conseguiu criar .git/ORIG_HEAD.lock por falta de permissão. Git Credential Manager 2.9.1 respondeu via Git. Schannel falhou com SEC_E_NO_CREDENTIALS e OpenSSL não validou a cadeia do emissor. Não atribuir a falha a senha ou PATH sem prova. Nenhuma redução de segurança autorizada.

| Conjunto observado | Arquivos | Bytes |
|---|---:|---:|
| Projeto inteiro, incluindo ambiente e caches | 12.612 | 24.286.202.765 |
| Rastreados | 3.489 | 2.128.503.626 |
| Não rastreados visíveis | 9.063 | 22.156.761.594 |
| Ignorados ou fora da listagem | 60 | 937.545 |

Os 9.063 incluem 9.059 da campanha e quatro da extensão. No legado rastreado há 2.688 arquivos em data/, 37 em src/ e cinco documentos. Contagens sobrepostas com o total. Ponteiros LFS passaram na verificação e os cinco insumos do cursor coincidiram por SHA-256. Falta auditoria completa do acervo e confirmação de backup independente. Espaço livre no mesmo volume não comprova proteção.

## A — Reconciliar e inventariar

- **01.1 — Sincronização.** Consultar main real e comparar ancestralidade, alterações por caminho, índice, ignorados e não rastreados. Verificar transporte TLS e permissão de escrita Git no ambiente autorizado. Atualizar apenas por fast-forward sem colisões. Parar em divergência ou risco a outro projeto. Saída exigida é igualdade de HEAD, origin/main e main remota, sem perdas ou staging incidental.
- **01.2 — Inventário.** Enumerar inclusive ocultos, ignorados, falhas, retomadas e históricos. Separar ambiente e caches. Registrar caminho relativo, classe Git, etapa, rodada, tamanho, SHA-256 e metadados aplicáveis em inventário Parquet local. Reconciliar totais e exceções por diretório, inclusive erros de acesso. Publicar apenas resumo e identidade do inventário.
- **01.3 — Integridade.** Comparar bytes reais dos três LFS com OID e tamanho, inclusive CSV bruto. Conferir cinco entradas, plano, recibos, manifestos, 820 folds e 12 consolidados por identidade e contagens. Distinguir hash observado de hash conferido contra uma referência. Registrar diferenças, ausências e duplicações sem eliminar nada. Sem avaliação preditiva.
- **01.4 — Recuperação temporária.** Decisão do pesquisador de 15/12/2026. Para a MIG-01, usar cópia temporária no mesmo volume fora do Git, com manifesto, SHA-256 e restauração amostral isolada. Dispensa de cópia independente e retenção permanente. Risco de perda física aceito. Antes de mover, conferir presença, integridade e delta desde a captura, inclusive eventual limpeza automática do temporário. Se necessário, renovar a proteção antes de prosseguir. Sem transferência externa.

## B — Garantir reprodução e definir o mapa

- **01.5 — Legado.** Cruzar achados com FOUNDATION §13, NULL_MODELS §14, BOUNDARY_AUDIT §14.12 e INDEPENDENT_REPRODUCTION §14.12.21. Classificar individualmente os 37 arquivos por função, imports, comandos e dependências. Preservar versões e código que reproduz evidências. Saída é a matriz achado → fonte → código → entrada → instrução → limite. Ampliar para N2, ou N3 se uma contradição afetar a trajetória.
- **01.6 — Suficiência documental.** Cobrir aquisição, ambiente, execução, interpretação, evidências negativas e encerramento SC-013. Recuperar lacunas a partir das fontes existentes, inclusive SC-009/010, marcando as irrecuperáveis. Consolidar conclusões exploratórias e revisar localizadores sem antecipar relatórios PRED-05. Validar que uma sessão web consegue explicar decisões e localizar evidências.
- **01.7 — Mapa definitivo.** Associar cada origem a destino e ação (manter, publicar síntese, mover localmente, retirar apenas do índice). Incluir históricos, logs, configurações, código, referências internas e caminhos embutidos. Testar unicidade sem distinção de caixa, comprimento de caminhos Windows, espaço, permissões, exclusões e reversão. Projetar regras restritas ao projeto, sem ignorar Parquet em geral.
- **01.8 — Aceite físico.** Apresentar versão e hash do mapa, totais, exceções, proteção comprovada, mudanças previstas no índice e procedimento de retorno. Aguardar aceite explícito antes de mover ou desversionar. Se mudar o conjunto aprovado, reconciliar o delta antes de prosseguir.

## C — Implantar somente após aceite

- **01.9 — Proteção.** Aplicar ignore restrito a artifacts/, revisar as três regras LFS e testar casos positivos e negativos, inclusive relatórios Parquet e código. Conferir índice por caminho. Não usar adição global.
- **01.10 — Transferência.** Por lote aprovado, copiar sem sobrescrever, conferir SHA-256, bytes, contagens e leitura, registrar correspondência e preservar originais até confirmação. Em erro, parar, manter ambas as cópias e recuperar a partir do último lote confirmado. Não executar limpeza irreversível.
- **01.11 — Versionamento.** Retirar somente os caminhos aprovados do índice preservando bytes locais. Reorganizar documentação e fontes reprodutivas. Revisar diff completo, ausência de massas publicadas e escopo do portfólio antes de commit e sincronização. Preservar histórico e objetos LFS.
- **01.12 — Referências e validação.** Adaptar caminhos e instruções, conferir imports, links, manifestos históricos via mapa e execução funcional proporcional autorizada. Validar clone limpo e acesso local, sem retreino. Confirmar totais, hashes e estado Git. Após concluir e validar a reorganização e a reconciliação documental e operacional, conferir o caminho exato do temporário registrado em 01.4 e seu conteúdo. Excluir exclusivamente a cópia temporária, a amostra restaurada e seu manifesto temporário, conforme autorizado. Verificar e registrar o descarte. Preservar originais, acervo definitivo, inventário de 01.2 e histórico Git.

## Depois da reestruturação

Somente com nova unidade definida no cursor, especificar extratores, validar em amostra e produzir documentação retrospectiva por rodada, começando pela reconciliação de PRED05_WFA_20261215_02. Preservar BUDGET_STOP e retomada. Separar aceite operacional, extração de resultados e interpretação científica. Planejar integração prospectiva, revisão do teto de CPU e retirada do adaptador em unidades próprias. Sem autorização implícita para cluster, treinamento ou mudança de critérios.

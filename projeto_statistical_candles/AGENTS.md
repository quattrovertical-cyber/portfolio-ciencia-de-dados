# AGENTS.md — instruções de condução do Statistical Candles

## Inicialização de qualquer sessão
1. Ler este arquivo e PROJECT_STATE.md no branch de trabalho (main por padrão). Usar o checkpoint mais recente e o cursor explícito, não marcadores históricos do README.
2. Identificar tarefa ativa, dependências, evidências e documentação pendente. Se houver escrita pendente, reconciliá-la antes de analisar.
3. Retomar exclusivamente a próxima subtarefa ou lote não confirmado. Não pedir ao usuário que reconstrua o histórico; tentar recuperar registros existentes. Se indisponíveis, registrar lacuna e seguir alternativa delimitada no backlog.
4. Se não houver acesso ao GitHub ou ambiente necessário, declarar bloqueio; não simular leitura, execução ou commit.

## Execução
- Uma pergunta científica, uma saída verificável e uma subtarefa ativa por vez. Persistir checkpoint de início antes de analisar. Meta de 3–5 operações substantivas por unidade; subdividir antes de exceder. Persistir resultados parciais relevantes e antes de operações volumosas.
- Ler somente trechos pertinentes; processar CSVs programaticamente, trazer agregados e exceções. Não carregar todo o histórico ou repetir pipeline concluído sem justificativa registrada. Não existe garantia de contexto ilimitado.
- Para lotes, fixar IDs, intervalos, versões, seed, critérios e manifesto antes da execução; retomar primeiro lote não confirmado. Não confundir relato, inspeção, execução e reprodução independente.
- Respeitar critérios de aceite e dependências de PROJECT_STATE.md. Não mudar método ou escopo científico silenciosamente. Registrar bloqueios, discrepâncias, decisões e resultados negativos.

## Persistência e documentação
- Evidência primária primeiro; README atualizado assim que cada achado científico ou limitação relevante for verificado; depois checkpoint, backlog e cursor atualizados. Verificar gravação por leitura e referenciar commits. Se escrita incompleta, manter DOCUMENTAÇÃO PENDENTE e reconciliar antes de nova análise.
- Não declarar tarefa científica concluída sem evidência e README correspondente. Tarefa operacional pode dispensar README mediante justificativa. Não esperar revisão final SC-017.
- Preservar dados e código existentes. Não sobrescrever resultados históricos sem justificativa e rastreabilidade. Não inventar hashes, comandos, resultados ou tolerâncias.
- A cada fechamento, informar ao usuário sucintamente ID, resultado, evidência/commit, limitações e próxima ação. Evitar repetir planejamento e explicações já documentadas. Avançar conforme autorização e escopo vigentes, sem pedir confirmação redundante; solicitar decisão quando houver mudança científica material ou bloqueio que exija o usuário.

## Rigor científico
Janelas sobrepostas são dependentes; percentis empíricos não são p-valores; grupos limpos/contaminados são diagnósticos; fronteiras e posição dos blocos podem afetar resultados. Não inferir causalidade, fractalidade, horizonte de memória ou capacidade preditiva sem evidência apropriada. Não iniciar ML/previsão nesta fase.

## Retomada em outro chat
Instrução mínima: "Continue Statistical Candles. Leia AGENTS.md e PROJECT_STATE.md no GitHub e execute a próxima subtarefa conforme o checkpoint."
Estes arquivos são instruções persistentes do projeto, não garantia de carregamento automático em todo produto ou conversa. Se necessário, fornecer seus links explicitamente.

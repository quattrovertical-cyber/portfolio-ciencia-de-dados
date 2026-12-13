# AGENTS.md — instruções de condução do Statistical Candles

## Inicialização de qualquer sessão
1. Ler este arquivo e o bloco CURSOR CANÔNICO de PROJECT_STATE.md (main por padrão; usar leitura por intervalo até FIM DO CURSOR CANÔNICO). Histórico anterior à compactação em CHECKPOINTS/LEGACY_CP000_CP038.md, com intervalos em CHECKPOINTS/INDEX.md; não carregar integralmente salvo migração ou verificação programática justificada. Conferir branch, blob e checkpoint. Consultar histórico por ID apenas quando necessário; nunca executar indicações históricas de próxima ação.
2. Para interpretação científica ou mudança metodológica, recuperar trechos pertinentes de SCIENTIFIC_CONTEXT.md; para navegação sob demanda usar PROJECT_INDEX.md e CHECKPOINTS/INDEX.md. Operações administrativas podem dispensar a síntese quando não necessária. Índices são mapas, não evidências; conferir versões e títulos antes de usar intervalos.
3. Identificar tarefa ativa, dependências, evidências e documentação pendente. Se houver intervenção operacional ou escrita pendente, reconciliá-la antes de analisar. Se cursor e checkpoint divergirem, bloquear avanço.
4. Retomar exclusivamente a próxima subtarefa ou lote não confirmado. Não pedir ao usuário que reconstrua o histórico; tentar recuperar registros existentes. Se indisponíveis, registrar lacuna e seguir alternativa delimitada no backlog.
5. Se não houver acesso ao GitHub ou ambiente necessário, declarar bloqueio; não simular leitura, execução ou commit.

## Execução
- Uma pergunta científica, uma saída verificável e uma subtarefa ativa por vez. Persistir checkpoint de início antes de analisar. Meta de 3–5 operações substantivas por unidade; subdividir antes de exceder. Persistir resultados parciais relevantes e antes de operações volumosas.
- Ler somente trechos pertinentes; processar CSVs programaticamente, trazer agregados e exceções. Não carregar todo o histórico ou repetir pipeline concluído sem justificativa registrada. Não existe garantia de contexto ilimitado.
- Para lotes, fixar IDs, intervalos, versões, seed, critérios e manifesto antes da execução; retomar primeiro lote não confirmado. Não confundir relato, inspeção, execução e reprodução independente.
- Respeitar critérios de aceite e dependências de PROJECT_STATE.md. Não mudar método ou escopo científico silenciosamente. Registrar bloqueios, discrepâncias, decisões e resultados negativos.

## Eficiência computacional e reprodutibilidade
- Planejar eficiência antes de processamentos volumosos: medir baseline serial, identificar gargalos, reutilizar cálculos invariantes, preferir vetorização e batches limitados por memória; considerar workers, memória compartilhada somente leitura ou mapeamento de arquivos quando vantajosos. Não presumir ganho.
- Dimensionar workers por CPU efetivamente disponível, limites de RAM, memória por worker e custo de comunicação; limitar threads internas para evitar sobresubscrição. Registrar ambiente, configuração, tempo de parede, pico de memória, throughput, speedup e eficiência; escolher configuração validada por benchmark comparável, incluindo overhead. Se não houver ganho seguro, usar serial com justificativa.
- Preservar algoritmo científico, entradas, máscaras, ordem de consumo RNG, seed, tolerâncias e chaves. Não distribuir seeds independentes quando a realização original exige RNG único; separar geração aleatória ordenada de cálculo determinístico. Validar equivalência serial/paralela em casos sintéticos e amostra representativa antes de produção, incluindo invariantes, estados RNG e retomada. Não relaxar tolerâncias para acelerar.
- Persistir lotes, resultados e estados de forma verificável; evitar duplicações e concorrência de escrita. Só adotar otimizações após evidência de equivalência e ganho, registrar configuração escolhida e limitações. Revalidar quando mudar código, ambiente ou estratégia. Ver EXPERIMENTS/INDEPENDENT_REPRODUCTION.md §14.12.15 para aplicação inicial à SC-013.

## Persistência e documentação
- Evidência primária primeiro; relatório científico pertinente atualizado assim que cada achado ou limitação relevante for verificado; depois checkpoint, backlog e cursor atualizados. Verificar gravação por leitura e referenciar commits. Se escrita incompleta, manter DOCUMENTAÇÃO PENDENTE e reconciliar antes de nova análise.
- Não declarar tarefa científica concluída sem evidência e relatório científico correspondente. Tarefa operacional pode dispensar alteração científica mediante justificativa. Não esperar revisão final SC-017.
- Preservar dados e código existentes. Não sobrescrever resultados históricos sem justificativa e rastreabilidade. Não inventar hashes, comandos, resultados ou tolerâncias.
- A cada fechamento, informar ao usuário sucintamente ID, resultado, evidência/commit, limitações e próxima ação. Evitar repetir planejamento e explicações já documentadas. Avançar conforme autorização e escopo vigentes, sem pedir confirmação redundante; solicitar decisão quando houver mudança científica material ou bloqueio que exija o usuário.

## Rigor científico
Janelas sobrepostas são dependentes; percentis empíricos não são p-valores; grupos limpos/contaminados são diagnósticos; fronteiras e posição dos blocos podem afetar resultados. Não inferir causalidade, fractalidade, horizonte de memória ou capacidade preditiva sem evidência apropriada. Não iniciar ML/previsão nesta fase.

## Continuidade verificável
- Atualizar CURSOR CANÔNICO junto com o registro operacional ou checkpoint correspondente no mesmo commit; preferir alterações atômicas entre arquivos. Arquivo histórico imutável; novos registros detalhados em CHECKPOINTS/ quando necessários. O bloco inicial deve conter estado, tarefa ativa ou pendente, entradas versionadas, critérios, contexto intelectual indispensável, lacunas, próxima ação e documentação pendente.
- Registrar decisões e justificativas científicas no relatório pertinente quando verificadas; preservar evidências preliminares, alternativas descartadas e limitações no checkpoint ou relatório correspondente. Distinguir fatos, hipóteses e decisões; não transformar relato em reprodução.
- Após cada escrita, reler o conteúdo alterado, conferir SHA e coerência. Antes de iniciar unidade seguinte, garantir persistência e ausência de pendências. Não depender de aviso de limite de conversa.
- Teste de retomada: em sessão nova, sem histórico fornecido pelo usuário, recuperar branch, checkpoint, cursor, entradas, critérios e restrições; comparar com estado persistido sem iniciar análise ou modificar arquivos. Registrar resultado; não declarar teste aprovado apenas por leitura na sessão que fez a alteração.

## Engenharia de contexto
- Recuperar apenas trechos necessários; emitir agregados e exceções de dados volumosos. Orçamentos indicativos: AGENTS 2500 tokens, estado 1500, síntese científica 3000, índice sob demanda 1000. Exceder quando necessário à análise, registrando motivo; não confundir bytes com tokens.
- Medir continuidade operacional e intelectual, omissões, retrabalho e volume efetivamente entregue; priorizar mecanismos mínimos e verificáveis. Preservar liberdade de contestação científica, evidências contraditórias e decisões fundamentadas.

## Retomada em outro chat
Instrução mínima: "Continue Statistical Candles. Leia AGENTS.md e o CURSOR CANÔNICO de PROJECT_STATE.md no GitHub; respeite bloqueios e execute somente a próxima ação autorizada."
Estes arquivos são instruções persistentes do projeto, não garantia de carregamento automático em todo produto ou conversa. Se necessário, fornecer seus links explicitamente.

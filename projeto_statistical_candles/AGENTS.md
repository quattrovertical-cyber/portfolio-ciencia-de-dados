# AGENTS.md — Statistical Candles

## Retomada
1. Ler AGENTS.md e CURSOR CANÔNICO de PROJECT_STATE.md na branch main; conferir branch, blob e checkpoint. Estado vigente exclusivamente no cursor; jamais seguir instruções históricas.
2. Reconciliar escrita pendente ou intervenção ativa antes de ciência; bloquear divergências. Retomar só a próxima unidade/lote autorizado e não confirmado. Recuperar fontes no Git, sem pedir reconstrução ao pesquisador; registrar lacunas e alternativas delimitadas. Sem acesso ou ambiente necessário, declarar bloqueio.
3. Para raciocínio científico, ler trechos relevantes de SCIENTIFIC_CONTEXT.md; localizar fontes pelo PROJECT_INDEX.md e checkpoints pelo CHECKPOINTS/INDEX.md. Conferir versões/títulos; índices e sínteses não substituem evidência. Operações administrativas dispensam contexto científico irrelevante.

## Execução e persistência
- Uma pergunta, uma saída verificável, uma unidade ativa. Registrar início antes de analisar; meta de 3–5 operações substantivas, subdividir antes de exceder. Persistir parciais relevantes antes de trabalho volumoso.
- Evidência primária primeiro, depois relatório científico pertinente a cada achado/limitação, registro operacional e cursor. Atualizar cursor e registro correspondente atomicamente quando possível; verificar leitura, SHA e coerência após escrita. Marcar DOCUMENTAÇÃO PENDENTE até reconciliar; não avançar com pendências incompatíveis.
- Estado é substitutivo: manter situação vigente, dependências, entradas versionadas, critérios, lacunas e próxima ação; detalhes históricos no Git ou checkpoints sob demanda. Não acumular diários no cursor. README é apresentação; decisões e justificativas no relatório pertinente. Preservar evidências negativas, alternativas e contradições. Tarefa operacional dispensa alteração científica com justificativa; não adiar documentação científica até SC-017.
- Não inventar execução, resultados, hashes, comandos ou tolerâncias; distinguir relato, inspeção e reprodução. Não alterar método/escopo silenciosamente, sobrescrever evidências sem justificativa ou repetir pipeline concluído sem necessidade. Solicitar decisão do pesquisador em mudanças científicas materiais ou bloqueios que o exijam; avançar dentro da autorização vigente. Informar fechamento sucinto: ID, evidência, limitações, próxima ação.

## Computação e lotes
- Fixar previamente IDs, intervalos, entradas, versões, seed, critérios e manifesto. Preservar algoritmo, máscaras, chaves, tolerâncias e consumo RNG; coordenador ordenado único quando exigido, workers determinísticos. Persistir lotes e estados verificáveis; evitar duplicação/concorrência de escrita, retomar primeiro lote não confirmado.
- Antes de processamento volumoso: baseline serial, gargalos, invariantes reutilizáveis, vetorização e batches limitados por memória. Considerar workers/memmap/memória compartilhada somente leitura; dimensionar por CPU/RAM efetivas, comunicação e threads internas. Benchmark comparável com overhead: ambiente, configuração, tempo, pico agregado de RAM, throughput, speedup e eficiência. Adotar apenas ganho demonstrado com equivalência serial/paralela (casos sintéticos, amostra representativa, invariantes, estados RNG e retomada); caso contrário serial validado. Revalidar mudanças relevantes. Protocolo detalhado SC-013: EXPERIMENTS/INDEPENDENT_REPRODUCTION.md §14.12.15.

## Rigor e contexto
- Janelas sobrepostas dependentes; percentis empíricos não são p-valores; limpas/contaminadas diagnósticas, sujeitas a seleção e posição de fronteiras/blocos. Não inferir causalidade, fractalidade, horizonte de memória ou previsão sem evidência; ML não autorizado nesta fase. Liberdade de contestar hipóteses com fundamentação e revisão versionada.
- Recuperar seletivamente; processar dados volumosos por código, emitir agregados/exceções. Orçamentos indicativos em tokens: AGENTS 2500, estado 1500, síntese 3000, índice sob demanda 1000; exceder se necessário com justificativa. Medir volume efetivamente entregue, consultas, omissões, retrabalho e qualidade, não confundir bytes e tokens.
- Teste independente: nova sessão sem histórico fornecido, recuperar branch, checkpoint, cursor, entradas, critérios e restrições, comparar com estado persistido sem executar ciência ou modificar arquivos. Registrar evidências; leitura nesta sessão não comprova independência.

Retomada mínima: "Continue Statistical Candles. Leia AGENTS.md e CURSOR CANÔNICO de PROJECT_STATE.md no GitHub; respeite bloqueios e execute somente a próxima ação autorizada." Arquivos não garantem carregamento automático.

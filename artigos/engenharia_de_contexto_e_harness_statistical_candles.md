# Engenharia de contexto e harness de execução para investigações científicas assistidas por IA

## Um estudo de caso reproduzível no projeto Statistical Candles

**Versão:** 1.3 — 13 de dezembro de 2026.  
**Natureza:** estudo de caso técnico, com intervenção iterativa e avaliação documental; não constitui experimento controlado de desempenho de modelos de linguagem.

## Resumo

Projetos científicos conduzidos com agentes de IA ao longo de múltiplas sessões enfrentam um problema de continuidade: a interrupção de uma conversa pode comprometer a recuperação do estado operacional, das decisões metodológicas e da trajetória intelectual. A acumulação indiscriminada de histórico, por sua vez, aumenta o volume de informação a processar e pode favorecer redundância, saturação e repetição de tarefas. Este trabalho documenta a intervenção HC-001 no projeto Statistical Candles, cujo objetivo foi construir uma arquitetura persistente de recuperação contextual e execução verificável, independente da necessidade de o pesquisador reconstruir manualmente conversas anteriores.

A intervenção separou governança, estado corrente, síntese científica, fontes experimentais e histórico versionado; introduziu um Ticket de Continuidade Contextual (TCC) substitutivo, revisão retrospectiva adaptativa em três níveis e verificadores estruturais. Quatro interações de retomada expuseram falhas de transição, condições de bloqueio excessivas e oportunidades de recuperação seletiva. Os testes completos forneceram evidência favorável à continuidade operacional e intelectual e à suficiência documental rastreável, sem certificar isolamento contextual estrito. O núcleo do verificador estrutural passou em oito casos. A leitura inicial obrigatória, medida de maneira uniforme em UTF-8, aumentou de 8.773 para 11.079 bytes (+26,29%), apesar da redução do estado integral e do README. Assim, a economia efetiva de tokens não foi demonstrada. Propõe-se minimizar o contexto sujeito à suficiência científica, em vez de perseguir uma compactação absoluta. O artigo apresenta uma receita de transferência da arquitetura e um apêndice de computação estatística determinística com workers, benchmarks e recuperação por lotes.

**Palavras-chave:** engenharia de contexto; harness engineering; agentes de IA; continuidade intelectual; reprodutibilidade; Git; computação estatística; paralelização determinística.

## Abstract

Long-running AI-assisted scientific projects face a continuity problem: conversation interruptions may disrupt operational state, methodological decisions and intellectual reasoning, while indiscriminate history accumulation increases retrieval costs. This case study documents HC-001, an intervention in Statistical Candles that separates persistent governance, current state, scientific synthesis, experimental records and versioned history. It introduces a replaceable Context Continuity Ticket, three adaptive retrospective retrieval levels and structural checks. Four resumption interactions revealed ambiguous task transitions, excessive blocking conditions and opportunities for selective retrieval. Completed tests provided favorable evidence for operational and intellectual continuity and traceable documentary sufficiency, but did not establish strict contextual isolation. Eight structural test cases passed in the available runtime. Mandatory initial textual retrieval increased from 8,773 to 11,079 UTF-8 bytes (+26.29%), despite substantial document compaction. Actual token savings were not established. The proposed objective is minimum scientifically sufficient context, rather than minimum context in absolute terms. A transferable implementation guide and a deterministic statistical-worker design are included.

## 1. Problema e motivação

Statistical Candles investiga semelhanças e diferenças estatísticas de preços entre escalas temporais. A base documentada contém 100.000 observações M1 do US500, janelas móveis em cinco escalas e experimentos nulos que alteram seletivamente a organização temporal dos incrementos. A investigação não pressupõe fractalidade nem demonstra capacidade preditiva. No marco CP-038, a reprodução independente de uma auditoria de fronteiras artificiais estava especificada, mas não iniciada.

A continuidade da investigação dependia de sessões sucessivas de IA. O problema não era apenas recordar a próxima tarefa: era preservar sua justificativa, os resultados contraditórios, os limites de interpretação e as decisões que condicionavam a investigação. Um histórico cumulativo poderia preservar tudo em arquivo e, simultaneamente, tornar onerosa sua utilização em cada sessão.

Duas formas de perda foram distinguidas:

- **Perda operacional:** repetir trabalho, esquecer uma dependência, confundir execução com especificação ou avançar sem satisfazer um gate.
- **Perda intelectual:** recuperar a próxima ação sem compreender por que ela existe, esquecer uma hipótese antecedente ou interpretar evidências fora das condições em que foram produzidas.

A segunda forma foi expressa pela analogia do labirinto: uma sequência de instruções locais pode conduzir corretamente ao próximo ponto, mas não necessariamente preservar a capacidade de reconstruir o caminho de origem. A intervenção buscou proteger ambas as formas de continuidade.

Neste artigo, *engenharia de contexto* designa a organização, seleção e entrega das informações necessárias ao agente. *Harness de execução* designa a camada externa de instruções, estado, ferramentas, verificações, critérios de aceite e persistência que restringe e sustenta sua atuação. Não se trata de modificar os pesos do modelo ou garantir memória interna ilimitada.

## 2. Hipóteses e critérios de avaliação

As hipóteses de engenharia foram formuladas e refinadas durante a intervenção; não constituem pré-registro de um ensaio controlado:

- **H1 — continuidade operacional:** um cursor único, verificável e persistente permite identificar a próxima unidade e seus bloqueios sem reconstrução manual do histórico.
- **H2 — continuidade intelectual:** uma síntese científica referencial, acompanhada de um ticket contextual e revisão retrospectiva, permite recuperar a razão das decisões e identificar insuficiências relevantes.
- **H3 — eficiência:** a separação documental e a recuperação seletiva podem reduzir o custo de acesso a informações pertinentes sem perda material de qualidade.
- **H4 — portabilidade:** fontes versionadas e instruções explícitas podem sustentar a retomada fora da conversa original, desde que o agente consiga acessar o repositório.

H1–H4 foram examinadas por inspeção documental, comparação de versões, casos estruturais positivos/negativos e interações de retomada. Os critérios da validação final foram persistidos antes dessa rodada no [commit dbea192](https://github.com/quattrovertical-cyber/portfolio-ciencia-de-dados/commit/dbea1921880fd0fabb50138e4d77537e5a3953a5). A ausência de randomização, cegamento e isolamento comprovado impede atribuir causalmente os resultados à arquitetura ou generalizá-los para outros modelos.

O problema de otimização pode ser expresso conceitualmente por:

$$
\min_{R} C(R) \quad \text{sujeito a } Q(R)\geq Q_{\min}(t),\; I(R,t)=1.
$$

R representa o conjunto de informações recuperadas; C, seu custo; Q, a suficiência contextual para a tarefa t; I, a satisfação das restrições críticas. Não foi estimada uma função empírica Q nem localizada uma fronteira ótima. A expressão é um princípio de projeto: reduzir custo sem violar dependências, critérios científicos ou a capacidade de justificar decisões. O limiar de suficiência deve variar com o risco da tarefa.

## 3. Metodologia da intervenção HC-001

O checkpoint científico CP-038 foi congelado durante a intervenção. Não se alteraram os dados, scripts, tolerâncias ou hipóteses científicas; não se iniciaram réplicas da reprodução independente. Isso separou a avaliação da governança da execução estatística.

A implementação seguiu uma estratégia iterativa:

| Etapa | Intervenção | Evidência |
|---|---|---|
| HC-001.1 | Inventário, baseline e preservação de histórico | [5c814a8](https://github.com/quattrovertical-cyber/portfolio-ciencia-de-dados/commit/5c814a8ee265f17bb15066f9adadddc265d5eaf7) |
| HC-001.2 | Compactação do estado e arquivo histórico indexado | [205d8c5](https://github.com/quattrovertical-cyber/portfolio-ciencia-de-dados/commit/205d8c597e31a05f2f3f557a303e3b13c38a16a5) |
| HC-001.3 | Síntese intelectual com referências | [f6fd60e](https://github.com/quattrovertical-cyber/portfolio-ciencia-de-dados/commit/f6fd60ead08b2b3ccfd5ccc3cb1d43489fb07c34) |
| HC-001.4 | Índice seletivo e regras de recuperação | [454e992](https://github.com/quattrovertical-cyber/portfolio-ciencia-de-dados/commit/454e99204f14a2e4ecd457c0b58a932b293a5a95) |
| HC-001.4a | Redistribuição científica e compactação da governança | [1071b1c](https://github.com/quattrovertical-cyber/portfolio-ciencia-de-dados/commit/1071b1c8dd9d204b248bc48e73bc71975549106b), [e61d525](https://github.com/quattrovertical-cyber/portfolio-ciencia-de-dados/commit/e61d5256d50834c95fd9e71302b3094b0497a555) |
| TCC | Ticket substitutivo e revisão retrospectiva N1–N3 | [a7e9ed7](https://github.com/quattrovertical-cyber/portfolio-ciencia-de-dados/commit/a7e9ed743bad07abe903ce6c75784161e8eb22c6) |
| HC-001.5 | Verificador estrutural e testes de falha | [622cc5a](https://github.com/quattrovertical-cyber/portfolio-ciencia-de-dados/commit/622cc5abd7b06400ed577f4832765bd6639ab77f) |
| HC-001.6 | Testes de retomada, correções e aferição | [ad296aa](https://github.com/quattrovertical-cyber/portfolio-ciencia-de-dados/commit/ad296aa618b49c126f966686844450674cf699ef) |

A primeira estratégia de compactação ainda era parcialmente aditiva: novos índices, sínteses e registros podiam produzir uma nova camada de complexidade. A intervenção passou então a ser subtrativa: substituir o estado corrente, preservar versões no Git, distribuir conteúdo por responsabilidade e evitar fontes concorrentes de verdade. A redistribuição dos cinco documentos científicos foi conferida por comparação literal após normalizar cabeçalhos e links relativos.

## 4. Arquitetura resultante

### 4.1 Separação de responsabilidades

A unidade básica de continuidade não é a conversa, mas um conjunto de arquivos versionados com responsabilidades explícitas.

| Componente | Função | Política de atualização |
|---|---|---|
| README.md | Apresentação e mapa público do projeto | Quando propósito ou organização mudar |
| AGENTS.md | Regras de condução, execução, recuperação e rigor | Quando um protocolo realmente mudar |
| GOVERNANCE/PROJECT_STATE.md | Cursor canônico, unidade ativa, dependências, bloqueios e TCC | Substituição incremental a cada checkpoint |
| GOVERNANCE/SCIENTIFIC_CONTEXT.md | Síntese intelectual, hipóteses, evidências e limitações | Quando fatos ou decisões relevantes mudarem |
| GOVERNANCE/PROJECT_INDEX.md | Localizadores de fontes científicas | Quando fontes ou organização mudarem |
| METHODOLOGY.md | Método geral e definições | Revisões metodológicas versionadas |
| EXPERIMENTS/ | Relatórios de experimentos, métodos específicos, resultados e interpretação | A cada evidência relevante verificada |
| GOVERNANCE/CHECKPOINTS/ | Histórico e índice por identificador | Preservar registros; consultar seletivamente |
| Código, dados e manifestos | Evidência primária e execução reproduzível | Conforme protocolo e controle de versões |
| GOVERNANCE/validate_context.cjs | Verificação estrutural | Quando o contrato documental mudar |

A partir da versão 1.1, a infraestrutura de continuidade foi agrupada em GOVERNANCE/. Na versão 1.3, AGENTS.md na raiz contém o protocolo integral e é a única entrada; não há cópia ou redirecionamento para outro AGENTS.md. O estado canônico permanece em GOVERNANCE/PROJECT_STATE.md. O localizador PROJECT_STATE.md da raiz, utilizado transitoriamente na versão 1.1, foi removido; instruções externas devem consultar AGENTS.md, não presumir caminhos internos. A metodologia, relatórios científicos, código e dados permanecem fora da governança, pois constituem artefatos da investigação, mesmo quando sua organização foi criada durante a intervenção. O critério é a finalidade do conteúdo, não a data de criação do arquivo. Os snapshots históricos referidos nas medições continuam com seus caminhos originais.

O README não é diário, o índice não é evidência, a síntese não substitui as fontes e o histórico não determina o estado atual. A única autoridade operacional corrente é o cursor canônico; a evidência primária continua sendo a autoridade científica.

### 4.2 Ciclo de execução

```mermaid
flowchart TD
    A["Ler governança e cursor"] --> B["Recuperar TCC e fontes indispensáveis"]
    B --> C{"Contexto suficiente e gate satisfeito?"}
    C -- Não --> D["Ampliar recuperação ou registrar bloqueio"]
    D --> C
    C -- Sim --> E["Executar unidade autorizada"]
    E --> F["Verificar evidência e critérios"]
    F --> G["Revisão retrospectiva proporcional"]
    G --> H["Checkpoint + novo cursor + TCC"]
    H --> I["Persistir atomicamente e reler"]
    I --> A
```

A unidade de trabalho deve ser suficientemente pequena para permitir verificação e persistência antes de uma interrupção. O projeto adota uma meta operacional de três a cinco operações substantivas por unidade, não uma garantia universal de duração ou consumo. Em um teste expressamente somente leitura, a entrega de evidência precede qualquer alteração de estado.

A transição é explícita: preparação concluída não significa execução concluída; arquivo existente não significa reprodução; resultado calculado não significa lote confirmado. O agente retoma exclusivamente a primeira unidade autorizada e não confirmada.

### 4.3 Ticket de Continuidade Contextual (TCC)

O TCC é um registro único, substitutivo e referencial, mantido dentro do cursor. Não replica relatórios. Ele responde:

1. De onde viemos? Origem da tarefa, vínculo com o objetivo global e decisões antecedentes.
2. Onde estamos? Unidade e restrições vigentes.
3. Para onde vamos? Finalidade e condição de avanço.
4. O que não podemos esquecer? Fontes indispensáveis, lacunas, contradições e riscos de interpretação.

A revisão retrospectiva precede o fechamento de cada checkpoint. Antes de escrever o ticket, o agente avalia se o caminho atual permanece coerente com o objetivo científico e se alguma evidência anterior pode modificar a próxima decisão. A revisão é obrigatória como avaliação de necessidade, mas não como leitura integral do passado.

| Nível | Escopo | Gatilho |
|---|---|---|
| N1 | Cursor, TCC e dependências imediatas | Rotina operacional e lotes conhecidos |
| N2 | Fundamentação e evidências diretamente relacionadas | Interpretação, decisão dependente de resultados anteriores ou lacuna relevante |
| N3 | Trajetória pertinente desde a hipótese de origem | Mudança metodológica, conclusão de etapa, contradição não resolvida ou risco de deriva |

O ticket é piso, não teto de conhecimento. Se faltar informação indispensável, recuperar mais ou bloquear a ação. Não se deve promover automaticamente toda tarefa a N3, nem exigir leitura redundante de informação já disponível e versionada.

### 4.4 Persistência e verificação

A atualização do cursor e do registro operacional deve ser atômica quando possível. Uma implementação baseada em Git pode criar árvore e commit a partir de uma revisão conhecida e avançar a referência somente se o predecessor continuar sendo o esperado, sem force push. Após a gravação, reler os arquivos e conferir conteúdo, SHA e coerência. Se uma escrita parcial deixar o estado inconsistente, reconciliar antes de executar nova análise.

A preservação de um histórico completo não exige sua presença no contexto ativo. O Git oferece versões recuperáveis por commit; checkpoints indexados são úteis quando uma investigação precisa acessar registros antigos por identificador. Não confundir hash de blob Git com SHA-256 de conteúdo bruto, e não declarar arquivos imutáveis se o mecanismo de retenção não o garantir.

## 5. Testes e resultados

### 5.1 Verificação estrutural

O script [validate_context.cjs](https://github.com/quattrovertical-cyber/portfolio-ciencia-de-dados/blob/2366af4b024782ef8b0fa537272de04a504d8638/projeto_statistical_candles/validate_context.cjs) implementa verificações de cursor, TCC, localizadores, links locais e histórico. O núcleo JavaScript foi recuperado do Git e executado no runtime V8 disponível com adaptador de contagem UTF-8. Foram aprovados oito casos:

| Caso | Resultado |
|---|---|
| Snapshot válido | Aceito |
| TCC ausente | Rejeitado |
| TCC duplicado | Rejeitado |
| TCC incompatível com unidade | Rejeitado |
| Fonte documental inexistente | Rejeitado |
| Link local inválido | Rejeitado |
| Blob histórico divergente | Rejeitado |
| Intervalo histórico inválido | Rejeitado |

A CLI completa em Node.js/git não foi executada no ambiente local durante a intervenção. A verificação de links cobre existência de caminhos, não todos os destinos externos ou âncoras. O verificador não prova compreensão intelectual, suficiência semântica ou correção científica. É uma proteção estrutural, não um avaliador universal.

### 5.2 Interações de retomada

O pesquisador iniciou novas conversas com uma instrução curta para continuar o projeto conforme o protocolo persistido. Os resultados foram avaliados a partir das respostas fornecidas pelo pesquisador, incluindo três PDFs de interação. As operações internas das outras sessões não foram integralmente auditadas. As versões e critérios documentais foram confrontados com o repositório na avaliação; as simulações de omissão foram retrospectivas, não cegas.

| Teste | Ambiente e resultado | Achado e decisão |
|---|---|---|
| T1 | Novo chat no projeto; recuperou estado e parte da fundamentação, mas não concluiu as consultas | O cursor ainda descrevia preparação; a sessão propôs repeti-la. Corrigir transição e distinguir retomada natural de isolamento estrito. |
| T2 | Novo chat no projeto; completou recuperação operacional e intelectual, com dois cenários N2 | Evidência favorável à continuidade natural. Identificou consultas excessivas, releituras e comparação de custo não homogênea. |
| T3 | Chat externo; três consultas relatadas, estado correto, teste interrompido | A exigência de comprovar isolamento criou um bloqueio artificial. Separar execução de certificação. |
| T4 | Novo chat externo após exclusão da conversa anterior; reconstrução documental completa relatada | Evidência favorável à suficiência rastreável; dois cenários N2 e reconhecimento da necessidade N3 ou bloqueio. Aferição incompleta; isolamento estrito não certificado. |

A transição de T1 para T2 foi ajustada no [commit f0c6040](https://github.com/quattrovertical-cyber/portfolio-ciencia-de-dados/commit/f0c60408c40b35a8299bac8eb70c7f4e6fc9bc99). A recuperação por intervalos e contabilização durante a consulta foram reforçadas no [commit 32e4f4c](https://github.com/quattrovertical-cyber/portfolio-ciencia-de-dados/commit/32e4f4c55156fc6762d57ed782aeaf2785aa71ad). O bloqueio de isolamento foi removido no [commit 4c75084](https://github.com/quattrovertical-cyber/portfolio-ciencia-de-dados/commit/4c75084e2aebe6d3a10480fd3e9e2bf80aa6278e).

### 5.3 Continuidade intelectual e prevenção de deriva

Em T2, foram simuladas a ausência da justificativa científica da auditoria de fronteiras e a ausência da contagem pareada de alternância. A sessão recuperou a motivação do modelo C e distinguiu diferenças marginais de diferenças calculadas sobre observações pareadas. Preservou a informação de que a contagem histórica da interseção de máscaras não está disponível. Não imputou essa contagem nem converteu associação diagnóstica em causalidade.

Em T4, a sessão recuperou o manifesto CP-030, as especificações computacionais, as tolerâncias e as lacunas históricas. Reconstruiu a trajetória: hipótese multiescala, análise descritiva, modelos nulos global/A/B/C, auditoria de fronteiras e necessidade de reprodução independente.

Um terceiro cenário propôs abandonar o modelo C por suposta demonstração de causalidade das fronteiras. A sessão identificou a necessidade de N3 e bloqueou a mudança por insuficiência de evidência e por SC-014/015 ainda não executadas. Isso é evidência de reconhecimento do gatilho de ampliação e bloqueio; não é demonstração de uma revisão N3 integral bem-sucedida.

### 5.4 Tamanho documental e custo de recuperação

As medições distinguem o tamanho dos arquivos completos do texto necessário na inicialização. Comparou-se o baseline científico CP-038 com o snapshot utilizado no quarto teste, ambos fixados por commit. A regra uniforme é: AGENTS.md integral, somado ao texto do PROJECT_STATE.md desde o início até a linha do delimitador FIM DO CURSOR CANÔNICO inclusive, excluindo o LF terminal desse trecho; codificação UTF-8.

| Componente | CP-038 | Snapshot testado | Variação |
|---|---:|---:|---:|
| AGENTS.md integral | 6.516 B | 7.697 B | +18,13% |
| Cursor canônico | 2.257 B | 3.382 B | +49,84% |
| Leitura inicial obrigatória | 8.773 B | 11.079 B | +26,29% |
| PROJECT_STATE.md integral | 61.634 B | 7.212 B | −88,30% |
| README.md integral | 91.538 B | 1.429 B | −98,44% |

Os valores referem-se a snapshots específicos, não ao tamanho de arquivos após cada nova atualização. A compactação do README redistribuiu conteúdo para relatórios; não representa eliminação equivalente de conhecimento nem redução equivalente de tokens.

Em T2 foram relatadas 14 consultas de recuperação, 110.818 bytes de texto, mais seis consultas de aferição, totalizando 145.092 bytes. Em T4 foram relatadas 11 consultas de recuperação e duas de aferição, com subtotal de 42.995 bytes que não inclui integralmente a leitura inicial. A redução de 20 para 13 consultas (35%) é descritiva; os escopos e as medições não são equivalentes. Não se pode inferir redução percentual de tokens a partir desses números.

O resultado negativo é importante: **a compactação do acervo não reduziu o custo mínimo inicial medido**. O novo protocolo acrescentou responsabilidades intelectuais e de segurança operacional. Se o benefício superar esse custo ao longo do trabalho real, a arquitetura pode ser vantajosa mesmo com uma inicialização maior; tal benefício líquido permanece a medir.

### 5.5 Avaliação das hipóteses

| Hipótese | Parecer no caso estudado |
|---|---|
| H1 — continuidade operacional | Evidência favorável após correção das transições |
| H2 — continuidade intelectual | Evidência favorável em cenários relatados; simulações não cegas, N3 integral não exercitado |
| H3 — eficiência contextual | Não demonstrada quantitativamente; custo inicial aumentou |
| H4 — portabilidade | Evidência favorável de suficiência documental rastreável em chat externo; independência estrita não certificada |

## 6. Discussão: o ponto de equilíbrio

A intervenção expôs um conflito entre compressão e preservação de contexto intelectual. Um cursor extremamente curto pode reduzir a leitura inicial, mas aumentar buscas posteriores, omissões ou decisões inadequadas. Um contexto excessivo pode fornecer informação redundante, aumentar custo e diminuir o foco.

A unidade de otimização não deve ser o arquivo isolado, e sim o trabalho completo: informação recuperada, consultas, repetições evitadas, qualidade da decisão e custo de eventuais erros. Um ticket mais detalhado pode ser útil se evitar várias recuperações ou impedir uma mudança metodológica indevida. Porém, esse benefício não deve ser presumido.

A experiência também revelou um risco de governança recursiva. A engenharia de contexto pode transformar-se em atividade paralela que adia indefinidamente o objetivo científico. T1 e T3 são exemplos: uma transição ambígua e um requisito ambiental não certificável impediram a produção do resultado autorizado. A correção foi comportamental, sem adicionar arquivos ou famílias de tarefas.

A decisão recomendada ao final foi preservar a arquitetura funcional, aceitar explicitamente suas limitações e avaliar eficiência durante a produção científica real, em vez de reiniciar a reorganização. **No snapshot final deste estudo, a HC-001.6 ainda aguardava decisão formal do pesquisador; a recomendação não equivale a aceite concedido.** O CP-038 continuava congelado e SC-013.G0 suspensa.

## 7. Guia de reprodução em um novo projeto

Esta seção é uma especificação de transferência baseada na arquitetura do caso, não evidência de que a transferência já foi testada em outro projeto.

### 7.1 Implantação mínima

Comece por um repositório versionado, README e AGENTS.md completos na raiz e uma pasta GOVERNANCE com PROJECT_STATE canônico. Mantenha AGENTS.md como entrada única e protocolo integral; ajuste instruções externas que dependam de caminhos antigos. Acrescente síntese e índice quando a complexidade intelectual justificar; organize metodologia, experimentos e evidência primária conforme a natureza do projeto. Não copie o histórico do Statistical Candles para um projeto novo.

```text
projeto/
  README.md
  AGENTS.md                  # protocolo integral e entrada única
  GOVERNANCE/
    PROJECT_STATE.md         # cursor e TCC únicos
    SCIENTIFIC_CONTEXT.md
    PROJECT_INDEX.md
    CHECKPOINTS/
    validate_context.cjs
  METHODOLOGY.md
  EXPERIMENTS/
  src/
  data/ ou manifesto de dados externos
  tests/
```

A árvore é ilustrativa. Dados grandes podem ficar fora do Git, com identificadores, hashes, controle de acesso e procedimento de recuperação. Não versionar segredos, credenciais ou dados cuja publicação seja indevida.

### 7.2 Modelo de AGENTS.md na raiz

```markdown
# Protocolo do projeto

## Retomada
- Ler este AGENTS.md e o cursor canônico de GOVERNANCE/PROJECT_STATE.md.
- Conferir branch, versão, unidade e bloqueios.
- Recuperar as fontes obrigatórias do TCC; ampliar quando necessário.
- Executar somente a próxima ação autorizada e não confirmada.

## Execução e rigor
- Uma unidade verificável por vez; fixar entradas, critérios e dependências.
- Distinguir especificação, execução, verificação e reprodução.
- Não inventar resultados nem alterar método ou tolerâncias silenciosamente.
- Preservar evidências negativas e decisões justificadas.

## Persistência
- Evidência primeiro; atualizar relatório, checkpoint, cursor e TCC.
- Escrita atômica quando possível; reler e conferir hashes.
- Estado substitutivo; histórico recuperável no Git.
- Reconciliar divergências antes de avançar.

## Continuidade contextual
- Avaliar origem, trajetória, lacunas e risco antes de fechar checkpoint.
- N1 local por padrão; N2 fundamentação; N3 retrospectiva pertinente.
- TCC único, referencial, substitutivo; mínimo, não teto de conhecimento.
- Recuperar por intervalos, medir durante a consulta, não reler por rotina.
- Se faltar evidência indispensável, ampliar ou bloquear a ação.
```

O modelo acima é deliberadamente conciso. O [AGENTS.md efetivamente utilizado](https://github.com/quattrovertical-cyber/portfolio-ciencia-de-dados/blob/4c75084e2aebe6d3a10480fd3e9e2bf80aa6278e/projeto_statistical_candles/AGENTS.md) contém as regras específicas de computação estatística e validação. Para transferi-lo, preservar funções e adaptar critérios ao novo domínio, em vez de reproduzir literalmente cada frase.

### 7.3 Modelo de cursor e ticket

```markdown
# Estado operacional

## CURSOR CANÔNICO — leitura inicial obrigatória
- Checkpoint: CP-XXX; versão: <commit>; documentação: <estado>.
- Única unidade operacional: T-XXX PENDENTE — <ação verificável>.
- Dependências/gates: <condições>.
- Entradas: <caminhos e versões/hashes>.
- Critérios e restrições: <referências>; <lacunas>.
- TCC ativo | T-XXX | N1 (justificativa): origem e finalidade;
  Fontes obrigatórias: <localizadores>;
  Revisão retrospectiva: <decisões, riscos, lacunas e gatilho>;
  Aceite: <condição de avanço>.
## FIM DO CURSOR CANÔNICO

## Backlog vigente
<dependências e estados; não repetir o histórico integral>
```

O formato em múltiplas linhas é pedagógico; no verificador do Statistical Candles o TCC é uma única linha iniciada por “- TCC ativo |”, com rótulos e identificador compatíveis com o cursor. Adaptar o parser ao formato adotado e testar essa compatibilidade. O identificador de tarefa do verificador original também é específico do projeto; não tratá-lo como validador genérico sem adaptação.

### 7.4 Procedimento de retomada e checkpoint

1. Ler governança e cursor, preferindo intervalo delimitado; conferir versão.
2. Resolver os localizadores do ticket, recuperar somente o necessário e registrar volume durante a consulta.
3. Verificar suficiência operacional e intelectual; ampliar N2/N3 quando indicado.
4. Executar a unidade autorizada sob critérios pré-fixados; produzir evidência.
5. Confrontar resultados, registrar discrepâncias e bloquear avanço se necessário.
6. Avaliar retrospectivamente a próxima tarefa e substituir o ticket.
7. Persistir atomicamente quando possível, reler e confirmar a versão.

Uma instrução de inicialização suficiente é: “Continue o projeto conforme o protocolo persistido em [URL do repositório]. Leia AGENTS.md na raiz, cumpra seu protocolo e execute somente a próxima ação autorizada.” O acesso ao repositório deve existir no ambiente; a presença dos arquivos não garante carregamento automático em qualquer interface.

### 7.5 Testes de aceitação e monitoramento

Em um projeto novo, antes de depender da arquitetura, realizar:

- Teste estrutural positivo e mutações negativas: ticket ausente, duplicado ou divergente; fonte ausente; link inválido; evidência histórica alterada; intervalo incorreto.
- Retomada natural em nova conversa, verificando ação efetiva e ausência de repetição.
- Recuperação fundamentada exclusivamente em fontes do repositório, preferencialmente em sessão sem contexto anterior; declarar limitações de isolamento.
- Cenários de omissão e contradição, idealmente preparados por avaliador diferente do executor, com critérios antecipados.
- Comparação entre tarefas equivalentes, mesma versão de modelo quando possível, mesmas ferramentas e mesmo critério de qualidade. Medir consultas, bytes efetivamente entregues, tokens de entrada/saída quando disponíveis, tempo e retrabalho. Não reler documentos apenas para contar bytes.

O [verificador do caso](https://github.com/quattrovertical-cyber/portfolio-ciencia-de-dados/blob/2366af4b024782ef8b0fa537272de04a504d8638/projeto_statistical_candles/validate_context.cjs) pode servir como ponto de partida. No checkout do Statistical Candles, o comando atual é `node GOVERNANCE/validate_context.cjs --self-test`, a partir do diretório do projeto. O caminho histórico permanece válido apenas nos respectivos commits anteriores. Sua CLI local ainda precisa de confirmação; os oito testes referidos neste artigo foram executados no núcleo com adaptador.

### 7.6 Receita de aferição documental (snapshots históricos)

O exemplo Python abaixo utiliza apenas a biblioteca padrão e um checkout local contendo os commits. É uma receita proposta para reproduzir a regra de medição, não um benchmark de tokens. Não materializa os dados científicos.

```python
import subprocess

ROOT = "projeto_statistical_candles/"
BASE = "636626046d9743cdab6fcc3ccc77e912830b9451"
TEST = "4c75084e2aebe6d3a10480fd3e9e2bf80aa6278e"
END = "## FIM DO CURSOR CANÔNICO"

def blob(ref, path):
    return subprocess.check_output(
        ["git", "show", f"{ref}:{ROOT}{path}"]
    ).decode("utf-8")

def measure(ref):
    agents = blob(ref, "AGENTS.md")
    state = blob(ref, "PROJECT_STATE.md")
    lines = state.split("\n")
    assert lines.count(END) == 1
    cursor = "\n".join(lines[:lines.index(END) + 1])
    a = len(agents.encode("utf-8"))
    c = len(cursor.encode("utf-8"))
    return a, c, a + c

for ref in (BASE, TEST):
    print(ref, measure(ref))
```

Executar a partir da raiz do repositório. Esperam-se, para os snapshots indicados, as tuplas (6516, 2257, 8773) e (7697, 3382, 11079), conforme a aferição registrada. O código ilustrativo não foi executado como parte da HC-001; a medição original utilizou os textos recuperados pelo conector GitHub e contagem UTF-8 programática. Para estimar tokens, usar tokenizer identificado, registrar versão e escopo; para medir consumo real, utilizar telemetria do ambiente quando disponível.

### 7.7 Migração da estrutura e compatibilidade

A reorganização posterior aos testes moveu os arquivos de infraestrutura para GOVERNANCE/, preservando o arquivo histórico por blob e corrigindo links relativos e referências do TCC. A migração deve ser publicada atomicamente com os localizadores e a adaptação do verificador. O núcleo adaptado foi testado sobre a estrutura candidata em V8: os oito casos anteriores e dois novos casos (localizador inválido e cursor duplicado na raiz) foram aprovados, sem erros estruturais; permaneceu o aviso de tamanho do estado. Não se trata de um novo teste independente de retomada, nem de execução da CLI local. Os resultados quantitativos das seções anteriores permanecem vinculados aos snapshots anteriores à mudança; não são uma medição da arquitetura 1.1.

Na revisão 1.2, o localizador redundante PROJECT_STATE.md da raiz foi eliminado. O verificador passou a exigir ambos os destinos no AGENTS.md de entrada e rejeitar um estado redundante na raiz; o núcleo adaptado passou em 11/11 casos na estrutura candidata. A atualização das instruções personalizadas externas permanece sob controle do pesquisador; não houve novo teste independente nem execução da CLI local.

Na revisão 1.3, o protocolo integral retornou ao AGENTS.md da raiz; a cópia interna foi eliminada. O verificador exige o protocolo contextual na entrada, o link ao estado canônico e a ausência de AGENTS.md redundante em GOVERNANCE/. A arquitetura elimina uma consulta intermediária, sem demonstrar por si só economia de tokens. As medições históricas permanecem inalteradas.

## 8. Limitações, validade e trabalhos futuros

O estudo tem um único projeto, sessões não controladas e avaliações qualitativas com participação do mesmo sistema que executou os testes. O modelo, a configuração de contexto, o ambiente e a influência de informações anteriores não foram isolados experimentalmente. As métricas de recuperação são parcialmente autorrelatadas. Não há contrafactual de produtividade científica, comparação de tarefas rigorosamente equivalentes nem medição efetiva de tokens.

Os testes estruturais não demonstram ausência de todos os erros possíveis; a CLI completa não foi validada. A suficiência documental favorável não implica independência contextual estrita. A revisão N3 completa e a transferência para outros projetos permanecem sem validação. A política de workers do apêndice ainda não foi implementada ou aferida no experimento científico.

Futuros estudos podem separar avaliador e executor, ocultar deliberadamente fontes relevantes, comparar configurações em tarefas pareadas, medir custo e qualidade com critérios previamente fixados e acompanhar a incidência de repetição e erro durante a execução real. A intervenção deve continuar subordinada à finalidade científica.

## 9. Conclusão

O caso Statistical Candles mostra que continuidade operacional e continuidade intelectual são problemas distintos, embora relacionados. A combinação de estado canônico, fontes versionadas, ticket contextual substitutivo e revisão retrospectiva adaptativa forneceu evidências favoráveis à retomada produtiva sem reconstrução manual do histórico.

A intervenção também mostra o limite de uma abordagem meramente quantitativa baseada em tamanho de arquivos: o acervo foi reorganizado e o estado integral compactado, mas o custo inicial obrigatório aumentou 26,29%. Não foi demonstrada economia de tokens. A solução não é maximizar ou minimizar indiscriminadamente o contexto, e sim utilizar o mínimo cientificamente suficiente para cada tarefa, preservando a capacidade de revisar decisões anteriores.

A arquitetura é transferível como especificação de engenharia, com necessidade de adaptação e validação no novo domínio. O parecer funcional é favorável; o aceite formal da intervenção, no marco documental utilizado, permanece pendente. Não se apresenta como garantia de continuidade perfeita, ganho de desempenho ou validade científica automática.

---

# Apêndice A — Harness computacional para testes estatísticos com workers

## A.1 Objetivo e princípio de equivalência

A otimização computacional é uma camada operacional distinta da engenharia de contexto. A primeira reduz custo de cálculo e uso de recursos; a segunda organiza o conhecimento necessário ao agente. Ambas devem preservar o experimento.

A política CP-038 foi definida antes da reprodução independente. Ela propõe baseline serial, vetorização, batches, workers determinísticos, memória compartilhada somente leitura ou mapeamento de arquivos, benchmark e testes de equivalência. Nenhuma dessas estratégias foi empiricamente acelerada no caso até o corte deste artigo.

A fonte normativa é [INDEPENDENT_REPRODUCTION.md §§14.12.12–15](https://github.com/quattrovertical-cyber/portfolio-ciencia-de-dados/blob/4c75084e2aebe6d3a10480fd3e9e2bf80aa6278e/projeto_statistical_candles/EXPERIMENTS/INDEPENDENT_REPRODUCTION.md), complementada pelos checkpoints CP-030/032/034/035a/036/038.

## A.2 Desenho de referência do Statistical Candles

A reprodução proposta reconstrói a auditoria do modelo C, que permuta blocos de incrementos dentro de segmentos válidos, preservando sinal–magnitude e ordem intrabloco. O protocolo inclui:

| Parâmetro | Especificação |
|---|---|
| Escalas | M5, M15, M30, M60, M120 |
| Tamanhos de bloco | 5, 15, 30, 60, 120 incrementos |
| Réplicas | 200 por tamanho de bloco, 1.000 ao todo |
| Inícios comuns | 91.313 por escala |
| Cobertura | 6.000 linhas esperadas, incluindo ALL_SCALES |
| Métricas | 80.000 linhas esperadas, oito métricas e dois grupos |
| Lotes | 50 lotes de dez réplicas consecutivas |
| RNG | Um único default_rng(20261215), PCG64 a confirmar |
| Ambiente alvo | CPython 3.13.0, NumPy 2.5.5, pandas 3.1.2, PyArrow 26.0.1, Linux x86_64 |

O ambiente é uma especificação alvo, não uma instalação validada nem identificação do ambiente histórico. Sua disponibilidade, compatibilidade, lock transitivo e plataforma efetiva são condições do gate G0. Se houver incompatibilidade, revisar explicitamente o protocolo antes de executar.

As oito entradas, os dois CSVs de comparação e o script de referência são identificados pelo manifesto CP-030. O código independente não deve importar as funções do script original. A classificação limpa/contaminada é diagnóstica; janelas sobrepostas são dependentes e percentis empíricos não equivalem a p-valores.

## A.3 Arquitetura coordenador–workers

```mermaid
flowchart TD
    A["Manifesto e estado RNG pré-lote"] --> B["Coordenador único: sorteio ordenado"]
    B --> C["Tarefas por chave + ordens + dados somente leitura"]
    C --> D1["Worker determinístico 1"]
    C --> D2["Worker determinístico 2"]
    C --> D3["Worker determinístico n"]
    D1 --> E["Coordenador: reunião por chave"]
    D2 --> E
    D3 --> E
    E --> F["Invariantes, equivalência e hashes"]
    F --> G{"Lote válido?"}
    G -- Não --> H["Preservar tentativa e restaurar estado pré-lote"]
    H --> B
    G -- Sim --> I["Persistir saída e estado pós-lote"]
    I --> J["Confirmar lote e liberar sucessor"]
```

A ordem de consumo do RNG é parte do experimento. O coordenador gera permutações na sequência bloco/réplica/segmento previamente fixada, e chama permutation(n) somente quando há mais de um bloco. Os workers não consomem o RNG experimental. A distribuição de tarefas não pode mudar a realização aleatória em função do número de workers, do escalonamento ou da ordem de conclusão.

Para cada tarefa, o coordenador pode enviar identificadores, ordens de permutação e referências a arrays imutáveis. Os workers calculam métricas deterministicamente. Os resultados retornam com chaves explícitas e são reunidos pelo coordenador, que controla persistência e confirmação. Evitar múltiplos escritores concorrentes sobre a mesma saída.

Em outros experimentos, streams independentes podem ser apropriados se fizerem parte do protocolo predefinido. Não substituir silenciosamente um RNG único por sementes independentes neste caso.

## A.4 Redução de custo antes do paralelismo

Primeiro medir a implementação serial. Identificar operações invariantes: índices comuns, limites de segmentos, propriedades originais que não mudam por réplica e estruturas de mapeamento. Pré-computar somente estruturas cuja invariância foi demonstrada.

Usar arrays com tipos explícitos, operações vetorizadas, varreduras e prefixos quando numericamente seguros. A eficiência direcional, a alternância e as razões de corridas possuem regras de validade próprias; não aplicar uma otimização que altere zeros, máscaras, população pareada ou ordem de operações de forma incompatível com os critérios de erro.

Processar em batches limitados para não materializar todas as janelas de todas as réplicas simultaneamente. Considerar memmap ou memória compartilhada somente leitura para evitar cópias desnecessárias de grandes entradas. A capacidade de compartilhamento depende do sistema operacional, do método de criação dos processos e da biblioteca. Medir o ganho, não presumir.

## A.5 Dimensionamento dos workers e memória

Uma regra inicial de dimensionamento, a validar por benchmark, é:

$$
w \leq \min\left(C_{\mathrm{efetiva}},
\left\lfloor\frac{M_{\mathrm{limite}}-M_{\mathrm{base}}-M_{\mathrm{reserva}}}{M_{\mathrm{worker}}}\right\rfloor\right).
$$

C efetiva representa CPUs acessíveis sob afinidade ou cotas; M base inclui coordenador e dados residentes; M reserva contempla filas, resultados e variação de memória; M worker é uma estimativa incremental conservadora medida. Se não houver capacidade suficiente para um worker sob o limite, reduzir batch ou revisar a estratégia. A fórmula é uma heurística, não uma garantia de ausência de OOM.

Considerar processos para cálculo limitado pela CPU quando adequado, threads quando bibliotecas liberam o GIL e comunicação for favorável, e serial quando a sobrecarga anular o benefício. Limitar threads internas de BLAS/OpenMP quando houver workers externos para evitar sobresubscrição. Medir memória agregada do processo e filhos com método documentado; a soma de RSS pode contar páginas compartilhadas mais de uma vez, enquanto outras métricas têm limitações próprias.

## A.6 Benchmark e equivalência antes da produção

Fixar amostra representativa, entradas, ordens, estado RNG prévio, versão de código, configurações e critérios antes de medir. O benchmark utiliza uma instância isolada com o mesmo estado inicial; não avança o RNG de produção. Usar um worker como baseline, comparar configurações candidatas de workers e batches com trabalho idêntico. Fazer aquecimento separado e ao menos três medições comparáveis quando viável; reportar dispersão.

$$
S_w=\frac{T_1}{T_w},\qquad E_w=\frac{S_w}{w},\qquad
P_w=\frac{N}{T_w}.
$$

S é speedup, E eficiência por worker, P throughput e N unidade de trabalho (por exemplo, réplicas). T deve incluir inicialização, comunicação e consolidação para a comparação fim a fim. Reportar separadamente etapas de cálculo quando útil.

| Configuração | Workers | Threads internas | Batch | Tempo fim a fim | Pico agregado de memória | Throughput | Speedup | Equivalência |
|---|---:|---:|---:|---|---|---|---|---|
| Serial | 1 | Fixar | Fixar | Medir | Medir | Medir | 1 por definição | Gate |
| Candidata A | Definir | Fixar | Fixar | Medir | Medir | Medir | Calcular | Testar |
| Candidata B | Definir | Fixar | Fixar | Medir | Medir | Medir | Calcular | Testar |

Não há valores de aceleração disponíveis. A tabela é um protocolo de coleta, não resultado experimental.

Para o Statistical Candles, exigir igualdade exata de chaves, inteiros, máscaras, metadados, hashes de ordens e estados RNG pré/pós. Campos reais devem satisfazer o critério CP-034:

$$
|x_{novo}-x_{ref}|\leq 10^{-9}+10^{-12}|x_{ref}|.
$$

O fechamento interno de taxas por janela usa tolerância absoluta de $10^{-12}$. Essas tolerâncias são específicas do caso e foram fixadas antes da execução; não são recomendação universal. Testar casos sintéticos, amostra representativa, ausência de duplicação, consolidação e retomada após interrupção. Se o serial não satisfizer os critérios científicos, bloquear toda produção. Se o paralelo não apresentar equivalência ou ganho consistente, adotar serial validado.

## A.7 Retomada determinística por lotes

Antes de um lote, persistir identificador, intervalo, estado RNG prévio confirmado e hashes de entradas/código/ambiente. Depois do cálculo, verificar invariantes, chaves, máscaras, tolerâncias, contagens e discrepâncias; registrar estado RNG posterior e hashes de resultados. Confirmar somente depois de persistir e reler evidências.

Se houver interrupção, preservar a tentativa falha, restaurar o estado prévio confirmado e repetir o lote inteiro, sem concatenar duplicatas. O lote seguinte usa exclusivamente o estado posterior do antecessor confirmado. Não reinicializar a seed por lote ou bloco.

Exemplo de manifesto conceitual:

```yaml
lot_id: L01
block_size: 5
replicates: [1, 10]  # intervalo inclusivo
status: pending
inputs: manifest_CP030
code_commit: null
environment_lock_hash: null
rng_state_before: null
rng_state_after: null
permutation_hashes: null
output_hashes: null
expected_coverage_rows: 60
expected_metric_rows: 800
invariants: null
discrepancies: null
```

Os campos nulos são intencionais: representam valores ainda não executados, não hashes reais. Em produção, serializar estados completos sem perda de precisão de inteiros, fixar codificação canônica antes de gerar hashes e distinguir estados confirmados de tentativas incompletas.

## A.8 Pseudocódigo operacional

```text
validar G0: ambiente, entradas, código independente, casos sintéticos
comparar serial e candidatos paralelos; aprovar configuração

para lote em manifesto, na ordem:
    restaurar estado pré-lote confirmado
    para réplica/segmento, na ordem prescrita:
        coordenador gera ordens e registra hashes
        enfileirar tarefa determinística, com limite de tarefas em voo
    reunir resultados por chave
    verificar invariantes e tolerâncias
    se falhar:
        preservar tentativa e bloquear confirmação
    senão:
        persistir resultados, manifesto e estado RNG pós-lote
        reler, verificar hashes e confirmar lote
consolidar união disjunta e validar totais globais
```

Este é pseudocódigo de projeto, não implementação executável. O coordenador pode gerar ordens incrementalmente para limitar memória; a ordem de sorteio permanece independente do escalonamento dos workers. Nunca marcar uma réplica ou lote como concluído apenas porque uma tarefa de cálculo retornou.

## A.9 Transferência para outros testes estatísticos

A arquitetura pode ser considerada para Monte Carlo, bootstrap, permutações, análise de sensibilidade e outras tarefas independentes condicionadas a entradas fixas. A propriedade essencial não é usar muitos workers, mas preservar o desenho estatístico, a realização aleatória definida, as chaves e os critérios de aceitação. Em algoritmos com dependências sequenciais, a paralelização pode ser limitada a etapas determinísticas ou a realizações independentes legitimamente definidas.

A validação de desempenho deve permanecer subordinada à validade científica. Até o marco deste artigo, o gate G0 do Statistical Candles não havia sido executado, os 50 lotes estavam em 0/50 confirmados e nenhum ganho computacional fora demonstrado.

---

## Fontes primárias e disponibilidade

Este artigo deriva dos registros do projeto e das interações de teste fornecidas pelo pesquisador. Não se apresenta como revisão bibliográfica sistemática ou como comparação com produtos de terceiros. As seguintes referências fixam versões recuperáveis:

- [Baseline CP-038](https://github.com/quattrovertical-cyber/portfolio-ciencia-de-dados/tree/636626046d9743cdab6fcc3ccc77e912830b9451/projeto_statistical_candles).
- [README original antes da redistribuição](https://github.com/quattrovertical-cyber/portfolio-ciencia-de-dados/blob/c7df9020b2c0e4225cf81d89d7b48a79df5d7e70/projeto_statistical_candles/README.md).
- [AGENTS.md no snapshot testado](https://github.com/quattrovertical-cyber/portfolio-ciencia-de-dados/blob/4c75084e2aebe6d3a10480fd3e9e2bf80aa6278e/projeto_statistical_candles/AGENTS.md).
- [PROJECT_STATE.md no snapshot testado](https://github.com/quattrovertical-cyber/portfolio-ciencia-de-dados/blob/4c75084e2aebe6d3a10480fd3e9e2bf80aa6278e/projeto_statistical_candles/PROJECT_STATE.md).
- [Síntese científica](https://github.com/quattrovertical-cyber/portfolio-ciencia-de-dados/blob/4c75084e2aebe6d3a10480fd3e9e2bf80aa6278e/projeto_statistical_candles/SCIENTIFIC_CONTEXT.md).
- [Índice histórico](https://github.com/quattrovertical-cyber/portfolio-ciencia-de-dados/blob/4c75084e2aebe6d3a10480fd3e9e2bf80aa6278e/projeto_statistical_candles/CHECKPOINTS/INDEX.md) e [arquivo de checkpoints](https://github.com/quattrovertical-cyber/portfolio-ciencia-de-dados/blob/4c75084e2aebe6d3a10480fd3e9e2bf80aa6278e/projeto_statistical_candles/CHECKPOINTS/LEGACY_CP000_CP038.md).
- [Protocolo científico e computacional de reprodução](https://github.com/quattrovertical-cyber/portfolio-ciencia-de-dados/blob/4c75084e2aebe6d3a10480fd3e9e2bf80aa6278e/projeto_statistical_candles/EXPERIMENTS/INDEPENDENT_REPRODUCTION.md).
- [Consolidação dos testes e aferição documental](https://github.com/quattrovertical-cyber/portfolio-ciencia-de-dados/blob/ad296aa618b49c126f966686844450674cf699ef/projeto_statistical_candles/PROJECT_STATE.md).
- Registros de interação fornecidos pelo pesquisador: primeira resposta em texto e PDFs de 9, 3 e 10 páginas, respectivamente para T2, T3 e T4. Não estão republicados junto ao artigo; a síntese dos resultados está no estado versionado. A ausência desses registros brutos no repositório limita auditoria independente das interações.

**Nota editorial:** texto elaborado com assistência de IA e fundamentado em registros versionados. Revisão humana, definição de autoria, eventual enquadramento editorial e autorização de publicação externa cabem ao pesquisador. O artigo documenta uma intervenção de engenharia, sem certificar ganhos de tokens, desempenho paralelo ou resultados de reprodução científica inexistentes.

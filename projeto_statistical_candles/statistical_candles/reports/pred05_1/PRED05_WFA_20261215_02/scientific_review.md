# PRED05_WFA_20261215_02 - revisão científica delimitada

## Finalidade

Esta revisão encerra a leitura estrutural inicial da rodada `PRED05_WFA_20261215_02` e separa três níveis de afirmação:

1. o que foi produzido e reconciliado;
2. o que pode ser descrito a partir dos consolidados;
3. o que ainda não pode ser concluído cientificamente.

Ela não seleciona modelo, não declara superioridade preditiva, não calcula significância e não autoriza nova campanha.

## Evidência verificada

- A rodada possui 820 folds, distribuídos entre `rolling` e `anchored_cyclic`.
- Os horizontes observados são 5, 15, 30, 60 e 240 barras M1.
- Os consolidados incluem partições `IS` e `OOS`, três referências/modelos (`conditional`, `neural` e `unconditional`) e seis tarefas principais na tabela agregada.
- As tabelas `primary` e `exposure` preservam os estratos `all`, `moving` e `zero_path`.
- A tabela `metrics` contém métricas de direção, deslocamento, amplitude, excursões, eficiência e coerência, além de níveis e partições.
- A tabela `paired` e sua agregação registram comparações pareadas entre os lados disponíveis, com denominadores próprios. Elas não equivalem automaticamente a um teste independente.
- A tabela `support` possui cinco registros por fold, um por horizonte, com campos de elegibilidade, emissão e avaliação OOS.
- A tabela `resources` possui um registro por fold, com CPU, tempo de parede, pico de RSS e origens.
- A reconciliação contra o mapa MIG-01 encontrou identidade SHA-256 em todos os 9.059 arquivos históricos e dois artefatos canônicos adicionais da extensão de orçamento.

As observações acima são de inspeção do relatório, catálogo e Parquet locais. Não constituem reprodução independente da rodada.

## Leitura metodológica

A geometria é compatível com o contrato vigente. A avaliação combina duas modalidades temporais, reestimação por fold, emissão OOS e partições IS/OOS. O desenho mantém janelas temporais potencialmente sobrepostas. Por isso, o número de linhas, origens ou métricas não deve ser tratado como número de observações independentes.

As tabelas de suporte, recursos e consolidação permitem auditar cobertura, emissão, avaliação e custo operacional. Elas não demonstram, por si só, que a receita generaliza fora da amostra, que uma modalidade é superior, que uma tarefa é economicamente útil ou que existe causalidade.

`IS` e `OOS` têm funções diferentes. Resultados IS podem documentar ajuste e comportamento interno da receita. A avaliação de generalização depende dos resultados OOS, da unidade de comparação previamente congelada, da interpretação correta de cada métrica e de denominadores compatíveis. Não é válido escolher a conclusão depois de observar a tabela.

Os estratos `zero_path`, `moving` e `all` devem permanecer separados durante a interpretação. Eficiência, direção, amplitude e excursões não são o mesmo alvo. Quantis marginais também não formam automaticamente uma distribuição conjunta de trajetórias nem uma probabilidade de lucro.

## Limites de interpretação

Esta revisão não autoriza as seguintes afirmações:

- que a rede neural supera os baselines;
- que `rolling` supera `anchored_cyclic`, ou o inverso;
- que há generalização de mercado;
- que há previsibilidade operacional ou sinal de trading;
- que os resultados estabelecem causalidade, fractalidade ou memória de mercado;
- que a cobertura marginal implica cobertura conjunta;
- que o número de linhas consolidadas representa amostras independentes;
- que a reconciliação de arquivos substitui reprodução científica independente.

Também não é possível transformar a mera existência de previsões e métricas em evidência de utilidade. Para isso seriam necessários critérios comparativos definidos antes da leitura dos resultados, denominadores reconciliados por tarefa, horizonte, modalidade, partição e estrato, além de uma decisão explícita sobre o papel de calibração, cobertura e erro.

## Próximo gate científico

O próximo passo autorizado é uma interpretação comparativa controlada, condicionada ao aceite desta revisão. Antes dela, devem permanecer congelados:

- a unidade de comparação;
- a distinção entre IS e OOS;
- as modalidades e horizontes comparados;
- os estratos e máscaras de suporte;
- os denominadores e métricas por tarefa;
- a regra para tratar sobreposição temporal;
- o limite entre resultado estatístico e utilidade operacional.

Nenhum treinamento, reprocessamento, ajuste de receita ou publicação dos artefatos integrais é necessário para esse gate. Os artefatos integrais continuam locais e os relatórios compactos permanecem no GitHub para revisão e continuidade.

## Estado da revisão

`PRED-05.1-REVIEW-01` está documentalmente concluída nos limites acima. A interpretação científica comparativa permanece pendente de aceite do pesquisador e de uma unidade específica no cursor. A revisão foi feita nesta sessão com contexto do projeto e evidência local. Isso demonstra continuidade, mas não independência estrita da análise.

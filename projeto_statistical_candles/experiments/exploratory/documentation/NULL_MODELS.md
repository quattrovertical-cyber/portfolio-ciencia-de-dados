# Modelos nulos

Seções originais preservadas; indicações de retomada no texto são históricas. Estado vigente: [PROJECT_STATE.md](../../../GOVERNANCE/PROJECT_STATE.md). Origem: README no commit c7df9020b2c0e4225cf81d89d7b48a79df5d7e70, linhas 736–994. Referências numeradas remetem aos documentos do [índice](../../../GOVERNANCE/PROJECT_INDEX.md).

## 14. Modelos nulos de trajetória

### 14.1 Objetivo e base comum

Investigar se a geometria das trajetórias observadas pode ser reproduzida apenas pela distribuição marginal dos incrementos M1 ou se a organização temporal dos sinais e magnitudes contribui para os padrões encontrados.

Todos os experimentos usam:
- 91.313 inícios comuns às cinco escalas;
- M5, M15, M30, M60 e M120;
- oito métricas normalizadas de trajetória;
- incrementos M1 de intervalos contínuos, sem atravessar lacunas temporais.

Métricas:
- `positive_move_rate`
- `negative_move_rate`
- `zero_move_rate`
- `path_length_per_increment`
- `directional_efficiency`
- `alternation_rate`
- `max_positive_run_ratio`
- `max_negative_run_ratio`

Os scripts calculam médias e medianas das métricas por escala e réplica. Os percentis empíricos descrevem a posição do valor observado em relação às simulações; não devem ser interpretados automaticamente como p-valores.

### 14.2 Modelo nulo global — embaralhamento dos incrementos

Script:
- [test_shuffle_null_model.py](../src/analysis/test_shuffle_null_model.py)

Entradas:
- `data/processed/m1.parquet`
- `data/processed/window_index/`
- `data/analysis/multiscale_features.parquet`

Saídas:
- [trajectory_shuffle_replicates.csv](https://github.com/quattrovertical-cyber/portfolio-ciencia-de-dados/blob/9c35f5e8a9efb314758776d3e1eb8ca52b22f397/projeto_statistical_candles/testes_e_validacoes/statistical_candles/data/analysis/null_models/trajectory_shuffle_replicates.csv)
- [trajectory_shuffle_comparison.csv](https://github.com/quattrovertical-cyber/portfolio-ciencia-de-dados/blob/9c35f5e8a9efb314758776d3e1eb8ca52b22f397/projeto_statistical_candles/testes_e_validacoes/statistical_candles/data/analysis/null_models/trajectory_shuffle_comparison.csv)

Configuração executada:
- 30 simulações;
- semente `20261213`.

O modelo preserva a distribuição empírica dos incrementos M1 válidos e embaralha sua ordem. Destrói simultaneamente a sequência dos sinais, o agrupamento temporal das magnitudes e a associação temporal entre sinal e magnitude.

**Eficiência direcional média**

| Escala | Original | Média nula | Percentil empírico |
|---|---:|---:|---:|
| M5 | 0,5127 | 0,5625 | 0% |
| M15 | 0,2725 | 0,3242 | 0% |
| M30 | 0,1897 | 0,2317 | 0% |
| M60 | 0,1323 | 0,1653 | 0% |
| M120 | 0,0957 | 0,1179 | 0% |

A eficiência direcional original ficou abaixo do q05 em todas as escalas. A série observada apresenta maior cancelamento entre deslocamentos positivos e negativos, em relação à distância total percorrida, do que as trajetórias com incrementos embaralhados.

**Distância percorrida por incremento**

| Escala | Original | Média nula | Percentil empírico |
|---|---:|---:|---:|
| M5 | 1,1932 | 1,2008 | 0% |
| M15 | 1,1933 | 1,2008 | 0% |
| M30 | 1,1956 | 1,2009 | 0% |
| M60 | 1,2027 | 1,2008 | 96,7% |
| M120 | 1,2154 | 1,2007 | 100% |

A distância por incremento é menor que o modelo nulo nas três escalas menores, próxima mas elevada em M60 e superior em M120. Isso indica que a distribuição temporal das magnitudes afeta a distância acumulada observada em cada janela.

A taxa de movimentos nulos ficou abaixo do q05 em todas as escalas. A taxa de alternância corrigida permaneceu próxima de 0,5 e dentro da faixa das simulações. As proporções das maiores sequências positivas ficaram abaixo do q05 de M15 a M120; as maiores sequências negativas não apresentaram o mesmo padrão consistente.

### 14.3 Experimentos condicionais A e B

Script:
- [test_conditional_shuffle_null_models.py](../src/analysis/test_conditional_shuffle_null_models.py)

Saídas:
- [conditional_shuffle_replicates.csv](https://github.com/quattrovertical-cyber/portfolio-ciencia-de-dados/blob/9c35f5e8a9efb314758776d3e1eb8ca52b22f397/projeto_statistical_candles/testes_e_validacoes/statistical_candles/data/analysis/null_models/conditional_shuffle_replicates.csv)
- [conditional_shuffle_comparison.csv](https://github.com/quattrovertical-cyber/portfolio-ciencia-de-dados/blob/9c35f5e8a9efb314758776d3e1eb8ca52b22f397/projeto_statistical_candles/testes_e_validacoes/statistical_candles/data/analysis/null_models/conditional_shuffle_comparison.csv)

Configuração executada:
- 200 simulações por modelo;
- 400 simulações no total;
- semente `20261214`.

**Experimento A — randomização dos sinais**

Mantém as magnitudes absolutas e as posições dos zeros; embaralha os sinais entre incrementos não nulos. A distância percorrida por incremento permanece exatamente invariável.

**Experimento B — randomização das magnitudes**

Mantém os sinais e as posições dos zeros; embaralha as magnitudes absolutas entre incrementos não nulos. As taxas de sinais, a taxa de alternância e as proporções das maiores sequências devem permanecer invariáveis. As asserções de invariância foram executadas sem erro.

**Eficiência direcional média**

| Escala | Original | A — sinais | B — magnitudes |
|---|---:|---:|---:|
| M5 | 0,5127 | 0,5176 | 0,5600 |
| M15 | 0,2725 | 0,2783 | 0,3223 |
| M30 | 0,1897 | 0,1948 | 0,2308 |
| M60 | 0,1323 | 0,1378 | 0,1650 |
| M120 | 0,0957 | 0,0984 | 0,1175 |

No modelo A, a eficiência direcional observada ficou abaixo do q05 em M5, M15, M30 e M60. Em M120, o percentil empírico foi 6,5%, ligeiramente acima do q05.

No modelo B, a eficiência direcional observada ficou abaixo do q05 nas cinco escalas; o percentil empírico foi 0% em todas.

**Distância percorrida por incremento no modelo B**

| Escala | Original | Média nula B | Percentil empírico |
|---|---:|---:|---:|
| M5 | 1,1932 | 1,2013 | 0% |
| M15 | 1,1933 | 1,2013 | 0% |
| M30 | 1,1956 | 1,2013 | 0% |
| M60 | 1,2027 | 1,2014 | 83,5% |
| M120 | 1,2154 | 1,2014 | 100% |

O padrão confirma que a distribuição temporal das magnitudes está relacionada à distância percorrida por janela: a série original apresenta valores menores que o modelo B em M5–M30 e maiores em M120.

**Sequências de sinais no modelo A**

As proporções das maiores sequências positivas observadas ficaram abaixo do q05 em M15 e M30, e muito próximas desse limite em M60 e M120. Para as maiores sequências negativas, os valores observados ficaram abaixo do q05 em M30 e M60. O efeito não é uniforme entre sinais e escalas.

### 14.4 Interpretação consolidada

O achado mais consistente é a menor eficiência direcional da série original em relação aos três modelos nulos, com evidência mais forte e uniforme nos experimentos B e global.

Os resultados indicam que:
1. A sequência temporal dos sinais contribui para a geometria da trajetória: ao randomizar sinais mantendo as magnitudes em suas posições, a eficiência direcional aumenta em quatro escalas e fica muito próxima do limite em M120.
2. A alocação temporal das magnitudes também contribui: ao redistribuí-las mantendo a sequência de sinais, a eficiência direcional aumenta em todas as escalas.
3. A distância percorrida por incremento apresenta dependência de escala: no modelo B, a série original fica abaixo do nulo em M5–M30, dentro da faixa em M60 e acima em M120.

Os modelos A e B não isolam mecanismos puros. A randomização A altera o pareamento sinal-magnitude; a randomização B também altera esse pareamento e o agrupamento temporal das magnitudes. Portanto, não é possível atribuir quantitativamente o efeito a uma dependência temporal específica nem somar os efeitos de A e B como componentes independentes.

### 14.5 Correção da alternância e validação

Foi identificado e corrigido nos dois scripts um erro na contagem de alternâncias: faltava verificar se o movimento não nulo anterior já existia. Sem essa condição, janelas iniciadas por zeros podiam receber uma alternância fictícia entre zero e o primeiro movimento não nulo.

Os resultados antigos de `alternation_rate` foram descartados. Os CSVs atualmente versionados foram gerados com a correção.

Testes de invariância:
- Modelo A: `path_length_per_increment` invariável em média, mediana e quantidade válida.
- Modelo B: `positive_move_rate`, `negative_move_rate`, `zero_move_rate`, `alternation_rate`, `max_positive_run_ratio` e `max_negative_run_ratio` invariáveis em média, mediana e quantidade válida.

### 14.6 Limitações

- O modelo global possui somente 30 simulações; sua resolução empírica é limitada.
- Os modelos A e B possuem 200 simulações cada. Percentil empírico zero significa que nenhuma réplica ficou abaixo ou igual ao observado; não significa probabilidade zero.
- As janelas móveis são sobrepostas e dependentes. Os 91.313 inícios pareados não são observações independentes.
- Os experimentos A e B alteram o pareamento entre sinais e magnitudes e não isolam completamente a dependência temporal de cada componente.
- Os resultados referem-se ao ativo, período, resolução e amostra utilizados.
- Nenhum resultado demonstra fractalidade, causalidade, lei de potência ou capacidade preditiva.

### 14.7 Ponto de retomada

**ETAPA CONCLUÍDA:** modelos nulos global e condicionais executados, corrigidos, auditados e documentados. Os resultados atuais estão versionados nos quatro CSVs da pasta `data/analysis/null_models/`.

A próxima etapa deverá desenhar um experimento que preserve explicitamente o pareamento entre sinal e magnitude ou use randomização em blocos, para separar melhor dependência temporal dos sinais, agrupamento das magnitudes e associação sinal-magnitude. Não iniciar modelos preditivos antes de definir e validar esse próximo desenho experimental.

### 14.8 Modelo C — permutação de blocos de incrementos pareados

**Objetivo:** preservar cada incremento M1 completo (sinal e magnitude associados) e a ordem interna de blocos consecutivos, alterando a ordem dos blocos dentro de cada segmento temporal contínuo.

Script:
- [test_block_shuffle_null_model.py](../src/analysis/test_block_shuffle_null_model.py)

Entradas: `data/processed/m1.parquet`, `data/processed/window_index/` e `data/analysis/multiscale_features.parquet`.

Saídas:
- [block_shuffle_replicates.csv](https://github.com/quattrovertical-cyber/portfolio-ciencia-de-dados/blob/9c35f5e8a9efb314758776d3e1eb8ca52b22f397/projeto_statistical_candles/testes_e_validacoes/statistical_candles/data/analysis/null_models/block_shuffle_replicates.csv)
- [block_shuffle_comparison.csv](https://github.com/quattrovertical-cyber/portfolio-ciencia-de-dados/blob/9c35f5e8a9efb314758776d3e1eb8ca52b22f397/projeto_statistical_candles/testes_e_validacoes/statistical_candles/data/analysis/null_models/block_shuffle_comparison.csv)

Configuração:
- Blocos de 5, 15, 30, 60 e 120 incrementos M1.
- 200 réplicas por tamanho; 1.000 réplicas no total.
- Semente `20261215`.
- 73 segmentos temporais contínuos.
- 91.313 inícios comuns às cinco escalas.
- Cinco escalas e oito métricas.

**Validação estrutural dos arquivos versionados:**
- 40.000 linhas de réplicas (5 × 200 × 5 × 8).
- 400 linhas de comparação (5 × 5 × 8 × 2 estatísticas).
- 200 réplicas em cada tamanho de bloco.
- Todas as cinco escalas e oito métricas presentes.
- Contagens válidas: 91.313 para métricas definidas em todas as janelas; 91.311 ou 91.312 para `alternation_rate`, devido a janelas sem oportunidade de alternância.
- Cada réplica preserva exatamente o conjunto de incrementos válidos e o pareamento sinal-magnitude.
- Blocos são formados dentro dos segmentos contínuos; janelas que atravessam gaps são rejeitadas.

**Fronteiras artificiais**

A permutação preserva a ordem dentro de cada bloco, mas cria junções entre blocos que não eram vizinhos na sequência original:

| Bloco | Blocos totais | Junções artificiais por réplica |
|---:|---:|---:|
| 5 | 20.006 | 19.832–19.877 |
| 15 | 6.669 | 6.503–6.545 |
| 30 | 3.335 | 3.171–3.216 |
| 60 | 1.668 | 1.504–1.550 |
| 120 | 870 | 713–757 |

Mesmo com blocos de 120 minutos, a maior parte das fronteiras é artificial. O experimento preserva dependência intrabloco, mas interrompe a continuidade em grande parte das fronteiras. O tamanho do bloco não representa um horizonte exato de memória do mercado.

**Eficiência direcional média — percentil empírico do observado**

| Escala | Bloco 5 | Bloco 15 | Bloco 30 | Bloco 60 | Bloco 120 |
|---|---:|---:|---:|---:|---:|
| M5 | 0% | 0% | 0,5% | 3% | 20,5% |
| M15 | 0% | 0% | 0% | 0,5% | 1,5% |
| M30 | 0% | 0% | 0% | 0% | 0% |
| M60 | 0% | 0% | 0% | 0% | 0% |
| M120 | 0% | 0% | 0% | 0% | 0% |

A eficiência direcional original ficou abaixo do q05 em todas as escalas para blocos de 5, 15 e 30. Com blocos de 60, permaneceu abaixo do q05 nas cinco escalas. Com blocos de 120, M5 passou a ficar dentro da faixa central das simulações (percentil 20,5%), mas M15 a M120 permaneceram abaixo do q05.

A diferença diminui com o aumento do bloco. Preservar sequências locais reduz a distância entre o observado e o nulo, mas não elimina o padrão em M15–M120. Em M5, a diferença deixa de ser incomum quando se preservam blocos de 120 incrementos.

**Distância percorrida por incremento — percentil empírico do observado**

| Escala | Bloco 5 | Bloco 15 | Bloco 30 | Bloco 60 | Bloco 120 |
|---|---:|---:|---:|---:|---:|
| M5 | 0% | 1% | 1% | 7,5% | 5,5% |
| M15 | 0% | 0,5% | 1,5% | 7% | 6,5% |
| M30 | 0% | 3,5% | 7% | 11,5% | 10% |
| M60 | 78,5% | 74% | 62,5% | 62,5% | 51,5% |
| M120 | 100% | 100% | 100% | 100% | 99,5% |

A distância por incremento original fica abaixo do q05 em M5–M30 para blocos menores, mas entra na faixa central em parte das configurações maiores. Em M60, permanece dentro da faixa em todos os tamanhos. Em M120, permanece acima do q95 em todos os tamanhos.

**Outras métricas**
- `zero_move_rate` original ficou abaixo do q05 em todas as 25 combinações de escala e tamanho de bloco.
- `max_positive_run_ratio` apresentou desvios inferiores ao q05 em algumas combinações, sobretudo em blocos menores, sem padrão uniforme.
- `max_negative_run_ratio` não apresentou desvios inferiores ao q05; os percentis ficaram predominantemente na metade superior das distribuições.
- `alternation_rate` permaneceu próxima de 0,5, sem padrão uniforme de percentis.
- As taxas de movimentos positivos e negativos permaneceram próximas dos valores originais.

### 14.9 Interpretação consolidada após o modelo C

O resultado mais consistente continua sendo a eficiência direcional original abaixo da distribuição nula. O modelo C mostra que parte da diferença está associada à organização temporal local preservada dentro dos blocos, mas a diferença persiste em M15–M120 mesmo com blocos de 120 incrementos.

A distância percorrida por incremento apresenta comportamento distinto por escala: a série original fica relativamente baixa em M5–M30, próxima do nulo em M60 e muito acima do nulo em M120. Esse padrão também apareceu nos modelos global e condicionais.

O modelo C preserva o pareamento sinal-magnitude de cada incremento, mas não isola exclusivamente a dependência temporal dos sinais ou das magnitudes. A permutação altera as transições nas fronteiras e a posição temporal dos blocos. Não é possível atribuir o efeito a um único mecanismo.

### 14.10 Limitações específicas do modelo C

- As janelas móveis continuam sobrepostas e dependentes; as 91.313 janelas não são observações independentes.
- Existem 200 réplicas por tamanho de bloco. Percentis empíricos têm resolução de 0,5 ponto percentual e não são p-valores.
- A permutação cria muitas fronteiras artificiais, inclusive para blocos de 120 incrementos.
- Cada segmento pode terminar com um bloco parcial, que também participa da permutação.
- A preservação da ordem intrabloco não significa preservação de toda a dependência temporal.
- Os resultados são específicos ao ativo, período, resolução e amostra utilizados.
- Nenhum resultado demonstra causalidade, fractalidade, lei de potência ou capacidade preditiva.

### 14.11 Ponto de retomada

**ETAPA CONCLUÍDA:** modelos nulos global, condicionais A/B e modelo C por permutação de blocos executados e documentados. Os seis CSVs de resultados estão versionados em `data/analysis/null_models/`.

**Próxima etapa recomendada:** executar e analisar a auditoria de contaminação por fronteiras artificiais antes de decidir se é necessário um desenho alternativo (por exemplo, block bootstrap ou permutação circular). Não iniciar previsão/ML neste ponto.

# Auditoria de fronteiras

Seções originais preservadas; indicações de retomada no texto são históricas. Estado vigente: [PROJECT_STATE.md](../../../GOVERNANCE/PROJECT_STATE.md). Origem: README no commit c7df9020b2c0e4225cf81d89d7b48a79df5d7e70, linhas 995–1321. Referências numeradas remetem aos documentos do [índice](../../../GOVERNANCE/PROJECT_INDEX.md).

### 14.12 Auditoria de contaminação por fronteiras artificiais

Script:
- [audit_block_boundary_contamination.py](../src/analysis/audit_block_boundary_contamination.py)

A auditoria reconstrói as permutações do modelo C com a mesma seed (`20261215`) e a mesma ordem de execução, recuperando as posições exatas das junções artificiais. A reconstrução é validada contra os metadados de cada réplica em `block_shuffle_replicates.csv`; divergências interrompem a execução.

Cada janela é classificada como limpa (zero fronteiras artificiais) ou contaminada (uma ou mais fronteiras). Para cada réplica, escala e grupo, o script calcula as oito métricas na série original e na sintética usando exatamente os mesmos `start_index`, além da diferença pareada sintético menos original. Também calcula cobertura, número de fronteiras por janela e a quantidade de inícios comuns limpos simultaneamente nas cinco escalas.

Saídas versionadas:
- `data/analysis/null_models/block_boundary_contamination_coverage.csv`
- `data/analysis/null_models/block_boundary_contamination_metrics.csv`

**Status:** execução registrada e ambos os CSVs versionados; cobertura verificada em SC-011.3. Análise agregada das oito métricas documentada nas §§14.12.2–10; reprodução independente pendente. A classificação limpa/contaminada é diagnóstica e não constitui, por si só, uma correção inferencial. Janelas que atravessam gaps continuam excluídas pela regra original.

### 14.12.1 Cobertura limpa — verificação dos resultados versionados

Fonte: [CSV de cobertura](https://github.com/quattrovertical-cyber/portfolio-ciencia-de-dados/blob/9c35f5e8a9efb314758776d3e1eb8ca52b22f397/projeto_statistical_candles/testes_e_validacoes/statistical_candles/data/analysis/null_models/block_boundary_contamination_coverage.csv), blob `8170d976e9e444325d9bb9729e7e31ff1c7508f0`. Agregação direta das 6.000 linhas, sem reexecutar o modelo: média aritmética de clean_fraction × 100 nas 200 réplicas de cada combinação. Todos os denominadores são 91.313; nenhuma inconsistência em clean_windows + contaminated_windows = window_count ou clean_fraction = clean_windows/window_count (tolerância de conferência 1e-9).

| Bloco | M5 (%) | M15 (%) | M30 (%) | M60 (%) | M120 (%) | ALL_SCALES (%) |
|---:|---:|---:|---:|---:|---:|---:|
| 5 | 40,263796 | 0,000537 | 0 | 0 | 0 | 0 |
| 15 | 80,227114 | 14,333151 | 0,155602 | 0 | 0 | 0 |
| 30 | 90,223254 | 57,628684 | 8,767388 | 0,197699 | 0,000274 | 0,000274 |
| 60 | 95,223303 | 79,296190 | 55,417953 | 7,680807 | 0,340992 | 0,340992 |
| 120 | 97,621335 | 89,692453 | 77,799130 | 54,029569 | 10,045612 | 10,045612 |

Réplicas sem nenhuma janela limpa (de 200): bloco 5/M15: 156; bloco 5/M30, M60, M120 e ALL_SCALES: 200 cada; bloco 15/M60, M120 e ALL_SCALES: 200 cada; bloco 30/M120 e ALL_SCALES: 189 cada. Todas as demais combinações: zero réplicas sem janelas limpas.

A cobertura cai com a escala e cresce com o tamanho de bloco nesta amostra. Mesmo no bloco 120, somente cerca de 10,05% dos inícios são limpos simultaneamente nas cinco escalas. Grupos limpos muito pequenos ou ausentes limitam comparações; não representam necessariamente a população completa de janelas. Ausência de grupo limpo não equivale a diferença de métrica zero. A cobertura não quantifica isoladamente o efeito das fronteiras sobre as métricas. A análise pareada e a reprodução independente permanecem pendentes.

### 14.12.2 Eficiência direcional — diferenças pareadas (SC-011.4)

Fonte: [CSV de métricas](https://github.com/quattrovertical-cyber/portfolio-ciencia-de-dados/blob/9c35f5e8a9efb314758776d3e1eb8ca52b22f397/projeto_statistical_candles/testes_e_validacoes/statistical_candles/data/analysis/null_models/block_boundary_contamination_metrics.csv), blob `79cc9787f207d5ae1d56a34a5ac393289b58b8d5`. Agregação direta de mean_difference (sintético menos original) por bloco, escala e grupo, com peso igual por réplica não vazia. Conferência contra CSV de cobertura blob `8170d976e9e444325d9bb9729e7e31ff1c7508f0`: 10.000 registros, 1.345 vazios excluídos, nenhuma chave duplicada, nenhuma divergência de contagem ou diferença de médias (tolerância 1e-9). Contagens válidas iguais ao tamanho do grupo não vazio.

| Bloco | Escala | Limpo: média | n limpo | Contaminado: média | n positivo contaminado (de 200) |
|---:|---|---:|---:|---:|---:|
| 5 | M5 | -0,00024428 | 200 | 0,02228878 | 200 |
| 5 | M15 | -0,02543133 | 44 | 0,02283256 | 200 |
| 5 | M30 | — | 0 | 0,02188925 | 200 |
| 5 | M60 | — | 0 | 0,01968944 | 200 |
| 5 | M120 | — | 0 | 0,01347010 | 200 |
| 15 | M5 | -0,00013340 | 200 | 0,02013350 | 200 |
| 15 | M15 | 0,00000626 | 200 | 0,01057440 | 200 |
| 15 | M30 | -0,00012629 | 200 | 0,01109606 | 200 |
| 15 | M60 | — | 0 | 0,01321967 | 200 |
| 15 | M120 | — | 0 | 0,01010466 | 200 |
| 30 | M5 | 0,00000068 | 200 | 0,01469642 | 200 |
| 30 | M15 | 0,00006953 | 200 | 0,01059807 | 200 |
| 30 | M30 | 0,00064674 | 200 | 0,00692318 | 200 |
| 30 | M60 | -0,00013320 | 200 | 0,00983907 | 200 |
| 30 | M120 | -0,02604218 | 11 | 0,00846065 | 200 |
| 60 | M5 | 0,00008462 | 200 | 0,01820339 | 200 |
| 60 | M15 | -0,00030309 | 200 | 0,01183448 | 200 |
| 60 | M30 | -0,00105769 | 200 | 0,00957714 | 200 |
| 60 | M60 | -0,00058555 | 200 | 0,00765691 | 200 |
| 60 | M120 | -0,00072337 | 200 | 0,00615895 | 200 |
| 120 | M5 | -0,00001511 | 200 | 0,01930810 | 197 |
| 120 | M15 | -0,00010647 | 200 | 0,01356687 | 199 |
| 120 | M30 | -0,00109460 | 200 | 0,01383388 | 200 |
| 120 | M60 | -0,00111121 | 200 | 0,00980383 | 200 |
| 120 | M120 | 0,00021176 | 200 | 0,00440933 | 200 |

Nas 18 combinações limpas com 200 réplicas não vazias, o módulo da diferença média não supera 0,00112. Nas 25 combinações contaminadas, a média é positiva; 4.996/5.000 registros contaminados têm diferença estritamente positiva. Os dois grupos limpos com poucas réplicas (44 e 11) têm cobertura ínfima e não são comparáveis diretamente aos demais. O padrão associa fronteiras artificiais a maior eficiência sintética, mas não identifica efeito causal isolado: seleção de janelas e deslocamento temporal de blocos permanecem possíveis mecanismos. Não se trata de teste inferencial nem reprodução independente.

Observação de semântica: em 8.561 dos 8.655 registros não vazios, median_difference difere de synthetic_median - original_median (tolerância 1e-9). A inspeção do script em SC-011.6.1 confirmou que median_difference é a mediana das diferenças pareadas por janela, não a diferença das medianas marginais (ver §14.12.4). Essa comparação não é um teste válido de consistência da coluna. A presente análise usa exclusivamente mean_difference.

### 14.12.3 Distância percorrida por incremento — diferenças pareadas (SC-011.5)

Métrica `path_length_per_increment`: soma dos módulos dos incrementos dividida pelo número de incrementos da janela (script blob `1141a7483a44f87b0f66392ee0dbef08994542b1`). Mesmas fontes e procedimento de agregação de §14.12.2: média de mean_difference (sintético menos original), peso igual por réplica não vazia. Dos 10.000 registros, 1.345 vazios excluídos; zero duplicatas, zero divergências de contagem frente à cobertura ou de contagens válidas e zero inconsistências de diferença de médias (1e-9). Não houve recálculo das janelas.

| Bloco | Escala | Limpo: média | n limpo | Contaminado: média | n positivo contaminado (de 200) |
|---:|---|---:|---:|---:|---:|
| 5 | M5 | -0,001455 | 200 | 0,014522 | 200 |
| 5 | M15 | 0,039334 | 44 | 0,007922 | 200 |
| 5 | M30 | — | 0 | 0,005604 | 200 |
| 5 | M60 | — | 0 | -0,001501 | 43 |
| 5 | M120 | — | 0 | -0,014262 | 0 |
| 15 | M5 | -0,000466 | 200 | 0,040078 | 200 |
| 15 | M15 | 0,000851 | 200 | 0,008452 | 200 |
| 15 | M30 | 0,004176 | 200 | 0,005124 | 192 |
| 15 | M60 | — | 0 | -0,001819 | 52 |
| 15 | M120 | — | 0 | -0,014407 | 0 |
| 30 | M5 | 0,001818 | 200 | 0,072666 | 200 |
| 30 | M15 | 0,003123 | 200 | 0,015660 | 200 |
| 30 | M30 | 0,005308 | 200 | 0,006089 | 185 |
| 30 | M60 | 0,018394 | 200 | -0,001305 | 72 |
| 30 | M120 | -0,202518 | 11 | -0,014296 | 0 |
| 60 | M5 | 0,003531 | 200 | 0,098356 | 200 |
| 60 | M15 | 0,001943 | 200 | 0,030370 | 200 |
| 60 | M30 | 0,001093 | 200 | 0,011026 | 182 |
| 60 | M60 | 0,003653 | 200 | -0,001813 | 83 |
| 60 | M120 | 0,011625 | 200 | -0,013973 | 0 |
| 120 | M5 | 0,005271 | 200 | 0,183310 | 200 |
| 120 | M15 | 0,000327 | 200 | 0,085737 | 200 |
| 120 | M30 | -0,006696 | 200 | 0,053951 | 200 |
| 120 | M60 | -0,006639 | 200 | 0,007656 | 148 |
| 120 | M120 | -0,005665 | 200 | -0,013582 | 18 |

Nas contaminadas, médias positivas em M5–M30 para todos os blocos e negativas em M120 para todos os blocos; M60 muda de sinal no bloco 120. Em M5, a diferença contaminada cresce monotonicamente com o tamanho do bloco, enquanto a limpa permanece entre -0,001455 e +0,005271. Nas 18 combinações limpas com 200 réplicas não vazias, o módulo da média não excede 0,018394; isso não implica cobertura elevada nem equivalência. Bloco 30/M60 tem apenas 0,197699% de cobertura limpa média; bloco 5/M15 e 30/M120 têm somente 44 e 11 réplicas não vazias e médias instáveis, com extremos de diferenças por réplica de -2,5425 a +1,738929 e -1,657521 a +0,978235, respectivamente.

O padrão por escala é compatível com o contraste descritivo de §14.8, mas não identifica efeito causal das fronteiras. A métrica é aditiva nos módulos dos incrementos; a permutação preserva esses módulos globalmente, mas altera sua posição e sua representação nos subconjuntos de janelas. Seleção, sobreposição e cobertura desigual impedem interpretar a diferença como efeito isolado de junção. Não é teste inferencial nem reprodução independente.

### 14.12.4 Semântica das diferenças pareadas (SC-011.6.1)

Inspeção de `summarize_group` no [script de auditoria](../src/analysis/audit_block_boundary_contamination.py), blob `1141a7483a44f87b0f66392ee0dbef08994542b1`: para cada bloco, réplica, escala, grupo e métrica, acumula `simulated - observed` nas mesmas janelas e calcula `median_difference` com `safe_median(values["difference"])`. Portanto, a coluna representa a mediana das diferenças sintético menos original, não a diferença das medianas marginais. `safe_median` usa `np.nanmedian` quando existe valor finito e retorna NaN caso contrário. A discrepância de 8.561/8.655 registros em §14.12.2 não demonstra erro. Esta confirmação é semântica, não reprodução numérica independente.

Para `alternation_rate`, janelas com menos de dois incrementos não nulos recebem NaN; as médias marginais podem ter conjuntos válidos diferentes, de modo que sua subtração não é necessariamente a média pareada. A verificação independente deverá respeitar a população pareada válida. As seis métricas restantes serão resumidas individualmente; nenhuma nova execução do modelo C nesta unidade.

### 14.12.5 Taxa de movimentos positivos (SC-011.6.2)

`positive_move_rate`: proporção de incrementos estritamente positivos. Agregação JavaScript dos CSVs de §14.12.2, mesmos blobs, peso igual por réplica não vazia. 10.000 registros, 1.345 vazios, zero duplicatas ou inconsistências de cobertura, contagens válidas e diferença de médias (1e-9). Diferenças em proporção, sintético menos original.

| Bloco | Escala | Limpo: média | n limpo | Contaminado: média | n positivo contaminado (de 200) |
|---:|---|---:|---:|---:|---:|
| 5 | M5 | 0.000462831 | 200 | -0.000127986 | 87 |
| 5 | M15 | 0.003246753 | 44 | 0.000096286 | 121 |
| 5 | M30 | — | 0 | 0.000053348 | 113 |
| 5 | M60 | — | 0 | 0.000069336 | 115 |
| 5 | M120 | — | 0 | 0.000062382 | 118 |
| 15 | M5 | 0.000886518 | 200 | -0.003259480 | 2 |
| 15 | M15 | 0.000423826 | 200 | -0.000001742 | 101 |
| 15 | M30 | 0.000919885 | 200 | 0.000018624 | 99 |
| 15 | M60 | — | 0 | 0.000048725 | 105 |
| 15 | M120 | — | 0 | 0.000028255 | 106 |
| 30 | M5 | 0.000687456 | 200 | -0.004932155 | 0 |
| 30 | M15 | 0.000335893 | 200 | -0.000163282 | 77 |
| 30 | M30 | 0.000546897 | 200 | 0.000026749 | 99 |
| 30 | M60 | 0.000267386 | 200 | 0.000074747 | 112 |
| 30 | M120 | 0.006899351 | 11 | 0.000064753 | 107 |
| 60 | M5 | 0.000382228 | 200 | -0.004954207 | 7 |
| 60 | M15 | 0.000085459 | 200 | 0.000203220 | 106 |
| 60 | M30 | -0.000070970 | 200 | 0.000222292 | 121 |
| 60 | M60 | 0.000503812 | 200 | 0.000044139 | 100 |
| 60 | M120 | 0.001217586 | 200 | 0.000063646 | 105 |
| 120 | M5 | 0.000151419 | 200 | -0.006882453 | 29 |
| 120 | M15 | -0.000047558 | 200 | 0.000325550 | 109 |
| 120 | M30 | -0.000028721 | 200 | -0.000078048 | 99 |
| 120 | M60 | 0.000294022 | 200 | -0.000322000 | 82 |
| 120 | M120 | 0.000259754 | 200 | -0.000007752 | 96 |

M5 contaminadas apresentam diferença média negativa crescente em módulo com o tamanho do bloco; limpas M5 têm médias positivas pequenas. Nas demais escalas contaminadas o módulo máximo é 0,000325550. Grupos limpos esparsos exigem ressalva. As três taxas de sinal somam um por janela, portanto a interpretação deve considerar também movimentos negativos e nulos. Seleção de janelas e deslocamento dos blocos impedem atribuição causal isolada. Não houve recálculo nem reprodução independente.

### 14.12.6 Taxa de movimentos negativos (SC-011.6.3)

`negative_move_rate`: proporção de incrementos estritamente negativos. Mesmos CSVs e método de §14.12.5, diferenças sintético menos original em proporção, peso igual por réplica não vazia. 10.000 registros, 1.345 vazios, zero duplicatas ou inconsistências de cobertura, contagens válidas e diferença de médias (1e-9). Todas as combinações contaminadas têm 200 réplicas válidas.

| Bloco | Escala | Limpo: média | n limpo | Contaminado: média |
|---:|---|---:|---:|---:|
| 5 | M5 | -0.000683450 | 200 | -0.000151226 |
| 5 | M15 | -0.004058442 | 44 | -0.000346936 |
| 5 | M30 | — | 0 | -0.000310890 |
| 5 | M60 | — | 0 | -0.000390957 |
| 5 | M120 | — | 0 | -0.000394829 |
| 15 | M5 | -0.001091409 | 200 | 0.002811530 |
| 15 | M15 | -0.000644670 | 200 | -0.000255046 |
| 15 | M30 | -0.001417936 | 200 | -0.000277104 |
| 15 | M60 | — | 0 | -0.000370834 |
| 15 | M120 | — | 0 | -0.000362311 |
| 30 | M5 | -0.000925346 | 200 | 0.004524098 |
| 30 | M15 | -0.000586617 | 200 | -0.000094296 |
| 30 | M30 | -0.000737285 | 200 | -0.000295672 |
| 30 | M60 | -0.000777683 | 200 | -0.000399277 |
| 30 | M120 | -0.013440604 | 11 | -0.000401488 |
| 60 | M5 | -0.000618610 | 200 | 0.004572274 |
| 60 | M15 | -0.000361919 | 200 | -0.000320005 |
| 60 | M30 | -0.000215239 | 200 | -0.000426224 |
| 60 | M60 | -0.000510674 | 200 | -0.000383092 |
| 60 | M120 | -0.001454237 | 200 | -0.000394448 |
| 120 | M5 | -0.000388054 | 200 | 0.006521149 |
| 120 | M15 | -0.000248737 | 200 | -0.000042987 |
| 120 | M30 | -0.000282571 | 200 | 0.000081550 |
| 120 | M60 | -0.000434464 | 200 | -0.000157728 |
| 120 | M120 | -0.000326800 | 200 | -0.000334316 |

Em M5 contaminadas, blocos 15–120, o aumento médio de movimentos negativos compensa predominantemente a redução de positivos de §14.12.5; bloco 5 é exceção, ambas diminuem. Limpas M5 têm diferenças negativas em todos os blocos. Demais escalas contaminadas têm módulo máximo 0,000426224. Grupos limpos esparsos (5/M15 e 30/M120) exigem ressalva. A próxima unidade verificará diretamente a taxa de movimentos nulos. Seleção, cobertura desigual e dependência das janelas impedem atribuição causal isolada. Não houve recálculo nem reprodução independente.

### 14.12.7 Taxa de movimentos nulos e fechamento direcional (SC-011.6.4)

`zero_move_rate`: proporção de incrementos nulos. Agregação JavaScript dos CSVs versionados de §14.12.2, blobs conferidos, peso igual por réplica válida; diferença sintético menos original. 10.000 registros, 1.345 vazios excluídos, zero duplicatas, divergências de cobertura, contagens válidas, inconsistências de médias ou taxas marginais fora de [0,1]. Nas 8.655 chaves não vazias, fechamento das três médias marginais (original e sintética, soma 1) e das diferenças (soma 0) sem violações a 1e-9; máximo resíduo absoluto 1,000089e-12. Não faltaram métricas nas 10.000 chaves.

| Bloco | Escala | Limpo: média | n limpo | Contaminado: média | n positivo contaminado (de 200) |
|---:|---|---:|---:|---:|---:|
| 5 | M5 | 0.000220619 | 200 | 0.000279212 | 200 |
| 5 | M15 | 0.000811688 | 44 | 0.000250650 | 200 |
| 5 | M30 | — | 0 | 0.000257542 | 200 |
| 5 | M60 | — | 0 | 0.000321621 | 200 |
| 5 | M120 | — | 0 | 0.000332447 | 200 |
| 15 | M5 | 0.000204891 | 200 | 0.000447950 | 197 |
| 15 | M15 | 0.000220844 | 200 | 0.000256788 | 198 |
| 15 | M30 | 0.000498052 | 200 | 0.000258480 | 199 |
| 15 | M60 | — | 0 | 0.000322109 | 200 |
| 15 | M120 | — | 0 | 0.000334056 | 200 |
| 30 | M5 | 0.000237890 | 200 | 0.000408057 | 175 |
| 30 | M15 | 0.000250724 | 200 | 0.000257578 | 190 |
| 30 | M30 | 0.000190388 | 200 | 0.000268923 | 197 |
| 30 | M60 | 0.000510297 | 200 | 0.000324530 | 200 |
| 30 | M120 | 0.006541253 | 11 | 0.000336735 | 200 |
| 60 | M5 | 0.000236382 | 200 | 0.000381933 | 157 |
| 60 | M15 | 0.000276459 | 200 | 0.000116785 | 140 |
| 60 | M30 | 0.000286208 | 200 | 0.000203932 | 180 |
| 60 | M60 | 0.000006863 | 200 | 0.000338952 | 200 |
| 60 | M120 | 0.000236651 | 200 | 0.000330801 | 200 |
| 120 | M5 | 0.000236634 | 200 | 0.000361304 | 120 |
| 120 | M15 | 0.000296295 | 200 | -0.000282562 | 62 |
| 120 | M30 | 0.000311292 | 200 | -0.000003502 | 108 |
| 120 | M60 | 0.000140443 | 200 | 0.000479728 | 194 |
| 120 | M120 | 0.000067046 | 200 | 0.000342068 | 199 |

Todas as 20 combinações limpas não vazias têm diferença média positiva, incluindo as duas esparsas (5/M15 e 30/M120). Nas contaminadas, 23 de 25 médias são positivas; exceções bloco 120/M15 e M30. Em M5 contaminadas, o aumento médio de nulos varia entre 0,000279212 e 0,000447950, menor que a redistribuição entre positivos e negativos nos blocos 15–120. O fechamento confirma a consistência agregada da composição direcional, não a organização sequencial nem a correção independente por janela. Cobertura desigual, seleção e dependência das janelas limitam a interpretação; não houve recálculo nem reprodução independente. A próxima métrica é alternation_rate, com população válida potencialmente distinta.

### 14.12.8 Taxa de alternância (SC-011.6.5)

`alternation_rate`: proporção de mudanças de sinal entre movimentos não nulos consecutivos na sequência filtrada; indefinida se houver menos de dois incrementos não nulos. Agregação JavaScript dos CSVs versionados de §14.12.2, com os blobs dos dois CSVs e do script conferidos conforme CP-021a. Média de `mean_difference` (sintético − original), peso igual por réplica com diferença definida, sem recálculo. 10.000 registros, 1.345 grupos sem janelas e sem diferença definida, 8.655 diferenças definidas; zero duplicatas, chaves ausentes, divergências de cobertura, inconsistências de contagens marginais ou violações dos limites numéricos conferidos. Todas as combinações contaminadas têm 200 réplicas válidas.

Nos 7.654 registros não vazios com ambas as contagens marginais completas, a diferença pareada coincide com a diferença das médias marginais a 1e-9 (resíduo máximo 1,0001084162214458e-12). Nos outros 1.001 registros, pelo menos uma população marginal é parcial e a diferença pareada está definida; 977 apresentam diferença frente à subtração das médias marginais acima de 1e-9. Essa igualdade não é critério de consistência para populações válidas potencialmente distintas. O CSV não informa a contagem de pares válidos nem a interseção das máscaras; não é possível verificar integralmente o denominador pareado ou identificar a configuração exata das máscaras a partir desses agregados.

| Bloco | Escala | Média limpa | n limpa | Média contaminada | n positivo contaminado |
|---:|---|---:|---:|---:|---:|
| 5 | M5 | 0.000690270 | 200 | 0.001064401 | 155 |
| 5 | M15 | 0.015085293 | 44 | 0.000920065 | 166 |
| 5 | M30 | — | 0 | 0.000866457 | 164 |
| 5 | M60 | — | 0 | 0.000659941 | 152 |
| 5 | M120 | — | 0 | 0.000693736 | 156 |
| 15 | M5 | 0.000495507 | 200 | 0.004159012 | 189 |
| 15 | M15 | 0.000773533 | 200 | 0.001295603 | 196 |
| 15 | M30 | 0.000341541 | 200 | 0.001153372 | 197 |
| 15 | M60 | — | 0 | 0.000932862 | 190 |
| 15 | M120 | — | 0 | 0.000956457 | 192 |
| 30 | M5 | 0.000091916 | 200 | 0.006951161 | 193 |
| 30 | M15 | 0.000212718 | 200 | 0.001595699 | 189 |
| 30 | M30 | -0.000055354 | 200 | 0.000789435 | 182 |
| 30 | M60 | -0.002152235 | 200 | 0.000505209 | 165 |
| 30 | M120 | -0.010666958 | 11 | 0.000530157 | 170 |
| 60 | M5 | 0.000262537 | 200 | 0.003848735 | 154 |
| 60 | M15 | 0.000561336 | 200 | -0.000021166 | 95 |
| 60 | M30 | 0.000671660 | 200 | -0.000020770 | 100 |
| 60 | M60 | -0.000558398 | 200 | 0.000178924 | 122 |
| 60 | M120 | -0.001806473 | 200 | 0.000133459 | 125 |
| 120 | M5 | 0.000372852 | 200 | 0.002880318 | 127 |
| 120 | M15 | 0.000808065 | 200 | -0.002639093 | 45 |
| 120 | M30 | 0.001065383 | 200 | -0.001932472 | 41 |
| 120 | M60 | 0.001091223 | 200 | -0.000869591 | 54 |
| 120 | M120 | 0.000129751 | 200 | 0.000242145 | 124 |

Nas janelas contaminadas, 20 das 25 médias são positivas. M5 é positiva nos cinco blocos, com máximo no bloco 30 (+0,006951161, ou +0,6951161 ponto percentual), sem monotonicidade em função do bloco. No bloco 120, M15/M30/M60 apresentam médias negativas, enquanto M120 permanece positiva; no bloco 60, M15/M30 têm médias negativas próximas de zero. Nas janelas limpas com 200 réplicas válidas, o maior módulo é 0,002152235 (30/M60). Os valores maiores em módulo de 5/M15 (44 réplicas) e 30/M120 (11 réplicas) exigem ressalva por cobertura esparsa. A distinção entre grupos é diagnóstica, condicionada à seleção de janelas e à posição das fronteiras; janelas sobrepostas são dependentes. Não se infere causalidade, fractalidade, memória ou capacidade preditiva. Não houve recálculo nem reprodução independente. Evidência agregada: CP-021a, commit `9d73f3faa7c5ab2731c8446e0da02bfa6696a0a0`.


#### 14.12.9 — Maior sequência positiva relativa (max_positive_run_ratio)

A métrica é o comprimento da maior sequência contígua de incrementos positivos dividido por w−1 (zero quando não há sinais positivos), conforme o script `statistical_candles/src/analysis/audit_block_boundary_contamination.py`, blob `1141a7483a44f87b0f66392ee0dbef08994542b1`. Todas as janelas têm valor definido. Agregação JavaScript de `mean_difference` (sintético − original), com peso igual por réplica válida, dos CSVs de métricas e cobertura versionados em CP-015; sem recálculo. Evidência CP-023a, commit `5017d2f200799cbaa3134c4e7a4d6d5e6c43737f`.

| Bloco | Escala | Média limpa | n limpa | Média contaminada | n contaminada | n positivo contaminado |
|---:|---|---:|---:|---:|---:|---:|
| 5 | M5 | 0.000899280 | 200 | -0.001145395 | 200 | 9 |
| 5 | M15 | -0.015016234 | 44 | 0.001224715 | 200 | 198 |
| 5 | M30 | — | 0 | 0.001650719 | 200 | 199 |
| 5 | M60 | — | 0 | 0.001403533 | 200 | 199 |
| 5 | M120 | — | 0 | 0.001182952 | 200 | 199 |
| 15 | M5 | 0.000832870 | 200 | -0.004437421 | 200 | 0 |
| 15 | M15 | 0.000685226 | 200 | 0.000393825 | 200 | 161 |
| 15 | M30 | 0.001684793 | 200 | 0.000820589 | 200 | 194 |
| 15 | M60 | — | 0 | 0.000756810 | 200 | 198 |
| 15 | M120 | — | 0 | 0.000699935 | 200 | 200 |
| 30 | M5 | 0.000747977 | 200 | -0.007074180 | 200 | 0 |
| 30 | M15 | 0.000305952 | 200 | 0.000029243 | 200 | 108 |
| 30 | M30 | 0.000492914 | 200 | 0.000379163 | 200 | 163 |
| 30 | M60 | 0.000941536 | 200 | 0.000299329 | 200 | 168 |
| 30 | M120 | 0.007639419 | 11 | 0.000342771 | 200 | 187 |
| 60 | M5 | 0.000351095 | 200 | -0.005211183 | 200 | 10 |
| 60 | M15 | 0.000208415 | 200 | 0.000868768 | 200 | 166 |
| 60 | M30 | 0.000149074 | 200 | 0.000801179 | 200 | 189 |
| 60 | M60 | 0.000143273 | 200 | 0.000309263 | 200 | 169 |
| 60 | M120 | -0.000084197 | 200 | 0.000344288 | 200 | 194 |
| 120 | M5 | 0.000094724 | 200 | -0.007068737 | 200 | 26 |
| 120 | M15 | 0.000103472 | 200 | 0.000918556 | 200 | 132 |
| 120 | M30 | 0.000173801 | 200 | 0.000692013 | 200 | 133 |
| 120 | M60 | 0.000170629 | 200 | 0.000337662 | 200 | 144 |
| 120 | M120 | 0.000178502 | 200 | 0.000274237 | 200 | 183 |

Dos 10.000 registros, 1.345 são grupos sem janelas e 8.655 têm diferença definida. Zero duplicatas, chaves ausentes, inconsistências de cobertura, contagens válidas, limites ou diferenças de médias a 1e-9; resíduo máximo 1,000054e-12. Cobertura ALL_SCALES excluída da matriz por escala.

M5 contaminada apresenta média negativa nos cinco blocos, com mínimo no bloco 30 (−0,007074180); nos blocos 15 e 30 nenhuma réplica contaminada tem diferença positiva. As outras 20 combinações contaminadas apresentam média positiva. M5 limpa apresenta média positiva nos cinco blocos. Grupos limpos esparsos (5/M15: 44 réplicas; 30/M120: 11) e grupos vazios limitam comparações. São contrastes descritivos de populações selecionadas, não evidência causal de efeito de fronteira; janelas sobrepostas são dependentes. Não inferir significância, horizonte de memória, fractalidade ou previsão. A lacuna de contagem pareada de alternância (§14.12.8) permanece. Não houve reprodução independente nem alteração de scripts/dados.


### 14.12.10 — Sequência negativa máxima (SC-011.6.7)

A métrica `max_negative_run_ratio` é a maior sequência contígua de sinais −1 dividida pelo número de incrementos da janela, com zero na ausência dessa sequência. A inspeção do script (blob 1141a7483a44f87b0f66392ee0dbef08994542b1) confirma sua definição para todas as janelas. Agregação dos CSVs versionados CP-015, sem recálculo, por bloco/escala/grupo, com peso igual por réplica válida. Diferenças: sintético menos original.

| Bloco | Escala | Média limpa | n limpa | Média contaminada | n contaminada | n positivo contaminado |
|---:|---|---:|---:|---:|---:|---:|
| 5 | M5 | -0.001334563 | 200 | -0.000939297 | 200 | 21 |
| 5 | M15 | -0.016233766 | 44 | -0.000287099 | 200 | 66 |
| 5 | M30 | — | 0 | -0.000033430 | 200 | 93 |
| 5 | M60 | — | 0 | 0.000023851 | 200 | 100 |
| 5 | M120 | — | 0 | -0.000057235 | 200 | 84 |
| 15 | M5 | -0.001301951 | 200 | 0.000931126 | 200 | 150 |
| 15 | M15 | -0.000934781 | 200 | -0.000577584 | 200 | 20 |
| 15 | M30 | -0.001575676 | 200 | -0.000495776 | 200 | 16 |
| 15 | M60 | — | 0 | -0.000437100 | 200 | 15 |
| 15 | M120 | — | 0 | -0.000382289 | 200 | 17 |
| 30 | M5 | -0.000959862 | 200 | 0.001858240 | 200 | 158 |
| 30 | M15 | -0.000666658 | 200 | -0.000252428 | 200 | 68 |
| 30 | M30 | -0.000479517 | 200 | -0.000548163 | 200 | 14 |
| 30 | M60 | -0.000536806 | 200 | -0.000493126 | 200 | 8 |
| 30 | M120 | -0.001480138 | 11 | -0.000353262 | 200 | 8 |
| 60 | M5 | -0.000699529 | 200 | 0.001902800 | 200 | 138 |
| 60 | M15 | -0.000502246 | 200 | -0.000047527 | 200 | 101 |
| 60 | M30 | -0.000332374 | 200 | -0.000453324 | 200 | 49 |
| 60 | M60 | 0.000044595 | 200 | -0.000436829 | 200 | 14 |
| 60 | M120 | 0.000068952 | 200 | -0.000284638 | 200 | 13 |
| 120 | M5 | -0.000526499 | 200 | 0.004461413 | 200 | 156 |
| 120 | M15 | -0.000505656 | 200 | 0.001729827 | 200 | 144 |
| 120 | M30 | -0.000205949 | 200 | -0.000321086 | 200 | 79 |
| 120 | M60 | 0.000008819 | 200 | -0.000404459 | 200 | 53 |
| 120 | M120 | -0.000036166 | 200 | -0.000114162 | 200 | 58 |

Foram conferidos 10.000 registros, dos quais 1.345 vazios e 8.655 com diferenças definidas. Não foram detectadas duplicatas, chaves esperadas ausentes, inconsistências de cobertura, contagens válidas, limites ou diferença de médias à tolerância de 1e-9; resíduo máximo 1,000049e-12. Cobertura ALL_SCALES excluída da matriz. Evidência primária agregada: CP-025a, commit 63ebadf1fb78ff6c3585b80b7ac6946c38c36241.

Em M5, médias limpas negativas em todos os blocos; contaminadas negativas no bloco 5 e positivas nos quatro demais, máximo no bloco 120 (+0,004461413). No conjunto das 25 células contaminadas, seis médias positivas e 19 negativas. Células limpas bloco 5/M15 (44 réplicas) e 30/M120 (11) exigem cautela; grupos vazios não equivalem a diferenças zero. Grupos limpos/contaminados são diagnósticos sujeitos à seleção e à posição das fronteiras. Janelas sobrepostas são dependentes; não há teste inferencial, reprodução independente, evidência causal, horizonte de memória ou previsão. A lacuna de contagem pareada da alternância permanece conforme §14.12.8.


### 14.12.11 — Reconciliação final das evidências (SC-011.6.8)

As §§14.12.1–10 e os checkpoints CP-008/010/012/014/016/018/020/022/024/026 documentam cobertura e oito métricas dos CSVs versionados, sem recálculo. SC-011 encerra a recuperação delimitada de evidências. SC-009 permanece REGISTRADA: verificações agregadas recuperadas, mas log/comando integral e verificação histórica das junções com block_shuffle_replicates.csv não recuperados (CP-004). SC-010 permanece REGISTRADA quanto à interpretação histórica integral não recuperada (CP-006); os resumos quantitativos verificados substituem as lacunas para a finalidade delimitada de SC-011, não comprovam a identidade com aquela interpretação. A contagem pareada de alternância permanece indisponível (§14.12.8). Grupos vazios e esparsos, seleção por fronteiras e dependência de janelas limitam interpretação; percentis empíricos não são p-valores. Nenhuma inferência causal, de fractalidade, memória ou previsão. Próxima etapa: especificar reprodução independente (SC-012), sem executá-la antes de fixar critérios.


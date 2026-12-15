# Fundação e análise exploratória

Seções originais preservadas; indicações de retomada no texto são históricas. Estado vigente: [PROJECT_STATE.md](../../../GOVERNANCE/PROJECT_STATE.md). Origem: README no commit c7df9020b2c0e4225cf81d89d7b48a79df5d7e70, linhas 259–340, 472–735. Referências numeradas remetem aos documentos do [índice](../../../GOVERNANCE/PROJECT_INDEX.md).

## 6. Resultados e auditorias

### 6.1 Quantidade de janelas

| Escala | Janelas |
|---|---:|
| M5 | 99.708 |
| M15 | 98.978 |
| M30 | 97.883 |
| M60 | 95.693 |
| M120 | 91.313 |
| **Total** | **483.575** |

Todas as escalas passaram pelas auditorias de construção e indexação.

### 6.2 Distribuição

Auditoria aprovada nas cinco escalas.

Observações registradas:
- A dispersão dos preços aumenta com o tamanho da janela.
- A assimetria média permanece relativamente próxima de zero.
- O excesso de curtose das variações muda entre escalas.
- As estimativas de assimetria e curtose do M5 são instáveis devido ao pequeno número de observações.

### 6.3 Amplitude

Auditoria aprovada nas cinco escalas.

| Característica | M5 | M15 | M30 | M60 | M120 |
|---|---:|---:|---:|---:|---:|
| Amplitude total | 5,39 | 9,55 | 13,70 | 19,73 | 28,35 |
| Corpo absoluto | 2,74 | 4,81 | 6,86 | 9,78 | 14,38 |
| Proporção do corpo | 46,81% | 46,17% | 45,94% | 45,61% | 46,18% |
| Posição do fechamento | 49,61% | 49,75% | 50,12% | 50,44% | 50,79% |

Achados descritivos: a proporção média do corpo permanece próxima de 46%, e a posição média do fechamento permanece próxima do centro da amplitude.

### 6.4 Trajetória

Auditoria aprovada nas cinco escalas.

| Característica | M5 | M15 | M30 | M60 | M120 |
|---|---:|---:|---:|---:|---:|
| Distância percorrida | 4,80 | 16,82 | 34,92 | 71,48 | 144,63 |
| Eficiência direcional | 0,513 | 0,272 | 0,190 | 0,133 | 0,096 |
| Alternâncias médias | 1,48 | 6,44 | 13,88 | 28,76 | 58,53 |

A eficiência direcional média diminui conforme aumenta o tamanho da janela. O deslocamento líquido passa a representar uma parcela menor da distância total percorrida. Isso também é influenciado pelo maior número de movimentos e pelo cancelamento entre deslocamentos positivos e negativos. Não é, isoladamente, evidência de mudança de regime ou fractalidade.

### 6.5 Dinâmica

Auditoria aprovada nas cinco escalas.

**Integridade da auditoria:**
- 483.575 janelas verificadas.
- Seis métricas recalculadas diretamente dos fechamentos M1.
- Nenhum valor ausente ou infinito.
- Nenhuma divergência entre os valores armazenados e o recálculo.
- Identificadores, ordem, escalas e datas conferidos.

Médias das características por escala:

| Métrica | M5 | M15 | M30 | M60 | M120 |
|---|---:|---:|---:|---:|---:|
| Aceleração absoluta média | 1,710 | 1,711 | 1,715 | 1,725 | 1,730 |
| Desvio da aceleração | 2,191 | 2,205 | 2,224 | 2,260 | 2,291 |
| Maior aceleração | 2,093 | 3,824 | 4,769 | 5,821 | 7,009 |
| Menor aceleração | -2,094 | -3,823 | -4,770 | -5,837 | -7,028 |
| Mudança de intensidade | -0,002 | -0,003 | -0,003 | -0,002 | 0,025 |
| Desvio da intensidade | 0,865 | 0,963 | 1,003 | 1,045 | 1,081 |

Achados descritivos:
- A aceleração absoluta média varia pouco entre escalas.
- Os extremos de aceleração aumentam em magnitude com o tamanho da janela.
- A variabilidade da intensidade também cresce entre M5 e M120.
- A mudança média de intensidade permanece próxima de zero, com valor positivo em M120.

Essas médias não demonstram, por si só, significância estatística, relação causal, fractalidade ou capacidade preditiva. A dependência entre janelas sobrepostas deve ser considerada em qualquer inferência posterior.

---

## 11. Integração das características multiescala

### 11.1 Objetivo

Consolidar Distribution, Amplitude, Trajectory e Dynamics em uma única base, mantendo os metadados que permitem identificar cada janela e relacioná-la entre escalas.

### 11.2 Construção

Scripts:
- [build_multiscale_dataset.py](../../../statistical_candles/src/analysis/build_multiscale_dataset.py)
- [validate_multiscale_dataset.py](../src/analysis/validate_multiscale_dataset.py)

Arquivo gerado: `statistical_candles/data/analysis/multiscale_features.parquet`

A integração é feita por `window_id` dentro de cada escala, após validar a correspondência dos metadados com o índice original. As escalas são então empilhadas em formato longo: uma linha por janela e escala.

O alinhamento entre escalas utiliza `start_index`, que identifica a posição inicial da janela na série M1 original. Não se utiliza `window_id` para relacionar escalas diferentes, pois os identificadores são locais a cada escala.

### 11.3 Resultado

| Item | Resultado |
|---|---:|
| Registros totais | 483.575 |
| Colunas | 58 |
| Métricas integradas | 50 |
| Inícios comuns às cinco escalas | 91.313 |
| Valores ausentes | 0 |
| Valores infinitos | 0 |

| Escala | Registros |
|---|---:|
| M5 | 99.708 |
| M15 | 98.978 |
| M30 | 97.883 |
| M60 | 95.693 |
| M120 | 91.313 |

### 11.4 Auditoria

A auditoria foi aprovada. Foram verificados:
- Estrutura e quantidade de registros por escala.
- Identificadores.
- Ausência de valores nulos e infinitos.
- Correspondência dos inícios comuns entre as cinco escalas.
- Datas iniciais.
- Segmentos contínuos.

Os 91.313 inícios comuns correspondem à quantidade de janelas M120 e possuem correspondência nas demais escalas.

### 11.5 Limites para a próxima fase

A base integrada está pronta para análise descritiva. Isso não significa que as janelas sejam independentes: a sobreposição permanece e deverá ser considerada em inferência e validação.

A próxima etapa deverá primeiro caracterizar a distribuição das métricas por escala e suas mudanças de magnitude. Comparações diretas de valores absolutos devem ser interpretadas com cuidado quando a métrica cresce mecanicamente com o tamanho da janela.


---

## 12. Análise descritiva multiescala

### 12.1 Objetivo e execução

Caracterizar a distribuição das 50 métricas integradas em cada uma das cinco escalas, antes de iniciar análises relacionais ou inferenciais.

Script:
- [compute_multiscale_descriptive.py](../src/analysis/compute_multiscale_descriptive.py)

Entrada: `statistical_candles/data/analysis/multiscale_features.parquet`.

Saídas:
- [multiscale_descriptive.csv](https://github.com/quattrovertical-cyber/portfolio-ciencia-de-dados/blob/9c35f5e8a9efb314758776d3e1eb8ca52b22f397/projeto_statistical_candles/testes_e_validacoes/statistical_candles/data/analysis/descriptive/multiscale_descriptive.csv)
- [multiscale_descriptive.parquet](https://github.com/quattrovertical-cyber/portfolio-ciencia-de-dados/blob/9c35f5e8a9efb314758776d3e1eb8ca52b22f397/projeto_statistical_candles/testes_e_validacoes/statistical_candles/data/analysis/descriptive/multiscale_descriptive.parquet)

Execução, a partir de `statistical_candles/`:

```powershell
uv run python src/analysis/compute_multiscale_descriptive.py
```

### 12.2 Estatísticas calculadas

Para cada métrica e escala:
- Quantidade de observações.
- Média e mediana.
- Desvio-padrão amostral.
- Mínimo e máximo.
- Quantis de 5%, 25%, 50%, 75% e 95%.
- Assimetria.
- Curtose excedente.
- Coeficiente de variação, somente quando a métrica é não negativa e possui média positiva.

Resultado: 250 linhas, correspondentes a 50 métricas × cinco escalas. A execução foi concluída e os arquivos CSV e Parquet foram versionados no repositório.

### 12.3 Achados descritivos iniciais

**Estabilidade geométrica**

| Métrica | M5 | M15 | M30 | M60 | M120 |
|---|---:|---:|---:|---:|---:|
| Proporção média do corpo | 46,81% | 46,17% | 45,94% | 45,61% | 46,18% |
| Posição média do fechamento | 49,61% | 49,75% | 50,12% | 50,44% | 50,79% |

As duas métricas apresentam variação relativamente pequena entre as escalas. É uma regularidade descritiva a investigar, não uma demonstração de invariância ou fractalidade.

**Trajetória**

| Métrica | M5 | M15 | M30 | M60 | M120 |
|---|---:|---:|---:|---:|---:|
| Distância percorrida média | 4,80 | 16,82 | 34,92 | 71,48 | 144,63 |
| Eficiência direcional média | 0,513 | 0,272 | 0,190 | 0,133 | 0,096 |
| Alternâncias médias | 1,48 | 6,44 | 13,88 | 28,76 | 58,53 |

A distância percorrida cresce com o tamanho da janela. A eficiência direcional diminui, em parte pelo maior número de deslocamentos e pelo cancelamento entre movimentos positivos e negativos. As alternâncias também aumentam com o número de oportunidades de alternância disponíveis na janela.

A distância média por deslocamento M1 permanece aproximadamente entre 1,20 e 1,22 ponto nas cinco escalas. Essa regularidade deve ser investigada levando em conta a construção das janelas e a dependência entre elas.

**Distribuições e extremos**

As métricas de amplitude, pavios e trajetória apresentam assimetria positiva e curtose elevada em diferentes escalas. Como exemplo, a curtose excedente de `amplitude_negative` é aproximadamente 108,01 no M5 e 37,62 no M120. A métrica de pavio inferior apresenta curtose especialmente elevada no M5.

Esses resultados sugerem concentração de valores e presença de observações extremas. É necessário examinar a frequência de zeros, a distribuição dos valores e os extremos antes de atribuir significado ao fenômeno ou modificar as métricas.

### 12.4 Limitações de interpretação

- Médias e quantis descrevem as janelas observadas; não representam observações independentes.
- A sobreposição entre janelas produz dependência estatística e deverá ser considerada em inferência e validação.
- Métricas absolutas podem crescer mecanicamente com a quantidade de observações da janela.
- Assimetria e curtose calculadas dentro de janelas pequenas são estimadores instáveis. A distribuição dessas estimativas entre janelas também depende do tamanho amostral de cada escala.
- A estabilidade de uma média não prova invariância da distribuição completa.
- Curtose elevada não deve levar à remoção automática de extremos.
- Nenhum dos resultados desta etapa comprova fractalidade, causalidade ou capacidade preditiva.

### 12.5 Etapa seguinte

A análise descritiva foi concluída. O primeiro diagnóstico de invariância e escalonamento está documentado na Seção 13.


---

## 13. Primeiro diagnóstico de invariância e escalonamento

### 13.1 Objetivo e execução

Investigar como as 50 métricas originais se comportam nas cinco escalas e acrescentar sete métricas normalizadas para separar, parcialmente, o crescimento absoluto do crescimento por observação.

Script:
- [analyze_multiscale_scaling.py](../src/analysis/analyze_multiscale_scaling.py)

Entrada:
- `statistical_candles/data/analysis/multiscale_features.parquet`

Foram selecionados 91.313 valores de `start_index` presentes nas cinco escalas. Isso produziu 456.565 registros pareados (91.313 por escala).

Métricas adicionais:
- `positive_move_rate`
- `negative_move_rate`
- `zero_move_rate`
- `path_length_per_increment`
- `alternation_rate`
- `max_positive_run_ratio`
- `max_negative_run_ratio`

Saídas:
- [multiscale_scaling_summary.csv](https://github.com/quattrovertical-cyber/portfolio-ciencia-de-dados/blob/9c35f5e8a9efb314758776d3e1eb8ca52b22f397/projeto_statistical_candles/testes_e_validacoes/statistical_candles/data/analysis/scaling/multiscale_scaling_summary.csv)
- [multiscale_scaling_summary.parquet](https://github.com/quattrovertical-cyber/portfolio-ciencia-de-dados/blob/9c35f5e8a9efb314758776d3e1eb8ca52b22f397/projeto_statistical_candles/testes_e_validacoes/statistical_candles/data/analysis/scaling/multiscale_scaling_summary.parquet)
- [multiscale_scaling_diagnostics.csv](https://github.com/quattrovertical-cyber/portfolio-ciencia-de-dados/blob/9c35f5e8a9efb314758776d3e1eb8ca52b22f397/projeto_statistical_candles/testes_e_validacoes/statistical_candles/data/analysis/scaling/multiscale_scaling_diagnostics.csv)
- [multiscale_scaling_diagnostics.parquet](https://github.com/quattrovertical-cyber/portfolio-ciencia-de-dados/blob/9c35f5e8a9efb314758776d3e1eb8ca52b22f397/projeto_statistical_candles/testes_e_validacoes/statistical_candles/data/analysis/scaling/multiscale_scaling_diagnostics.parquet)

Execução, a partir de `statistical_candles/`:

```powershell
uv run python src/analysis/analyze_multiscale_scaling.py
```

### 13.2 Método e limites

Para cada métrica, o script calcula estatísticas descritivas por escala. O expoente beta é estimado por regressão linear de `log(mediana)` ou `log(média)` contra `log(tamanho_da_janela)`, somente quando os cinco valores são estritamente positivos.

O ajuste utiliza cinco pontos agregados. O R² descreve a aderência desses cinco pontos à reta log-log; não constitui teste estatístico nem valida uma lei de potência.

As razões M120/M5 são calculadas no diagnóstico mesmo para algumas métricas assinadas. Quando há valores negativos, zeros ou mudança de sinal, essas razões podem ser enganosas e não devem ser interpretadas como fatores de escala.

As janelas pareadas compartilham o mesmo início, mas são sobrepostas no tempo. O pareamento melhora a comparabilidade entre escalas, porém não elimina a dependência entre janelas.

### 13.3 Achados principais

**Dispersão dos níveis de preço**

`close_std` apresentou:
- beta da mediana: 0,50047;
- R² do ajuste da mediana: 0,99979;
- beta da média: 0,49557;
- R² do ajuste da média: 0,99952;
- razão entre medianas M120/M5: 4,9303.

O resultado é próximo de uma relação de raiz quadrada com o tamanho da janela. `close_std` mede a dispersão dos níveis de fechamento M1 dentro da janela; não é o desvio-padrão dos retornos. A regularidade é um achado exploratório e precisa ser comparada com referências teóricas e dados simulados antes de receber interpretação estrutural.

**Amplitude e geometria**

As métricas absolutas de amplitude apresentaram expoentes próximos de 0,5:
- `amplitude_total`: beta 0,525;
- `amplitude_positive`: beta 0,515;
- `amplitude_negative`: beta 0,536;
- `body_absolute`: beta 0,525;
- `upper_wick`: beta 0,533;
- `lower_wick`: beta 0,565.

Os ajustes log-log dessas métricas apresentaram R² elevado (aproximadamente 0,9994 ou superior). Isso descreve a regularidade nas cinco escalas testadas, sem provar uma lei de escala.

As proporções geométricas permaneceram relativamente estáveis:
- `body_range_ratio`: mediana de 0,4703 em M5 e 0,4624 em M120;
- `close_position`: mediana de 0,4948 em M5 e 0,5134 em M120.

**Trajetória**

- `path_length`: beta da mediana 1,097; R² 0,9991.
- `positive_moves` e `negative_moves`: beta 1,061 para ambas; R² 0,9993.
- `directional_efficiency`: beta -0,561; R² 0,9945.
- `alternations`: beta 1,268; R² 0,9862.

A distância percorrida cresce aproximadamente de forma linear com o tamanho da janela. A eficiência direcional diminui. Parte dessa redução pode decorrer da própria definição da eficiência: o deslocamento líquido sofre cancelamento entre movimentos, enquanto a distância percorrida acumula os módulos dos deslocamentos.

**Dinâmica**

- `mean_abs_acceleration`: beta da mediana 0,044; R² 0,950.
- `std_acceleration`: beta 0,058; R² 0,971.
- `max_acceleration`: beta 0,403; R² 0,962.
- `std_abs_delta`: beta 0,106; R² 0,966.

As medidas centrais de aceleração variam pouco em comparação com os extremos. Os máximos aumentam mais rapidamente, indicando que estatísticas de extremos e estatísticas centrais têm comportamentos de escala distintos.

**Métricas normalizadas**

- `path_length_per_increment`: mediana de 0,8875 em M5 e 0,9859 em M120.
- `alternation_rate`: mediana 0,5 nas cinco escalas.
- `positive_move_rate` e `negative_move_rate`: médias próximas de 0,493 e 0,499, respectivamente, em todas as escalas.

Esses resultados sugerem estabilidade aproximada de algumas frequências e razões, mas ainda exigem auditoria da definição e dos casos-limite de cada métrica.

### 13.4 Correções e ressalvas identificadas

A implementação atual de `alternation_rate` preenche com zero as janelas sem oportunidades de alternância (`nonzero_moves <= 1`). Esses casos não representam taxa zero observada: representam ausência de oportunidade para calcular a taxa. Na próxima revisão, devem ser registrados como `NaN` e quantificados separadamente.

O expoente log-log não é calculado para métricas que contenham valores não positivos em qualquer escala. Isso é adequado para evitar logaritmos inválidos, mas deixa métricas assinadas sem diagnóstico de magnitude. A próxima revisão deve separar sinal, magnitude absoluta e frequência de zeros, sem descartar a informação de sinal.

O ajuste atual usa somente cinco pontos agregados por métrica. Um R² elevado não prova lei de potência. Além disso, as janelas móveis se sobrepõem e não são independentes.

### 13.5 Interpretação consolidada

O primeiro diagnóstico aponta três padrões exploratórios:
1. Amplitude e dispersão dos níveis de preço crescem com expoentes próximos de 0,5.
2. Distância percorrida e contagem de movimentos crescem aproximadamente de forma linear.
3. Eficiência direcional e proporções de sequências máximas diminuem com o aumento da escala.

Esses padrões podem combinar propriedades do processo de preços com consequências matemáticas da construção das métricas e do aumento do tamanho da janela. Ainda não é possível separar essas causas.

### 13.6 Situação da validação de robustez

A definição de `alternation_rate` foi auditada: janelas com menos de duas movimentações não nulas não oferecem oportunidade de alternância e recebem `NaN`. Foram identificadas duas janelas inválidas em M5 e nenhuma nas demais escalas.

Os três modelos nulos foram executados novamente após a correção de um erro na contagem de alternâncias dos scripts de simulação. O erro ocorria quando uma janela começava com movimento(s) nulo(s), podendo contar uma alternância fictícia entre zero e o primeiro movimento não nulo. A implementação corrigida exige que os dois lados da transição tenham índices de movimentos não nulos válidos.

A execução condicional também passou por testes automáticos de invariância: o modelo A preserva `path_length_per_increment`; o modelo B preserva as taxas de movimentos positivos, negativos e nulos, `alternation_rate` e as proporções das maiores sequências positivas e negativas. Os resultados foram conferidos nos arquivos versionados.

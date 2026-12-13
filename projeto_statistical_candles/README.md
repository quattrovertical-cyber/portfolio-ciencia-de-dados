# Statistical Candles

## 1. Objetivo

Investigar estatisticamente o comportamento do mercado financeiro em diferentes escalas temporais, utilizando os dados originais M1 como referência.

A hipótese central é que estruturas e comportamentos observados em escalas menores podem apresentar características semelhantes em escalas maiores. O projeto testa essa possibilidade por meio de características estatísticas, geométricas e dinâmicas, sem assumir previamente que o mercado seja fractal.

**Princípio metodológico:** preservar as observações originais M1 e construir janelas multiescala diretamente sobre elas, evitando perda de informação causada por agregações intermediárias.

---

## 2. Dados utilizados

| Item | Informação |
|---|---|
| Ativo | US500 |
| Origem | MetaTrader 5 |
| Temporalidade original | M1 |
| Registros | 100.000 |
| Período | 02/09/2026 a 11/12/2026 |
| Volume real | Sem dados relevantes |
| Volume utilizado | Tick volume |
| Formato processado | Parquet |

Arquivo original: `statistical_candles/data/raw/US500_M1.csv`

Arquivo processado: `statistical_candles/data/processed/m1.parquet`

Os dados apresentam intervalos sem negociação. As janelas não atravessam essas descontinuidades.

---

## 3. Metodologia multiescala

São utilizadas cinco escalas:

| Escala | Observações M1 por janela |
|---|---:|
| M5 | 5 |
| M15 | 15 |
| M30 | 30 |
| M60 | 60 |
| M120 | 120 |

As janelas são móveis e avançam uma observação M1 por vez. Portanto, existe sobreposição entre janelas consecutivas.

Cada janela possui um índice que identifica sua posição exata na série M1 original. Os índices são construídos somente dentro de segmentos contínuos de dados.

Campos do índice:
- `window_id`
- `scale`
- `segment_id`
- `window_start`
- `window_end`
- `start_index`
- `end_index`
- `observations`

**Dependência estatística:** janelas sobrepostas não são observações independentes. Essa dependência deverá ser considerada em análises inferenciais, testes e validações futuras.

---

## 4. Estrutura do projeto

```text
projeto_statistical_candles/
├── README.md
└── statistical_candles/
    ├── data/
    │   ├── raw/
    │   │   └── US500_M1.csv
    │   ├── processed/
    │   │   ├── m1.parquet
    │   │   ├── windows/
    │   │   │   ├── m5.parquet
    │   │   │   ├── m15.parquet
    │   │   │   ├── m30.parquet
    │   │   │   ├── m60.parquet
    │   │   │   └── m120.parquet
    │   │   └── window_index/
    │   │       ├── m5.parquet
    │   │       ├── m15.parquet
    │   │       ├── m30.parquet
    │   │       ├── m60.parquet
    │   │       └── m120.parquet
    │   ├── features/
    │   │   ├── distribution/
    │   │   ├── amplitude/
    │   │   ├── trajectory/
    │   │   └── dynamics/
    │   └── analysis/
    │       ├── multiscale_features.parquet
    │       └── descriptive/
    │           ├── multiscale_descriptive.parquet
    │           └── multiscale_descriptive.csv
    ├── src/
    │   ├── ingestion/
    │   │   └── load_data.py
    │   ├── features/
    │   │   ├── multiscale_windows.py
    │   │   ├── build_window_index.py
    │   │   ├── compute_distribution.py
    │   │   ├── compute_amplitude.py
    │   │   ├── compute_trajectory.py
    │   │   └── compute_dynamics.py
    │   ├── dataset/
    │   │   ├── validate_windows.py
    │   │   ├── validate_window_index.py
    │   │   ├── validate_distribution.py
    │   │   ├── validate_amplitude.py
    │   │   ├── validate_trajectory.py
    │   │   └── validate_dynamics.py
    │   └── analysis/
    │       ├── build_multiscale_dataset.py
    │       ├── validate_multiscale_dataset.py
    │       └── compute_multiscale_descriptive.py
    ├── experiments/
    ├── notebooks/
    └── pyproject.toml
```

Os arquivos Parquet de cada classe de características são organizados por escala (`m5`, `m15`, `m30`, `m60`, `m120`).

---

## 5. Scripts e características

Todos os links apontam para os arquivos do repositório.

### 5.1 Ingestão

- [load_data.py](statistical_candles/src/ingestion/load_data.py)

Importa os dados M1, normaliza os campos, valida os registros e gera o arquivo Parquet processado.

### 5.2 Construção das janelas e índices

- [multiscale_windows.py](statistical_candles/src/features/multiscale_windows.py)
- [build_window_index.py](statistical_candles/src/features/build_window_index.py)
- [validate_windows.py](statistical_candles/src/dataset/validate_windows.py)
- [validate_window_index.py](statistical_candles/src/dataset/validate_window_index.py)

Gera as janelas multiescala e seus índices sobre a série M1 original. As validações verificam quantidades, continuidade temporal, dimensões e integridade dos índices.

### 5.3 Distribuição

- [compute_distribution.py](statistical_candles/src/features/compute_distribution.py)
- [validate_distribution.py](statistical_candles/src/dataset/validate_distribution.py)

Calcula estatísticas dos preços de fechamento e das variações sucessivas:
- Média e mediana.
- Desvio-padrão.
- Mínimo e máximo.
- Quantis.
- Assimetria.
- Excesso de curtose.

Saída: `statistical_candles/data/features/distribution/`

Cada arquivo possui 30 colunas. As estimativas de assimetria e curtose do M5 são instáveis devido ao pequeno número de observações por janela.

### 5.4 Amplitude

- [compute_amplitude.py](statistical_candles/src/features/compute_amplitude.py)
- [validate_amplitude.py](statistical_candles/src/dataset/validate_amplitude.py)

Calcula características geométricas das janelas a partir de OHLC M1:
- Amplitude total.
- Amplitude positiva e negativa em relação à abertura.
- Corpo assinado e absoluto.
- Posição do fechamento na amplitude.
- Proporção do corpo.
- Sombras superior e inferior.

Saída: `statistical_candles/data/features/amplitude/`

Cada arquivo possui 14 colunas.

### 5.5 Trajetória

- [compute_trajectory.py](statistical_candles/src/features/compute_trajectory.py)
- [validate_trajectory.py](statistical_candles/src/dataset/validate_trajectory.py)

Reconstrói o caminho do preço a partir dos fechamentos M1:
- Deslocamento líquido.
- Distância percorrida.
- Eficiência direcional.
- Quantidade de movimentos positivos, negativos e nulos.
- Alternâncias.
- Maior movimento positivo e negativo.
- Maior sequência positiva e negativa.

Saída: `statistical_candles/data/features/trajectory/`

Cada arquivo possui 16 colunas.

### 5.6 Dinâmica

- [compute_dynamics.py](statistical_candles/src/features/compute_dynamics.py)
- [validate_dynamics.py](statistical_candles/src/dataset/validate_dynamics.py)

Investiga mudanças nos deslocamentos e na intensidade dos movimentos, utilizando exclusivamente os fechamentos M1.

Para os fechamentos (P_i), define-se o deslocamento:

\[
\Delta P_i = P_{i+1} - P_i
\]

E a segunda diferença:

\[
a_i = \Delta P_{i+1} - \Delta P_i
\]

A segunda diferença representa a mudança entre deslocamentos consecutivos. É denominada aceleração discreta, mas não deve ser interpretada automaticamente como aceleração física.

**Seis métricas calculadas:**

| Métrica | Definição |
|---|---|
| `mean_abs_acceleration` | Média dos módulos das segundas diferenças |
| `std_acceleration` | Desvio-padrão amostral das segundas diferenças |
| `max_acceleration` | Maior segunda diferença, preservando o sinal |
| `min_acceleration` | Menor segunda diferença, preservando o sinal |
| `intensity_change` | Intensidade média da segunda metade menos a da primeira |
| `std_abs_delta` | Desvio-padrão amostral dos módulos dos deslocamentos |

A intensidade é definida como (I_i = |\Delta P_i|). A divisão entre as metades utiliza o índice inteiro `mid = len(deltas) // 2`; quando o número de deslocamentos é ímpar, a segunda metade contém uma observação a mais.

O desvio-padrão utiliza `ddof=1`. A mudança de intensidade é uma diferença absoluta entre metades, não uma razão, evitando divisão por zero.

Saída: `statistical_candles/data/features/dynamics/`

Cada arquivo possui 11 colunas: cinco metadados e seis métricas.

**Limitação amostral:** M5 possui apenas quatro deslocamentos e três segundas diferenças por janela. Suas métricas de dispersão e extremos são calculáveis, mas têm baixa estabilidade amostral.

---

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

## 7. Premissas metodológicas

1. Os dados M1 originais são a referência de todas as escalas.
2. Não são utilizadas agregações intermediárias para calcular as características.
3. As amplitudes e deslocamentos são expressos em pontos absolutos do ativo.
4. Retornos percentuais não são utilizados como medida central.
5. Trajetória e Dinâmica são reconstruídas a partir dos fechamentos M1.
6. Amplitude utiliza OHLC M1.
7. Janelas não atravessam lacunas de dados.
8. Janelas sobrepostas geram dependência entre observações.
9. Resultados descritivos não constituem prova de fractalidade.
10. Até este estágio, não existe modelo preditivo ou classificação de direção.

---

## 8. Ambiente de execução

O projeto utiliza Python e `uv` para gerenciamento do ambiente.

Dependências declaradas em `statistical_candles/pyproject.toml`:
- NumPy
- Pandas
- PyArrow
- SciPy
- Scikit-learn
- Matplotlib

Executar os comandos a partir da pasta `statistical_candles/`.

Exemplo de execução:

```powershell
uv run python src/ingestion/load_data.py
uv run python src/features/multiscale_windows.py
uv run python src/features/build_window_index.py

uv run python src/features/compute_distribution.py
uv run python src/dataset/validate_distribution.py

uv run python src/features/compute_amplitude.py
uv run python src/dataset/validate_amplitude.py

uv run python src/features/compute_trajectory.py
uv run python src/dataset/validate_trajectory.py

uv run python src/features/compute_dynamics.py
uv run python src/dataset/validate_dynamics.py

uv run python src/analysis/build_multiscale_dataset.py
uv run python src/analysis/validate_multiscale_dataset.py

uv run python src/analysis/compute_multiscale_descriptive.py
```

As etapas já concluídas não precisam ser executadas novamente, salvo alteração nos dados ou na metodologia. A integração e sua auditoria podem ser repetidas sem recalcular as quatro classes de características.

---

## 9. Estado atual e marcador de continuidade

**STATUS: INTEGRAÇÃO MULTIESCALA E ANÁLISE DESCRITIVA CONCLUÍDAS.**

Última etapa executada: **análise descritiva multiescala das 50 métricas**.

Resultado da base integrada: 483.575 registros, 58 colunas, 50 métricas e cinco escalas.

Resultado da análise descritiva: 250 combinações métrica × escala, sem falhas de execução. CSV e Parquet gerados e versionados no repositório.

Classes e etapas concluídas:
- [x] Ingestão dos dados M1.
- [x] Construção das janelas multiescala.
- [x] Construção dos índices.
- [x] Auditoria das janelas e índices.
- [x] Distribuição.
- [x] Amplitude.
- [x] Trajetória.
- [x] Dinâmica.
- [x] Integração das quatro classes em dataset multiescala.
- [x] Auditoria do dataset integrado.
- [x] Estatística descritiva das 50 métricas nas cinco escalas.

### PONTO EXATO DE RETOMADA

**Último marco concluído: análise descritiva multiescala.**

Base de entrada: `statistical_candles/data/analysis/multiscale_features.parquet`.

Script: `src/analysis/compute_multiscale_descriptive.py`.

Resultados:
- `statistical_candles/data/analysis/descriptive/multiscale_descriptive.parquet`
- `statistical_candles/data/analysis/descriptive/multiscale_descriptive.csv`

A análise resume média, mediana, desvio-padrão, mínimo, máximo, quantis, assimetria, curtose e coeficiente de variação quando aplicável. O coeficiente de variação é calculado somente para métricas não negativas com média positiva.

**Próxima etapa: análise de invariância e escalonamento.**

Investigar:
1. Métricas estáveis entre escalas.
2. Métricas que crescem proporcionalmente ao tamanho da janela.
3. Métricas com crescimento não linear.
4. Métricas que diminuem com a escala.
5. Mudanças que podem ser explicadas pelo aumento do tamanho amostral.

Antes de inferência, correlação ou modelos, investigar a distribuição dos extremos e distinguir efeitos de escala de efeitos amostrais.

**Restrições metodológicas:** as janelas são sobrepostas e dependentes. Os resultados atuais são descritivos; não demonstram significância estatística, causalidade, fractalidade ou capacidade preditiva. Não tratar as 483.575 janelas como observações independentes.

---

## 10. Direção geral do projeto

O objetivo é construir uma base multiescala de características que permita investigar:
- Semelhanças e diferenças estatísticas entre escalas.
- Estruturas recorrentes de movimento.
- Relações entre amplitude, trajetória e dinâmica.
- Mudanças de regime.
- Comportamentos direcionais e não direcionais.
- Possíveis propriedades de escala e estruturas fractais.

A investigação deverá avançar de forma incremental, com scripts independentes, validação dos resultados e documentação de cada etapa.

**Nenhuma hipótese deverá ser considerada comprovada apenas por semelhança visual ou proximidade entre médias.**


---

## 11. Integração das características multiescala

### 11.1 Objetivo

Consolidar Distribution, Amplitude, Trajectory e Dynamics em uma única base, mantendo os metadados que permitem identificar cada janela e relacioná-la entre escalas.

### 11.2 Construção

Scripts:
- [build_multiscale_dataset.py](statistical_candles/src/analysis/build_multiscale_dataset.py)
- [validate_multiscale_dataset.py](statistical_candles/src/analysis/validate_multiscale_dataset.py)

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
- [compute_multiscale_descriptive.py](statistical_candles/src/analysis/compute_multiscale_descriptive.py)

Entrada: `statistical_candles/data/analysis/multiscale_features.parquet`.

Saídas:
- [multiscale_descriptive.csv](statistical_candles/data/analysis/descriptive/multiscale_descriptive.csv)
- [multiscale_descriptive.parquet](statistical_candles/data/analysis/descriptive/multiscale_descriptive.parquet)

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

### 12.5 Próxima investigação: invariância e escalonamento

A próxima análise deverá classificar as métricas conforme seu comportamento entre escalas:

1. Estáveis entre escalas.
2. Com crescimento aproximadamente proporcional ao tamanho da janela.
3. Com crescimento não linear.
4. Com redução conforme aumenta a escala.
5. Com mudanças possivelmente explicadas pelo tamanho amostral.

Também deverá investigar a distribuição dos extremos e separar efeitos mecânicos do tamanho da janela de possíveis propriedades estatísticas do processo de preços.

Não iniciar correlações, testes inferenciais ou modelos preditivos antes dessa caracterização e de uma estratégia que respeite a dependência das janelas.

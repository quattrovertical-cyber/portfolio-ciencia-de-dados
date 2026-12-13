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
    │       ├── descriptive/
    │       │   ├── multiscale_descriptive.parquet
    │       │   └── multiscale_descriptive.csv
    │       ├── scaling/
    │       │   ├── multiscale_scaling_summary.parquet/.csv
    │       │   └── multiscale_scaling_diagnostics.parquet/.csv
    │       └── null_models/
    │           ├── trajectory_shuffle_replicates.csv
    │           ├── trajectory_shuffle_comparison.csv
    │           ├── conditional_shuffle_replicates.csv
    │           ├── conditional_shuffle_comparison.csv
    │           ├── block_shuffle_replicates.csv
    │           ├── block_shuffle_comparison.csv
    │           ├── block_boundary_contamination_coverage.csv
    │           └── block_boundary_contamination_metrics.csv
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
    │       ├── compute_multiscale_descriptive.py
    │       ├── analyze_multiscale_scaling.py
    │       ├── test_shuffle_null_model.py
    │       ├── test_conditional_shuffle_null_models.py
    │       ├── test_block_shuffle_null_model.py
    │       └── audit_block_boundary_contamination.py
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
uv run python src/analysis/analyze_multiscale_scaling.py
uv run python src/analysis/test_shuffle_null_model.py
uv run python src/analysis/test_conditional_shuffle_null_models.py
uv run python src/analysis/test_block_shuffle_null_model.py
uv run python src/analysis/audit_block_boundary_contamination.py
```

As etapas já concluídas não precisam ser executadas novamente, salvo alteração nos dados ou na metodologia. A integração e sua auditoria podem ser repetidas sem recalcular as quatro classes de características.

---

## 9. Estado atual e marcador de continuidade

**STATUS: INTEGRAÇÃO, ANÁLISE DESCRITIVA, DIAGNÓSTICO DE ESCALONAMENTO E TRÊS FAMÍLIAS DE MODELOS NULOS CONCLUÍDOS.**

Base integrada: 483.575 registros, 58 colunas, 50 métricas e cinco escalas.

Análise descritiva: 250 combinações métrica × escala.

Análise de escalonamento: 91.313 inícios comuns às cinco escalas, totalizando 456.565 registros pareados. Foram avaliadas 50 métricas originais e sete métricas normalizadas, totalizando 57 métricas e 285 combinações métrica × escala.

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
- [x] Primeiro diagnóstico de invariância e escalonamento.

### PONTO EXATO DE RETOMADA

**Último marco concluído:** execução e inspeção dos modelos nulos global, condicionais A/B e modelo C por permutação de blocos. Os resultados do modelo C foram conferidos no GitHub: 40.000 linhas de réplicas e 400 linhas de comparação, com 200 réplicas para cada um dos cinco tamanhos de bloco.

Bases de entrada:
- `data/processed/m1.parquet`
- `data/processed/window_index/`
- `data/analysis/multiscale_features.parquet`

Scripts:
- `src/analysis/analyze_multiscale_scaling.py`
- `src/analysis/test_shuffle_null_model.py`
- `src/analysis/test_conditional_shuffle_null_models.py`
- `src/analysis/test_block_shuffle_null_model.py`

Resultados versionados em `data/analysis/null_models/`:
- `trajectory_shuffle_replicates.csv`
- `trajectory_shuffle_comparison.csv`
- `conditional_shuffle_replicates.csv`
- `conditional_shuffle_comparison.csv`
- `block_shuffle_replicates.csv`
- `block_shuffle_comparison.csv`

**Próxima ação:** avaliar a sensibilidade dos achados às fronteiras artificiais e decidir se é necessário um modelo alternativo de blocos. Não iniciar modelagem preditiva antes de consolidar essa interpretação.

**Restrições metodológicas:** as janelas são sobrepostas e dependentes. Os percentis empíricos são diagnósticos exploratórios, não p-valores. Não tratar os 91.313 inícios pareados como observações independentes. Os resultados não demonstram significância estatística, causalidade, fractalidade ou capacidade preditiva.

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

### 12.5 Etapa seguinte

A análise descritiva foi concluída. O primeiro diagnóstico de invariância e escalonamento está documentado na Seção 13.


---

## 13. Primeiro diagnóstico de invariância e escalonamento

### 13.1 Objetivo e execução

Investigar como as 50 métricas originais se comportam nas cinco escalas e acrescentar sete métricas normalizadas para separar, parcialmente, o crescimento absoluto do crescimento por observação.

Script:
- [analyze_multiscale_scaling.py](statistical_candles/src/analysis/analyze_multiscale_scaling.py)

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
- [multiscale_scaling_summary.csv](statistical_candles/data/analysis/scaling/multiscale_scaling_summary.csv)
- [multiscale_scaling_summary.parquet](statistical_candles/data/analysis/scaling/multiscale_scaling_summary.parquet)
- [multiscale_scaling_diagnostics.csv](statistical_candles/data/analysis/scaling/multiscale_scaling_diagnostics.csv)
- [multiscale_scaling_diagnostics.parquet](statistical_candles/data/analysis/scaling/multiscale_scaling_diagnostics.parquet)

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
- [test_shuffle_null_model.py](statistical_candles/src/analysis/test_shuffle_null_model.py)

Entradas:
- `data/processed/m1.parquet`
- `data/processed/window_index/`
- `data/analysis/multiscale_features.parquet`

Saídas:
- [trajectory_shuffle_replicates.csv](statistical_candles/data/analysis/null_models/trajectory_shuffle_replicates.csv)
- [trajectory_shuffle_comparison.csv](statistical_candles/data/analysis/null_models/trajectory_shuffle_comparison.csv)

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
- [test_conditional_shuffle_null_models.py](statistical_candles/src/analysis/test_conditional_shuffle_null_models.py)

Saídas:
- [conditional_shuffle_replicates.csv](statistical_candles/data/analysis/null_models/conditional_shuffle_replicates.csv)
- [conditional_shuffle_comparison.csv](statistical_candles/data/analysis/null_models/conditional_shuffle_comparison.csv)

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
- [test_block_shuffle_null_model.py](statistical_candles/src/analysis/test_block_shuffle_null_model.py)

Entradas: `data/processed/m1.parquet`, `data/processed/window_index/` e `data/analysis/multiscale_features.parquet`.

Saídas:
- [block_shuffle_replicates.csv](statistical_candles/data/analysis/null_models/block_shuffle_replicates.csv)
- [block_shuffle_comparison.csv](statistical_candles/data/analysis/null_models/block_shuffle_comparison.csv)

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

### 14.12 Auditoria de contaminação por fronteiras artificiais

Script:
- [audit_block_boundary_contamination.py](statistical_candles/src/analysis/audit_block_boundary_contamination.py)

A auditoria reconstrói as permutações do modelo C com a mesma seed (`20261215`) e a mesma ordem de execução, recuperando as posições exatas das junções artificiais. A reconstrução é validada contra os metadados de cada réplica em `block_shuffle_replicates.csv`; divergências interrompem a execução.

Cada janela é classificada como limpa (zero fronteiras artificiais) ou contaminada (uma ou mais fronteiras). Para cada réplica, escala e grupo, o script calcula as oito métricas na série original e na sintética usando exatamente os mesmos `start_index`, além da diferença pareada sintético menos original. Também calcula cobertura, número de fronteiras por janela e a quantidade de inícios comuns limpos simultaneamente nas cinco escalas.

Saídas versionadas:
- `data/analysis/null_models/block_boundary_contamination_coverage.csv`
- `data/analysis/null_models/block_boundary_contamination_metrics.csv`

**Status:** execução registrada e ambos os CSVs versionados; cobertura verificada em SC-011.3. Análise agregada das oito métricas documentada nas §§14.12.2–10; reprodução independente pendente. A classificação limpa/contaminada é diagnóstica e não constitui, por si só, uma correção inferencial. Janelas que atravessam gaps continuam excluídas pela regra original.

### 14.12.1 Cobertura limpa — verificação dos resultados versionados

Fonte: [CSV de cobertura](statistical_candles/data/analysis/null_models/block_boundary_contamination_coverage.csv), blob `8170d976e9e444325d9bb9729e7e31ff1c7508f0`. Agregação direta das 6.000 linhas, sem reexecutar o modelo: média aritmética de clean_fraction × 100 nas 200 réplicas de cada combinação. Todos os denominadores são 91.313; nenhuma inconsistência em clean_windows + contaminated_windows = window_count ou clean_fraction = clean_windows/window_count (tolerância de conferência 1e-9).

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

Fonte: [CSV de métricas](statistical_candles/data/analysis/null_models/block_boundary_contamination_metrics.csv), blob `79cc9787f207d5ae1d56a34a5ac393289b58b8d5`. Agregação direta de mean_difference (sintético menos original) por bloco, escala e grupo, com peso igual por réplica não vazia. Conferência contra CSV de cobertura blob `8170d976e9e444325d9bb9729e7e31ff1c7508f0`: 10.000 registros, 1.345 vazios excluídos, nenhuma chave duplicada, nenhuma divergência de contagem ou diferença de médias (tolerância 1e-9). Contagens válidas iguais ao tamanho do grupo não vazio.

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

Inspeção de `summarize_group` no [script de auditoria](statistical_candles/src/analysis/audit_block_boundary_contamination.py), blob `1141a7483a44f87b0f66392ee0dbef08994542b1`: para cada bloco, réplica, escala, grupo e métrica, acumula `simulated - observed` nas mesmas janelas e calcula `median_difference` com `safe_median(values["difference"])`. Portanto, a coluna representa a mediana das diferenças sintético menos original, não a diferença das medianas marginais. `safe_median` usa `np.nanmedian` quando existe valor finito e retorna NaN caso contrário. A discrepância de 8.561/8.655 registros em §14.12.2 não demonstra erro. Esta confirmação é semântica, não reprodução numérica independente.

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


### 14.12.12 — Especificação da reprodução independente: ambiente e algoritmo (SC-012.2)

Ambiente alvo proposto, não identificação do ambiente histórico: CPython 3.13.0, NumPy 2.5.5, pandas 3.1.2 e PyArrow 26.0.1, em ambiente isolado Linux x86_64, com dependências transitivas congeladas antes da execução. As versões de bibliotecas correspondem aos limites inferiores declarados no pyproject.toml (blob 5374f7fa3cf89d95708f79a03a9dc087cc279504); .python-version indica 3.13 (blob 24ee5b1be9961e38a503c8e764b7385dbb6ba124). Disponibilidade, compatibilidade e instalação ainda não verificadas; se falharem, bloquear execução e registrar revisão explícita da especificação, sem substituição silenciosa. Registrar versão efetiva, plataforma, lock e hashes dos insumos CP-030. Não alegar equivalência ao ambiente histórico.

Preservar a realização aleatória: um único numpy.random.default_rng(20261215), confirmar PCG64 no ambiente, blocos 5,15,30,60,120 nessa ordem, réplicas 1–200 por bloco e segmentos na ordem crescente de posição. Somente chamar permutation(n) quando n>1; não reinicializar por bloco/réplica nem consumir RNG em outras tarefas. Persistir estado completo do gerador nos limites de lote e manifesto das ordens (ou hashes verificáveis), sem usar metadados históricos para ajustar permutações. Igualdade dos quatro metadados por réplica é necessária, mas insuficiente para provar identidade das posições.

Implementação separada, sem importar funções do script original: calcular diferenças consecutivas float64 em ordem de linhas; aceitar apenas pares com intervalo temporal de um minuto; identificar corridas de posições válidas por varredura. Selecionar inícios comuns conforme agrupamento original (cinco escalas distintas), validar conjunto exato das cinco escalas e alinhamento dos índices. Em cada segmento construir intervalos de blocos, incluindo último curto, e copiar valores pela ordem sorteada; marcar primeiro incremento de cada bloco de destino quando seu ID não sucede o anterior por +1. Contar fronteiras por prefixo cumulativo de indicadores, excluindo o primeiro incremento da janela e incluindo o último; interseção das máscaras limpas nas cinco escalas para ALL_SCALES.

Calcular métricas independentemente por varredura ou operações de prefixo: para w velas, k=w−1 incrementos; taxas de sinais +/−/0 divididas por k; distância por incremento = soma absoluta/k; eficiência = módulo da soma/soma absoluta, zero se caminho nulo; alternância = mudanças de sinal após excluir zeros divididas pelo número de sinais não nulos menos um, indefinida se inferior a dois sinais; maior corrida contígua positiva/negativa dividida por k, zeros interrompem corridas. Para cada grupo usar mesmos inícios original/sintético; calcular diferença por janela antes de média e mediana. Registrar contagens válidas marginais e pareadas separadamente; comparar somente colunas existentes na referência, preservando lacuna histórica da contagem pareada. Usar saída separada, nunca sobrescrever CSVs históricos. Testes de invariantes, tolerâncias e lotes serão fixados em SC-012.3/4. Nenhum cálculo de reprodução realizado nesta etapa.


### 14.12.13 — Critérios pré-especificados de reprodução (SC-012.3)

Referências CP-030: cobertura e métricas com blobs conferidos; cabeçalhos inspecionados, exportação original %.12f confirmada no script. Comparar por chaves, nunca por ordem de linhas: cobertura (block_size, replicate, scale), métricas (block_size, replicate, scale, group, metric). Universo esperado: 5 blocos × 200 réplicas × 6 escalas (incluindo ALL_SCALES) = 6.000 linhas; métricas 5 × 200 × 5 × 2 × 8 = 80.000. Cada escala usa 91.313 inícios comuns. Exigir conjuntos exatos, ausência de duplicatas, colunas de referência presentes e ausência de infinitos; não converter ausências em zero. Comparação integral de todas as colunas existentes; contagem pareada adicional registrada separadamente.

Invariantes exatos: verificar blobs de entrada, ordenação temporal estritamente crescente, finitude dos closes e incrementos, ausência de gaps nas janelas, alinhamento dos inícios e permutação bijetiva dos blocos dentro de cada segmento. Preservar multiconjunto bit a bit dos incrementos válidos por segmento, comprimento, máscara de validade e quatro metadados do modelo C. Fronteiras únicas, dentro do segmento, exatamente quando o bloco seguinte não sucede o anterior por +1. Para janela de k=w−1 incrementos, contar fronteiras em (start,start+k−1]; máximo k−1. Limpa se contagem zero. Contagens inteiras, inclusive as serializadas como floats, devem coincidir exatamente; limpas+contaminadas=N, zero=limpas, um+dois ou mais=contaminadas; máximo e média coerentes com contagens. ALL_SCALES é interseção das máscaras e coincide com M120 dado alinhamento e inclusão das janelas; campos de um/dois ou mais, média e máximo de fronteiras ausentes por definição. Contagem de fronteiras por réplica igual entre escalas. Validar também com casos sintéticos manuais: segmento de um bloco, bloco final curto, ordem consecutiva e não consecutiva, fronteira no primeiro/último incremento, zeros entre sinais, janela toda zero e grupo vazio.

Métricas por janela: taxas de sinais somam 1; taxas, eficiência, alternância definida e razões de corridas em [0,1]; distância não negativa; eficiência zero para caminho nulo; alternância indefinida com menos de dois sinais não nulos; zeros interrompem corridas mas são removidos na alternância. Diferenças sintético−original; médias e medianas das diferenças calculadas sobre interseção válida, não sobre diferença de medianas. Contagens marginais e pareadas inteiras em [0,N], com interseção entre max(0,n_original+n_sintético−N) e min(n_original,n_sintético); sete métricas não alternância válidas em todas as janelas finitas. Máscaras de ausência das colunas históricas devem coincidir exatamente; estatísticas indefinidas somente sem observações válidas no respectivo conjunto. Contagens de grupo iguais à cobertura. Não exigir diferença de médias marginais igual à média pareada se populações diferem.

Tolerâncias fixadas a priori: igualdade exata para chaves, inteiros, máscaras, hashes e metadados; para todos os campos reais de cobertura e métricas, |novo−referência| <= 1e-9 + 1e-12*|referência|, usando valor novo antes de arredondar. A parcela absoluta é coerente com verificações anteriores a 1e-9 e excede erro de quantização de 0,5e-12 da exportação; a parcela relativa acomoda escala das grandezas não limitadas. Trata-se de limiar operacional conservador, não garantia matemática universal de erro. Para invariantes internos de taxas e fechamento, usar 1e-12 absoluto em valores por janela; para identidade de médias sobre mesma população usar a mesma regra de comparação externa, tomando a diferença de médias como referência. Usar soma local por janela ou soma compensada; não aceitar cancelamento de prefixos que viole tolerâncias. Registrar máximo erro absoluto e normalizado por tolerância, por campo/métrica, e contagens fora do limite. Não usar arredondamento para esconder divergências, nem alterar limiar após ver resultados sem revisão explícita e nova versão de protocolo.

Aceite SC-013: todos os lotes previstos confirmados, cobertura e métricas comparadas integralmente, zero chaves ou ausências divergentes, zero falhas de invariantes e zero discrepâncias numéricas fora da tolerância não resolvidas. Registrar toda discrepância com chave/campo, esperado, obtido, resíduo, versão, lote e diagnóstico; suspender confirmação do lote, preservar evidência, corrigir causa demonstrada e repetir somente lote afetado com mesmo estado RNG. Divergência não explicada impede declarar reprodução bem-sucedida. Não ajustar permutações pelos resultados. Igualdade de resumos não prova identidade de todas as fronteiras históricas, nem resolve retrospectivamente a contagem pareada ausente. Nenhuma inferência estatística ou reprodução executada nesta etapa.


### 14.12.14 — Manifesto de lotes e retomada (SC-012.4)

Reconciliação documental CP-030/032/034 e README §§14.12.12–13; inspeção estática confirma blocos 5,15,30,60,120, réplicas 1–200 e seed 20261215. Manifesto operacional pré-fixado: 50 lotes L01–L50, dez réplicas consecutivas por lote. Para b=0..4 na ordem dos cinco blocos e j=0..9, ID L(10b+j+1) com dois dígitos, intervalo inclusivo [10j+1,10j+10]. Cada lote espera 60 linhas de cobertura e 800 de métricas; totais 6.000 e 80.000. Granularidade operacional escolhida, não alteração científica; custo não medido.

Gate G0 antes de qualquer réplica: conferir oito entradas, dois CSVs de referência e script pelos blobs CP-030; validar bytes/esquemas, ambiente alvo CP-032, disponibilidade e lock transitivo, plataforma, PCG64, código independente versionado, casos sintéticos CP-034 e diretório de saída separado. Registrar comandos, versões e hashes; falha bloqueia, sem substituição silenciosa. G0 não executado.

Cada lote conserva estado completo PCG64 pré/pós, serializado sem perda de inteiros, hash do estado, hash das ordens por réplica/segmento (codificação canônica documentada antes de executar), hashes dos insumos/código/ambiente e saídas, intervalo, contagens, discrepâncias e máximos de erro conforme CP-034. Sem reseed entre blocos; L01 começa no estado inicial da seed; demais usam exclusivamente estado pós do antecessor confirmado. Nenhum consumo aleatório externo. Registrar saídas e manifesto duráveis antes de confirmar lote; verificar leitura e hashes. Se interrompido ou falho, preservar tentativa, reiniciar lote inteiro desde estado pré confirmado, não avançar RNG nem concatenar duplicatas. Comparação por chaves e critérios congelados CP-034; só confirmar lote sem falhas ou discrepâncias inexplicadas. Consolidar união disjunta dos 50 lotes e conferir totais e chaves globais; nenhum lote executado.

Especificação apenas; critérios CP-034 e entradas CP-030 permanecem congelados. O gate G0 é pré-condição de SC-013, não evidência de ambiente validado. A reprodução não foi iniciada.


### 14.12.15 — Eficiência computacional e equivalência serial/paralela

Diretriz permanente autorizada antes de SC-013 (CP-037), complementar ao AGENTS.md. Otimização é operacional, não autorização para mudar o experimento. Preservar entradas CP-030, ambiente CP-032, critérios CP-034 e manifesto CP-035a. Nenhuma aceleração demonstrada nesta especificação.

Arquitetura candidata: coordenador único gera permutações na ordem bloco/réplica/segmento fixada em CP-032, registra hashes de ordens e estado PCG64 e entrega tarefas determinísticas identificadas por chave. Workers não consomem RNG experimental; resultados são reunidos por chave independentemente da ordem de conclusão. Pré-computar apenas estruturas comprovadamente invariantes; considerar vetorização, batches e memória compartilhada somente leitura ou memmap, sem alterar máscaras, tipos ou definições. Limitar filas em voo e threads internas de BLAS/OpenMP quando aplicável; um único coordenador persiste saídas e confirma lotes. Não confirmar lote parcialmente, não avançar para próximo lote sem estado pós verificado. Benchmark usa instância isolada do RNG com mesmo estado pré fixado, sem consumir o estado de produção.

Gate G0 adicional: depois de validar ambiente, entradas e implementação independente, executar casos sintéticos CP-034 e benchmark de amostra representativa pré-fixada antes de produção. Fixar casos, IDs, sementes/estados, dados, versão do código, critérios e configuração antes de medir. Usar baseline de um worker (serial), comparar configurações candidatas de workers e batches sobre trabalho idêntico, incluindo inicialização, comunicação e consolidação; dimensionar pela CPU efetivamente acessível (incluindo afinidade/cotas), RAM disponível/limites e pico agregado de memória. Registrar plataforma, número de CPUs, limites, workers, threads, tamanho de batch, método de execução e medições. Fazer aquecimento separado e pelo menos três medições comparáveis quando viável; registrar dispersão e exceções. Medir tempo de parede, pico agregado de memória, throughput de réplicas ou janelas por segundo, speedup T_serial/T_paralelo e eficiência speedup/workers; distinguir tempo de preparação e cálculo, e medir total fim a fim. Escolher configuração com ganho consistente sem extrapolar recursos; se não demonstrado ou se paralelização inviável, documentar e usar serial validado. Não impor número fixo de workers nem declarar ganho sem medição.

Aceite de equivalência: mesmas chaves, contagens, máscaras, metadados, hashes de permutações, estados RNG pré/pós e invariantes exatos; campos reais comparados com critérios CP-034 tanto entre serial/paralelo quanto contra referência quando aplicável. Verificar ausência de duplicação, ordem de consolidação e retomada simulada de lote interrompido. Registrar divergências, investigar e bloquear configuração divergente; não alterar tolerâncias. Se a implementação serial não satisfizer os gates científicos, não iniciar produção em nenhuma configuração. Fixar configuração aprovada e evidência antes de L01; mudança relevante exige revalidação registrada. Benchmarks não equivalem à confirmação de lotes de produção. Nenhum benchmark, execução científica ou teste de equivalência foi realizado na presente intervenção.

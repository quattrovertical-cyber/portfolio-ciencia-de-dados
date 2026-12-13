
# Statistical Candles

## 1. Objetivo

Investigar estatisticamente o comportamento do mercado financeiro em diferentes escalas temporais, utilizando os dados originais M1 como base.

A hipótese central é que estruturas e comportamentos observados em escalas menores podem apresentar características semelhantes em escalas maiores.

O projeto busca investigar essa possibilidade por meio de características estatísticas, geométricas e dinâmicas, sem assumir previamente que o mercado seja fractal.

**Princípio metodológico:** preservar as observações originais M1 e construir janelas multiescala sobre elas, evitando perda de informação causada por agregações intermediárias.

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

Arquivo original:

`statistical_candles/data/raw/US500_M1.csv`

Arquivo processado:

`statistical_candles/data/processed/m1.parquet`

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

As janelas são móveis e avançam uma observação M1 por vez.

Portanto, existe sobreposição entre janelas consecutivas.

Cada janela possui um índice que identifica sua posição exata na série M1 original.

O índice contém:

- `window_id`
- `scale`
- `segment_id`
- `window_start`
- `window_end`
- `start_index`
- `end_index`
- `observations`

Os índices são construídos somente dentro de segmentos contínuos de dados.

**Importante:** as janelas sobrepostas não são observações estatisticamente independentes. Essa dependência deverá ser considerada em análises inferenciais e validações futuras.

---

## 4. Estrutura do projeto

```text
projeto_statistical_candles/
├── README.md
└── statistical_candles/
    statistical_candles/
    │
    ├── data/
    │   ├── raw/
    │   │   └── US500_M1.csv
    │   │
    │   ├── processed/
    │   │   ├── m1.parquet
    │   │   ├── windows.parquet
    │   │   │
    │   │   ├── windows/
    │   │   │   ├── m5.parquet
    │   │   │   ├── m15.parquet
    │   │   │   ├── m30.parquet
    │   │   │   ├── m60.parquet
    │   │   │   └── m120.parquet
    │   │   │
    │   │   └── window_index/
    │   │       ├── m5.parquet
    │   │       ├── m15.parquet
    │   │       ├── m30.parquet
    │   │       ├── m60.parquet
    │   │       └── m120.parquet
    │   │
    │   └── features/
    │       ├── distribution/
    │       │   ├── m5.parquet
    │       │   ├── m15.parquet
    │       │   ├── m30.parquet
    │       │   ├── m60.parquet
    │       │   └── m120.parquet
    │       │
    │       ├── amplitude/
    │       │   ├── m5.parquet
    │       │   ├── m15.parquet
    │       │   ├── m30.parquet
    │       │   ├── m60.parquet
    │       │   └── m120.parquet
    │       │
    │       └── trajectory/
    │           ├── m5.parquet
    │           ├── m15.parquet
    │           ├── m30.parquet
    │           ├── m60.parquet
    │           └── m120.parquet
    │
    ├── src/
    │   ├── ingestion/
    │   │   └── load_data.py
    │   │
    │   ├── features/
    │   │   ├── multiscale_windows.py
    │   │   ├── build_window_index.py
    │   │   ├── compute_distribution.py
    │   │   ├── compute_amplitude.py
    │   │   └── compute_trajectory.py
    │   │
    │   ├── dataset/
    │   │   ├── validate_windows.py
    │   │   ├── validate_window_index.py
    │   │   ├── validate_distribution.py
    │   │   ├── validate_amplitude.py
    │   │   └── validate_trajectory.py
    │   │
    │   └── statistical_candles/
    │
    ├── experiments/
    ├── notebooks/
    ├── pyproject.toml
    └── README.md
```

---

## 5. Scripts e documentação

Todos os links abaixo apontam para os arquivos do repositório.

### 5.1 Ingestão

- [load_data.py](statistical_candles/src/ingestion/load_data.py)

Importa os dados M1, normaliza os campos, valida os registros e gera o arquivo Parquet processado.

### 5.2 Construção das janelas

- [multiscale_windows.py](statistical_candles/src/features/multiscale_windows.py)
- [build_window_index.py](statistical_candles/src/features/build_window_index.py)

Gera as janelas multiescala e os respectivos índices sobre a série original.

### 5.3 Validação das janelas

- [validate_windows.py](statistical_candles/src/dataset/validate_windows.py)
- [validate_window_index.py](statistical_candles/src/dataset/validate_window_index.py)

Verifica quantidades, continuidade temporal, dimensões e integridade dos índices.

### 5.4 Características de distribuição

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

Cada arquivo possui 30 colunas.

### 5.5 Características de amplitude

- [compute_amplitude.py](statistical_candles/src/features/compute_amplitude.py)
- [validate_amplitude.py](statistical_candles/src/dataset/validate_amplitude.py)

Calcula características geométricas das janelas:

- Amplitude total.
- Amplitude positiva e negativa em relação à abertura.
- Corpo assinado e absoluto.
- Posição do fechamento na amplitude.
- Proporção do corpo.
- Sombras superior e inferior.

Saída: `statistical_candles/data/features/amplitude/`

Cada arquivo possui 14 colunas.

### 5.6 Características de trajetória

- [compute_trajectory.py](statistical_candles/src/features/compute_trajectory.py)
- [validate_trajectory.py](statistical_candles/src/dataset/validate_trajectory.py)

Investiga o caminho percorrido pelo preço dentro de cada janela:

- Deslocamento líquido.
- Distância percorrida.
- Eficiência direcional.
- Quantidade de movimentos positivos, negativos e nulos.
- Alternâncias.
- Maior movimento positivo e negativo.
- Maior sequência positiva e negativa.

Saída: `statistical_candles/data/features/trajectory/`

Cada arquivo possui 16 colunas.

---

## 6. Resultados obtidos

### 6.1 Quantidade de janelas

| Escala | Janelas |
|---|---:|
| M5 | 99.708 |
| M15 | 98.978 |
| M30 | 97.883 |
| M60 | 95.693 |
| M120 | 91.313 |

Todas as escalas passaram pelas auditorias de construção e indexação.

### 6.2 Distribuição

Auditoria aprovada nas cinco escalas.

Observações:

- A dispersão dos preços aumenta com o tamanho da janela.
- A assimetria média permanece relativamente próxima de zero.
- O excesso de curtose das variações muda progressivamente entre escalas.
- As estimativas de assimetria e curtose do M5 são instáveis devido ao pequeno número de observações por janela.

### 6.3 Amplitude

Auditoria aprovada nas cinco escalas.

| Característica | M5 | M15 | M30 | M60 | M120 |
|---|---:|---:|---:|---:|---:|
| Amplitude total | 5,39 | 9,55 | 13,70 | 19,73 | 28,35 |
| Corpo absoluto | 2,74 | 4,81 | 6,86 | 9,78 | 14,38 |
| Proporção do corpo | 46,81% | 46,17% | 45,94% | 45,61% | 46,18% |
| Posição do fechamento | 49,61% | 49,75% | 50,12% | 50,44% | 50,79% |

Achado descritivo: a proporção média do corpo permanece próxima de 46% em todas as escalas analisadas.

A posição média do fechamento permanece próxima do centro da amplitude.

### 6.4 Trajetória

Auditoria aprovada nas cinco escalas.

| Característica | M5 | M15 | M30 | M60 | M120 |
|---|---:|---:|---:|---:|---:|
| Distância percorrida | 4,80 | 16,82 | 34,92 | 71,48 | 144,63 |
| Eficiência direcional | 0,513 | 0,272 | 0,190 | 0,133 | 0,096 |
| Alternâncias médias | 1,48 | 6,44 | 13,88 | 28,76 | 58,53 |

Achado descritivo: a eficiência direcional média diminui conforme aumenta o tamanho da janela.

Isso indica que o deslocamento líquido representa uma parcela progressivamente menor da distância total percorrida.

A redução também é influenciada pelo aumento do número de movimentos e pelo cancelamento entre deslocamentos positivos e negativos. Não constitui, isoladamente, evidência de mudança de regime ou de fractalidade.

---

## 7. Premissas metodológicas

1. Os dados M1 originais são a referência de todas as escalas.
2. Não são utilizadas agregações intermediárias para calcular as características.
3. As amplitudes são expressas em pontos absolutos do ativo.
4. Não são utilizados retornos percentuais como medida central.
5. As características de trajetória são reconstruídas a partir dos fechamentos M1.
6. As características de amplitude utilizam OHLC M1.
7. Janelas não atravessam lacunas de dados.
8. Janelas sobrepostas geram dependência entre observações.
9. Resultados descritivos não devem ser tratados como prova de fractalidade.
10. Não existe, até este estágio, modelo preditivo ou classificação de direção.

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

Executar os scripts a partir da raiz `statistical_candles/`:

```powershell
uv run python src/ingestion/load_data.py
uv run python src/features/multiscale_windows.py
uv run python src/features/build_window_index.py
```

Exemplo de cálculo e validação:

```powershell
uv run python src/features/compute_distribution.py
uv run python src/dataset/validate_distribution.py

uv run python src/features/compute_amplitude.py
uv run python src/dataset/validate_amplitude.py

uv run python src/features/compute_trajectory.py
uv run python src/dataset/validate_trajectory.py
```

As etapas já concluídas não precisam ser executadas novamente, salvo alteração nos dados ou na metodologia.

---

## 9. Estado atual e marcador de continuidade

**STATUS: DESENVOLVIMENTO CONGELADO PARA DOCUMENTAÇÃO**

Última etapa concluída: características de trajetória.

Última auditoria: `validate_trajectory.py`.

Resultado: **5 de 5 escalas aprovadas.**

Classes concluídas:

- [x] Ingestão dos dados M1.
- [x] Construção das janelas multiescala.
- [x] Construção dos índices.
- [x] Auditoria das janelas e índices.
- [x] Distribuição.
- [x] Amplitude.
- [x] Trajetória.
- [ ] Dinâmica.

### PONTO EXATO DE RETOMADA

**Próxima classe: DINÂMICA.**

Nenhum script dessa classe foi implementado.

A próxima implementação deverá preservar duas dimensões:

1. Acelerações com sinal: positivas e negativas.
2. Magnitudes absolutas das mudanças entre variações sucessivas.

Formulação inicial:

\[
\Delta v_i = \Delta P_{i+1} - \Delta P_i
\]

A medida representa a diferença entre deslocamentos sucessivos, expressa em pontos por intervalo de amostragem ao quadrado. Não deve ser interpretada automaticamente como aceleração física.

Características inicialmente propostas:

- Média das variações absolutas.
- Desvio-padrão das variações.
- Maior aceleração positiva.
- Maior aceleração negativa.
- Aceleração média absoluta.
- Desaceleração média.
- Mudança de intensidade entre as metades da janela.
- Variabilidade da intensidade dos movimentos.

**Antes de implementar, revisar a definição matemática de cada característica e evitar redundâncias com a classe Trajetória.**

Não avançar para dinâmica antes de preservar este marcador e confirmar a continuidade metodológica.

---

## 10. Direção geral do projeto

O objetivo final é construir uma base multiescala de características que permita investigar:

- Semelhanças e diferenças estatísticas entre escalas.
- Estruturas recorrentes de movimento.
- Relações entre amplitude, trajetória e dinâmica.
- Mudanças de regime.
- Comportamentos direcionais e não direcionais.
- Possíveis propriedades de escala e estruturas fractais.

A investigação deverá avançar de forma incremental, com scripts independentes, validação dos resultados e documentação de cada etapa.

**Nenhuma hipótese deverá ser considerada comprovada apenas por semelhança visual ou proximidade entre médias.**
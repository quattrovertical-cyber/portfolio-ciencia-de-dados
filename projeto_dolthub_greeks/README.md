# Um problema prático de SQL: Pipeline Quantitativo para Extração Histórica de Opções (SPY) via DoltHub SQL

![Status](https://img.shields.io/badge/Status-Suspenso%20%2F%20Em%20Hiberna%C3%A7%C3%A3o-lightgrey?style=for-the-badge)
![Python](https://img.shields.io/badge/Python-3776AB?style=for-the-badge&logo=python&logoColor=white)
![SciPy](https://img.shields.io/badge/SciPy-8CAAE6?style=for-the-badge&logo=scipy&logoColor=white)
![GitHub Actions](https://img.shields.io/badge/GitHub%20Actions-Arquivado-6e7681?style=for-the-badge&logo=githubactions&logoColor=white)

> [!WARNING]
> **Status do Projeto:** Suspenso / Em Hibernação. Como o schema público do DoltHub não disponibiliza o dado oficial de *Open Interest* (`open_interest`) necessário para medir o posicionamento real dos *dealers*, este pipeline foi substituído pela arquitetura definitiva em produção via **[Databento OPRA](../projeto_databento_greeks)**. Manterei este projeto ainda, pela solução de SQL que propõe.

| Etapa | Escopo | Status |
| :--- | :--- | :--- |
| **1. Extração SQL & Calendário** | Desacoplamento via `yfinance` e consultas paralelas indexadas (`DoltHub`) | ✅ Concluído |
| **2. Modelagem Black-Scholes** | Ponderação sintética de liquidez ($W$) e cálculo analítico de 7 métricas | ✅ Concluído |
| **3. Automação CI/CD** | Execução agendada via GitHub Actions com persistência em CSV (desativada) | ⏸️ Suspenso |
| **4. Consumo Operacional (MT5)** | Leitura via WebRequest e painel visual (migrado para o projeto Databento) | ⏹️ Descontinuado |

Estudo de engenharia de dados quantitativos e SQL focado em extrair cadeias históricas de opções do **SPY** (desde 2019) via API pública do **DoltHub**, contornando limites de *timeout* e modelando exposições de *market makers* (**Net GEX**, **Gamma Flip**, **Net DEX**, **Net VEX**, **Net Vanna**, **Net Charm** e **IV ATM**) por ponderação sintética — mantido no portfólio como referência arquitetural e prova de conceito.

Pipeline automatizado e gratuito de engenharia de dados quantitativos que contorna limitações de *timeout* em consultas SQL públicas, reconstrói a densidade institucional de liquidez na ausência de *Open Interest* histórico e consolida séries diárias de exposições de *market makers* do **SPY** desde 2019.

## O problema:
É conhecida entre os traders quantitativos a grande dificuldade de se obter dados históricos de [Opções](https://www.infomoney.com.br/guias/mercado-de-opcoes/) para [backtesting](https://blog.nelogica.com.br/backtesting/) e modelagem de risco ou mesmo para a modelagem de [estratégias](https://opcoesbr.com.br/estrategias-com-opcoes) financeiras.

Por vezes, as plataformas que disponibilizam esses dados cobram caro por eles (e com razão), em outras vezes, os *endpoints* fornecidos são limitados, lentos ou instáveis.
Neste artigo desenhamos uma esteira de ETL quase completa, ousada, baseada na automação da extração para manter o banco de dados sempre atualizado.

E qual foi o problema de SQL que dá título ao artigo? Bem, no decorrer do processo de desenvolvimento o pipeline esbarrou em vários bloqueios de execução. A ideia simples inicial de extrair os dados de um banco com SQL puro quebrava constantemente, o volume de dados e o tempo envolvido nas consultas impedia a conclusão da tarefa motivando uma nova abordagem para o pipeline. A solução foi encontrada a partir da orquestração com python, que segregou as consultas e direcionou para bancos distintos organizando toda a sequência de tarefas (incluindo o tratamento dos dados e o cálculo das váriaveis) até a construção do banco de dados final.
Adiante você entenderá os problemas que emergiram e as diversas soluções encontradas para contorná-los.

Espero que este trabalho seja útil para você em algum momento, e se encontrar alguma forma mais simples de fazer o mesmo trabalho, por favor, não hesite em me contatar!

## 1. Objetivo e Visão Geral
Construir uma esteira automatizada, gratuita e sem manutenção local para extrair cadeias históricas de opções do [**SPY**](https://br.investing.com/analysis/como-funciona-o-etf-spy-que-replica-o-sp500-200458454) (desde 2019), calcular gregas de 1ª, 2ª e 3ª ordem via [**Black-Scholes**](https://pt.wikipedia.org/wiki/Black-Scholes) e popular um banco de dados com foco na composição de [**GEX**, **DEX** e **VEX**](https://unusualwhales.substack.com/p/understanding-option-greeks-as-well).

## 2. Arquitetura do Sistema (Fluxo ETL)

```text
+-------------------+       +------------------------+
|   Yahoo Finance   |       |      DoltHub SQL       |
| (Calendário/Spot) |       | (Cadeia de Opções SPY) |
+---------+---------+       +-----------+------------+
          +--------------+--------------+
                         v
        +---------------------------------+
        |   Motor Python (GitHub Actions) |
        | - Query por Chave Primária      |
        | - ThreadPoolExecutor (4x)       |
        | - Cálculo Black-Scholes         |
        +----------------+----------------+
                         v
        +---------------------------------+
        |  Persistência Git (CSV < 150KB) |
        |  spy_greeks_history.csv (EOD)   |
        +----------------+----------------+
                         | Implementação futura!
                         v (HTTP GET / WebRequest)
        +---------------------------------+
        |   MetaTrader 5 (Service + Ind)  |
        | - Busca Binária por Data        |
        | - Subjanela Histórica + Painel  |
        | - Automação de estratégias      |
        +---------------------------------+
```

## 3. Desafios Técnicos e Soluções

| Problema Encontrado | Causa Raiz | Solução Implementada |
| :--- | :--- | :--- |
| **Ausência de histórico gratuito em tempo real** | Restrições de licenciamento da OPRA/Cboe impedem APIs abertas retroativas de opções. | Uso da base comunitária aberta [DoltHub](https://www.dolthub.com/repositories/post-no-preference/options) (`post-no-preference/options`), que armazena snapshots diários desde 2019. *(opção escolhida frente ao banco da Kaggle e à API Python Alpha Vangage)* |
| **Timeout na API SQL do DoltHub (`ReadTimeout` / `context deadline exceeded`)** | Consultas abrangentes (`SELECT DISTINCT date` ou intervalos de vários dias) excedem o limite de ~20s do servidor público. | Desacoplamento do calendário da query do DoltHub com a construção de query paralela para compor calendário via [yfinance](https://pypi.org/project/yfinance/) com consultas individuais indexadas pela **chave primária exata** (`WHERE date = 'X' AND act_symbol = 'SPY'`). |
| **Lentidão sequencial na carga inicial (~1.900 pregões)** | Requisições HTTP síncronas uma a uma tornavam o *backfill* suscetível a quedas de rede. | Paralelismo com [ThreadPoolExecutor](https://stackoverflow.com/questions/51828790/what-is-the-difference-between-processpoolexecutor-and-threadpoolexecutor) limitando o número de requisições simultâneas (`max_workers = 4`), aliado à gravação incremental em banco a cada bloco de 40 pregões *(registros)*. |
| **Ausência de `open_interest` no schema público** | A tabela `option_chain` do DoltHub registra gregas e IV, mas omite os contratos em aberto (*Open Interest*) necessários o cálculo das métricas de *GEX, DEX e VEX*. | Ponderação institucional por proximidade do dinheiro (*moneyness* gaussiano) e decaimento por prazo: $\frac{1}{\sqrt{\text{DTE}}}$ filtrada em $\pm 15\%$ do **Spot**. *Veja os detalhes no* [Apêndice A](#apêndice-a--justificativa-metodológica-da-decisão-pela-ponderação-de-variável-para-suprir-a-ausência-de-open-interest). |
| **Alto volume de dados brutos serem armazenados** | Cada pregão contém de 3.500 a 6.500 contratos, pesando o armazenamento e o uso posterior, o tamanho total estimado do banco é de 4,5GB. | Compressão ETL na nuvem ([GitHub Actions](https://docs.github.com/pt/actions/get-started/understand-github-actions)), reduzindo cada pregão a 1 linha consolidada (~70 bytes/dia). |

<br>

### 3.1. Granularidade e funil de redução aproximada do volume de dados

* **Granularidade de Entrada:** Cadeia completa de opções do **SPY** no fechamento (*End of the Day* — EOD), filtrada para strikes entre $85\%$ e $115\%$ do preço *Spot* (~1.200 a 2.500 contratos úteis/dia).
* **Granularidade de Saída:** **Diária (1 registro por pregão)**, atualizada automaticamente 2x ao dia via `cron` no GitHub Actions.

| Etapa do Pipeline | Volume Médio / Dia | Redução Acumulada | O que é descartado / mantido |
| :--- | :--- | :--- | :--- |
| **1. Cadeia Bruta (`option_chain`)** | ~3.500 a 6.500 contratos | — | Todos os strikes e vencimentos listados no fechamento (EOD). |
| **2. Filtro de *Moneyness* ($85\%$ a $115\%$)** | **~1.200 a 2.500 contratos** | **~60% a 66%** | Remove contratos ***deep OTM** e **deep ITM*** sem relevância para o *hedge* dinâmico e para o objetivo do Pipeline. |
| **3. Consolidação ETL (Saída CSV)** | **1 registro (linha)** | **> 99,9%** | Agrega os contratos úteis nas 7 métricas finais para leitura instantânea no motor de consumo *(implementação futura)*. |

<br>

## 4. Implementação detalhada passo a passo

### 4.1. Estrutura de diretórios e dependências do projeto
> **ATENÇÃO: *Requisito crítico de diretório:*** A automação via GitHub Actions depende estritamente desta hierarquia para operar. O arquivo de configuração (`.yml`) deve residir obrigatoriamente dentro do caminho `.github/workflows/` na raiz do repositório; caso contrário, o motor do GitHub não reconhecerá nem disparará o *bot* de atualização agendada.


```text
portfolio-ciencia-de-dados/
├── .github/
│   └── workflows/
│       └── update_dolt_greeks.yml    -> Automação CI/CD
│
└── projeto_dolthub_greeks/
    ├── requirements.txt              -> Dependências 
    ├── build_dolt_greeks.py          -> Motor ETL
    ├── README.md                     -> Você está aqui (documento do projeto)
    ├── images/                       -> Banco de imagens do projeto
    └── data/
        └── spy_greeks_history.csv    -> Banco de dados gerado
```

#### 4.1.1. Dependências  (`projeto_dolthub_greeks/requirements.txt`)

```text
requests
numpy
pandas
scipy
yfinance
```

* **`requests`:** Realiza as requisições HTTP GET contra a API SQL pública do DoltHub para extrair os contratos diários da tabela `option_chain`.
* **`numpy` e `pandas`:** Estruturam e manipulam os *DataFrames* da cadeia de opções, executando as operações vetoriais de filtragem, agrupamento por strike e cálculo acumulado (*cumsum*).
* **`scipy`:** Fornece o módulo `scipy.stats.norm` para avaliar analiticamente a Função Densidade de Probabilidade Normal Padrão $N'(d_1)$ exigida nas equações de **Vanna** e **Charm**.
* **`yfinance`:** Extrai de forma leve o calendário de pregões úteis e os preços históricos de fechamento (*Spot*) do `SPY`, desacoplando a consulta de datas do banco principal de opções.

### 4.2 Automação na nuvem (`.github/workflows/update_dolt_greeks.yml`)

#### 4.2.1. Gatilhos de agendamento e permissões de escrita

```yaml
name: Atualizar Historico SPY Greeks

on:
  schedule:
    - cron: '0 14,22 * * 1-5'
  workflow_dispatch:

permissions:
  contents: write
```
* **Agendamento Recorrente (`schedule` / `cron`):** Configura o GitHub Actions para disparar automaticamente duas vezes por dia útil (`1-5`, de segunda a sexta-feira), às `14:00 UTC` (início do pregão em Nova York) e às `22:00 UTC` (após o fechamento do mercado e consolidação dos dados EOD no DoltHub) - `GMT+0` nativo do GitHub Actions.
* **Execução Sob Demanda (`workflow_dispatch`):** Habilita o gatilho manual na interface web do GitHub, essencial para rodar a carga histórica inicial (*backfill*) ou forçar atualizações pontuais fora da janela agendada.
* **Permissão de Repositório (`contents: write`):** Concede ao *token* temporário da execução o direito de gravar arquivos e realizar *commits* diretamente na branch `main`, sem precisar configurar chaves SSH ou *Personal Access Tokens* externos.

#### 4.2.2. Provisionamento do ambiente virtual e dependências

```yaml
jobs:
  update-csv:
    runs-on: ubuntu-latest
    steps:
      - name: Checkout
        uses: actions/checkout@v4

      - name: Setup Python
        uses: actions/setup-python@v5
        with:
          python-version: '3.11'

      - name: Install dependencies
        run: pip install -r projeto_dolthub_greeks/requirements.txt
```
* **Máquina Efêmera (`ubuntu-latest`):** Sobe um contêiner Linux limpo a cada execução, sem custo de hospedagem contínua.
* **Clonagem com Histórico (`actions/checkout@v4`):** Baixa o código-fonte e a versão mais recente do `spy_greeks_history.csv` já salvo no repositório para que o script Python identifique a última data processada (`last_date`).
* **Ambiente Python (`setup-python@v5` + `pip`):** Configura o Python `3.11` e instala exatamente as bibliotecas declaradas no `requirements.txt`.

#### 4.2.3. Execução do motor ETL e Git

```yaml
      - name: Run DoltHub Greeks script
        run: python projeto_dolthub_greeks/build_dolt_greeks.py

      - name: Commit CSV
        run: |
          git config --local user.email "actions@github.com"
          git config --local user.name "Quant Greeks Bot"
          git add projeto_dolthub_greeks/data/spy_greeks_history.csv
          git commit -m "data: update SPY historical greeks" || exit 0
          git push
```
* **Processamento (`Run DoltHub Greeks script`):** Executa o `build_dolt_greeks.py`, que consulta apenas os pregões inéditos e atualiza o CSV localmente dentro do contêiner.
* **Persistência Condicional (`Commit CSV`):** Identifica o robô no Git local (`Quant Greeks Bot`), adiciona o CSV atualizado ao *stage* e executa `git commit ... || exit 0`. O operador `|| exit 0` garante que o workflow finalize com sucesso (sem marcar falso erro) nos dias de feriado nos EUA em que nenhum pregão novo foi adicionado ao arquivo. Por fim, o `git push` publica o CSV atualizado no repositório.

### 5.1. Motor ETL (`build_dolt_greeks.py`)

#### 5.1.1. importação de bibliotecas e parâmetros globais
```python
import os
import time
import requests
import numpy as np
import pandas as pd
import yfinance as yf
from scipy.stats import norm
from concurrent.futures import ThreadPoolExecutor, as_completed

BASE_DOLT   = "https://dolthub.com"
API_OPTIONS = BASE_DOLT + "/api/v1alpha1/post-no-preference/options/master"
CSV_PATH    = "projeto_dolthub_greeks/data/spy_greeks_history.csv"
SYMBOL      = "SPY"
RISK_FREE   = 0.045
```
* **Controle de Sistema e Rede (`os`, `time`, `requests`):** Gerenciam a criação automática de diretórios no servidor, pausas de segurança entre requisições HTTP e chamadas GET à API REST/SQL do DoltHub.
* **Computação Vetorial e Estatística (`numpy`, `pandas`, `scipy.stats.norm`):** processam milhares de contratos simultaneamente sem laços lentos, além de fornecer a Função Densidade de Probabilidade Normal Padrão $(N'(d_1))$ necessária para as equações de **Black-Scholes**.
* **Calendário e Paralelismo (`yfinance`, `ThreadPoolExecutor`):** O `yfinance` extrai rapidamente a série histórica de fechamentos do `SPY` para mapear os dias úteis, enquanto o `ThreadPoolExecutor` permite disparar múltiplas consultas SQL em paralelo.
* **Constantes do Modelo:** Define o endpoint público da base `post-no-preference/options`, o caminho relativo do arquivo de saída (`CSV_PATH`), o ativo-alvo (`SPY`) e a taxa livre de risco anualizada (`RISK_FREE = 0.045`, equivalente a \(4,5\%\) a.a.).
#### 5.1.2. Extração indexada e tolerante a falhas (`fetch_day_options`)

```python
def fetch_day_options(date_str: str) -> pd.DataFrame:
    sql = (
        f"SELECT expiration, strike, call_put, vol, delta, gamma, theta, vega "
        f"FROM option_chain WHERE date = '{date_str}' AND act_symbol = '{SYMBOL}'"
    )
    for tentativa in range(3):
        try:
            resp = requests.get(API_OPTIONS, params={"q": sql}, timeout=25)
            resp.raise_for_status()
            data = resp.json()
            if data.get("query_execution_status") == "Success":
                rows = data.get("rows", [])
                if not rows:
                    return pd.DataFrame()
                df = pd.DataFrame(rows)
                df["date"] = date_str
                return df
        except Exception:
            time.sleep(1.5 * (tentativa + 1))
    return pd.DataFrame()
```
* **Consulta Direta na Chave Primária:** A cláusula `WHERE date = '{date_str}' AND act_symbol = '{SYMBOL}'` acessa diretamente a partição indexada daquele dia na tabela `option_chain`. Isso elimina varreduras completas no banco (*full table scans*) e reduz o tempo de resposta de dezenas de segundos para frações de segundo.
* **Seleção Enxuta de Colunas:** Traz apenas os 8 campos estritamente necessários (`expiration`, `strike`, `call_put`, `vol`, `delta`, `gamma`, `theta`, `vega`), economizando largura de banda e memória.
* **Mecanismo de *Retry* com *Backoff*:** Caso ocorra instabilidade momentânea na API pública, o laço `for tentativa in range(3)` repete a requisição até 3 vezes, aguardando $(1,5\text{s})$, $(3,0\text{s})$ e $(4,5\text{s})$ antes de desistir e retornar um `DataFrame` vazio sem interromper o restante do lote.

#### 5.1.3. Sanitização e ponderação sintética de liquidez ([Apêndice A](#apêndice-a--justificativa-metodológica-da-decisão-pela-ponderação-de-variável-para-suprir-a-ausência-de-open-interest), `compute_day_metrics` — parte 1)

```python
def compute_day_metrics(df_day: pd.DataFrame, spot: float) -> dict:
    df = df_day.copy()
    for col in ["strike", "vol", "delta", "gamma", "vega", "theta"]:
        df[col] = pd.to_numeric(df[col], errors="coerce").fillna(0.0)

    df = df[(df["strike"] > 0) & (df["vol"] > 0.01) & (df["vol"] < 3.0)]
    df = df[(df["strike"] >= spot * 0.85) & (df["strike"] <= spot * 1.15)]
    if df.empty:
        return None

    dt_curr = pd.to_datetime(df["date"].iloc[0])
    dt_exp  = pd.to_datetime(df["expiration"])
    dte     = ((dt_exp - dt_curr).dt.days).clip(lower=1)
    T       = dte / 365.0
    sqrt_T  = np.sqrt(T)

    moneyness = np.abs(np.log(spot / df["strike"]))
    weight    = np.exp(-12.0 * moneyness) * (1.0 / np.sqrt(dte)) * 1000.0
    sign      = np.where(df["call_put"].str.upper().str.startswith("C"), 1.0, -1.0)
```
* **Limpeza Tipográfica e Corte de Ruído:** Converte todas as colunas numéricas com `pd.to_numeric(..., errors="coerce")` para evitar falhas por strings nulas vindas do JSON. Em seguida, descarta distorções de volatilidade implícita (`vol <= 1%` ou `vol >= 300%`) e restringe a análise aos strikes ativos dentro de $\pm 15\%$ do preço *Spot* ($0,85 \cdot S \le K \le 1,15 \cdot S$).
* **Cálculo de Maturidade (`dte` e `T`):** Calcula os dias corridos até o vencimento (`dt_exp - dt_curr`) aplicando `.clip(lower=1)` para impedir divisão por zero em opções que vencem no próprio dia (*0DTE*), convertendo o prazo para fração de ano ($T = \text{DTE} / 365$).
* **Densidade Sintética (`weight`) e Polaridade (`sign`):** Multiplica o decaimento gaussiano por *moneyness* ($e^{-12 \cdot |\ln(S/K)|}$) pelo fator de concentração em prazos curtos ($\frac{1}{\sqrt{\text{DTE}}}$) e escala por $1000$. Por fim, atribui polaridade $+1$ para *Calls* e $-1$ para *Puts* conforme a convenção padrão de posicionamento líquido dos *Market Makers*.

#### 5.1.4. Equações de Black-Scholes e Gregas de 2ª e 3ª Ordem ([Apêndice B](#apêndice-b--métricas-calculadas), `compute_day_metrics` — parte 2)
```python
    d1     = (np.log(spot / df["strike"]) + (RISK_FREE + 0.5 * df["vol"]**2) * T) / (df["vol"] * sqrt_T)
    d2     = d1 - df["vol"] * sqrt_T
    pdf_d1 = norm.pdf(d1)

    vanna = -pdf_d1 * (d2 / df["vol"])
    charm = -pdf_d1 * ((2.0 * RISK_FREE * T - d2 * df["vol"] * sqrt_T) / (2.0 * T * df["vol"] * sqrt_T))

    df["gex"]   = df["gamma"] * weight * 100.0 * (spot**2) * 0.01 * sign
    df["dex"]   = df["delta"] * weight * 100.0 * spot
    df["vex"]   = df["vega"]  * weight * 100.0 * sign
    df["vanna"] = vanna       * weight * 100.0 * spot * 0.01
    df["charm"] = charm       * weight * 100.0 * spot
```
* **Termos $d_1$, $d_2$ e Densidade Normal $N'(d_1)$:** Como o DoltHub fornece apenas as gregas de 1ª ordem (`delta`, `gamma`, `vega`, `theta`), o script reconstrói $d_1$ e $d_2$ vetorizados a partir do *Spot*, strike, taxa livre de risco (`RISK_FREE`) e volatilidade implícita (`vol` ou `IV`), avaliando a função densidade normal padrão via `norm.pdf(d1)`.
* **Derivação de Vanna e Charm:** Calcula analiticamente a sensibilidade cruzada do *Delta* em relação à volatilidade (`vanna`) e o decaimento temporal do *Delta* (`charm`), essenciais para capturar fluxos de *volatility crush* e vencimentos curtos (*0DTE*).
* **Consolidação das Exposições:** Multiplica cada grega pelo peso sintético (`weight`), pelo fator padrão de 100 ações por contrato e pelas respectivas escalas do ativo subjacente (`spot` ou `spot**2 * 0.01` no caso do GEX), aplicando a polaridade (`sign`) nas métricas simétricas (`gex` e `vex`).

#### 5.1.5. Detecção do *Gamma Flip*, *IV*, *ATM* e normalização (`compute_day_metrics` — parte 3)

```python
    by_stk = df.groupby("strike", as_index=False)["gex"].sum().sort_values("strike")
    by_stk["cum"] = by_stk["gex"].cumsum()
    flip = spot
    for i in range(1, len(by_stk)):
        c0, c1 = by_stk.iloc[i - 1]["cum"], by_stk.iloc[i]["cum"]
        if (c0 < 0 <= c1) or (c0 > 0 >= c1):
            flip = float(by_stk.iloc[i]["strike"])
            break

    atm = df[(df["strike"] >= spot * 0.985) & (df["strike"] <= spot * 1.015)]
    atm_iv = float(atm["vol"].mean() * 100.0) if not atm.empty else float(df["vol"].median() * 100.0)

    return {
        "date": df["date"].iloc[0],
        "spot": round(spot, 2),
        "gamma_flip": round(flip, 2),
        "net_gex": round(df["gex"].sum() / 1e7, 4),
        "net_dex": round(df["dex"].sum() / 1e7, 4),
        "net_vex": round(df["vex"].sum() / 1e5, 4),
        "net_vanna": round(df["vanna"].sum() / 1e6, 4),
        "net_charm": round(df["charm"].sum() / 1e5, 4),
        "atm_iv": round(atm_iv, 2)
    }
```
* **Identificação do *Gamma Flip* (`by_stk`):** Agrupa o `gex` líquido por strike em ordem ascendente e calcula a soma acumulada (`cumsum()`). O laço percorre a curva acumulada até encontrar o ponto exato de inversão de sinal (`c0 < 0 <= c1` ou `c0 > 0 >= c1`), definindo a fronteira estrutural entre regime amortecido e regime volátil.
* **Extração da Volatilidade Implícita no Dinheiro (`atm_iv`):** Filtra contratos na janela estreita de $pm 1,5\%$ ao redor do *Spot* $(0,985 \cdot S \le K \le 1,015 \cdot S)$ e calcula a média percentual de `vol`, utilizando a mediana global da cadeia como *fallback* seguro.
* **Normalização de Escala:** Divide os somatórios por potências de 10 (`1e7`, `1e6`, `1e5`) para manter todas as métricas em ordens de grandeza legíveis e arredondadas a 4 casas decimais no CSV.

#### 5.1.6. Orquestração paralela e persistência incremental (`process_single_day` e `main`)

```python
def process_single_day(date_str: str, spot: float):
    df_day = fetch_day_options(date_str)
    if df_day.empty:
        return None
    return compute_day_metrics(df_day, spot)

def main():
    os.makedirs(os.path.dirname(CSV_PATH), exist_ok=True)
    if os.path.exists(CSV_PATH):
        existing = pd.read_csv(CSV_PATH)
        last_date = str(existing["date"].max()) if not existing.empty else "2019-02-01"
    else:
        existing = pd.DataFrame()
        last_date = "2019-02-01"

    hist = yf.download(SYMBOL, start=last_date, progress=False, auto_adjust=False)
    if hist.empty:
        return

    close_series = hist["Close"][SYMBOL] if isinstance(hist.columns, pd.MultiIndex) else hist["Close"]
    spot_map = {
        idx.strftime("%Y-%m-%d"): float(val)
        for idx, val in close_series.items()
        if idx.strftime("%Y-%m-%d") > last_date and pd.notna(val) and float(val) > 0
    }

    dates_list = sorted(spot_map.keys())
    chunk_size = 40

    for i in range(0, len(dates_list), chunk_size):
        chunk = dates_list[i : i + chunk_size]
        records = []

        with ThreadPoolExecutor(max_workers=4) as executor:
            futures = {executor.submit(process_single_day, d, spot_map[d]): d for d in chunk}
            for fut in as_completed(futures):
                rec = fut.result()
                if rec:
                    records.append(rec)

        if records:
            df_new   = pd.DataFrame(records)
            existing = pd.concat([existing, df_new], ignore_index=True).drop_duplicates(subset=["date"]).sort_values("date")
            existing.to_csv(CSV_PATH, index=False)
```
* **Controle de Estado Incremental (`last_date`):** Antes de consultar qualquer API, verifica se `spy_greeks_history.csv` já existe. Se existir, lê a maior data gravada para baixar apenas os pregões inéditos; caso contrário, inicia a carga histórica completa a partir de `2019-02-01`.
* **Mapeamento de Calendário via Yahoo Finance:** Baixa os preços de fechamento não ajustados (`auto_adjust=False`, preservando o valor nominal exato que os strikes das opções referenciavam na época) e monta o dicionário `spot_map` relacionando cada data útil ao respectivo preço *Spot*.
* **Execução Paralela em Blocos (*Checkpoints*):** Divide as datas pendentes em lotes de 40 dias (`chunk_size = 40`). Em cada bloco, abre 4 *threads* simultâneas (`max_workers=4`) via `ThreadPoolExecutor` e salva o CSV atualizado no repositório logo após a conclusão do lote, garantindo que nenhum progresso seja perdido em caso de interrupção.

<br>

## Apêndice A — justificativa metodológica da decisão pela Ponderação de variável para suprir a Ausência do dado de **Open Interest**

### A.1. Fundamento da escolha
Como o schema público do banco não informa o número de contratos em aberto (*Open Interest*) por strike, teríamos o mesmo peso das opções ilíquidas *(distantes do preço de mercado ou **OTM**)* atribuído às opções líquidas negociadas no dinheiro (**ATM**).

Para evitar essa distorção sem introduzir ruído arbitrário, substituiu-se o **Open Interest** por uma **função contínua de densidade de liquidez ($W$)** sob dois fatores da microestrutura do mercado de opções:
1. **Concentração Gaussiana no Dinheiro (*Moneyness*):** A maior parcela do fluxo institucional e do *hedge* dinâmico dos *Market Makers* concentra-se na vizinhança imediata do preço *Spot* ($S$), decaindo exponencialmente conforme o strike ($K$) se afasta: $e^{-12 \cdot |\ln(S/K)|}$.
2. **Dominância dos Vencimentos Curtos:** O giro diário e a sensibilidade de *Gamma/Charm* concentram-se nos prazos mais curtos, modelados pelo decaimento temporal $\frac{1}{\sqrt{\text{DTE}}}$ dentro de uma janela ativa de $\pm 15\%$ ao redor do *Spot*.

### A.2. Impacto comparativo na modelagem das gregas

| Dimensão do Modelo | Com *Open Interest* Real | Com Ponderação Sintética ($W$) | Impacto no Objetivo de Modelagem |
| :--- | :--- | :--- | :--- |
| **Escala Numérica** | Expressa em unidades monetárias absolutas (ex.: Bilhões de US\$). | Expressa como um **índice relativo contínuo**, uma "curva" de exposição. | **Nulo para séries temporais:** Como o objetivo é modelar a dinâmica, o sinal ($+/-$), a inclinação e os extremos relativos de `GEX`, `DEX`, `VEX`, `Vanna` e `Charm`, a mudança de escala não altera a estrutura da série. |
| **Captura de Assimetria (*IV Skew*)** | Combina assimetria de volume com assimetria de volatilidade implícita. | Isola e captura a **assimetria pura da superfície de volatilidade implícita (`vol`) e das gregas reais** da cadeia. | **Preservado:** Como `vol`, `delta`, `gamma` e `vega` são dados reais observados no fechamento, qualquer estresse direcional ou expansão de *skew* desloca o `Net GEX`, `Net Vanna` e `Gamma Flip` na mesma direção do fluxo institucional. |
| **Suavidade Estatística** | Sujeita a saltos abruptos em dias de vencimento trimestral (*OpEx*) ou rolagem de grandes fundos. | Produz uma **curva estacionária e livre de ruído de rolagem**, refletindo a pressão estrutural média da cadeia. | **Vantajoso para modelagem quantitativa:** Elimina distorções pontuais de lotes isolados (*outliers* de um único strike) e mantém a consistência intertemporal da série desde 2019. |

### A.2.1. Gráfico comparativo: Open Interest real vs. Ponderação Sintética
![Comparativo de Ponderação de Liquidez](./images/oi_ponderado_modelo.jpeg)

### Apêndice B — Métricas calculadas

Todas as métricas são calculadas em tempo real, antes do armazenamento do dado no banco de dados final (entrega do dado processado).

| Métrica | Fórmula / Definição Aplicada | Leitura Operacional |
| :--- | :--- | :--- |
| **Net GEX** | $\sum \Gamma \cdot W \cdot 100 \cdot S^2 \cdot 0.01 \cdot (\pm 1)$ | Positivo = mercado amortecido (reversão); Negativo = volatilidade amplificada. |
| **Gamma Flip** | Strike onde o GEX acumulado cruza zero | Fronteira estrutural entre regime de estabilidade e aceleração de tendência. |
| **Net Vanna** | $\sum -N'(d_1)\frac{d_2}{\sigma} \cdot W \cdot 100 \cdot S \cdot 0.01$ | Mede o fluxo de recompra/venda dos *dealers* induzido por quedas ou altas na volatilidade implícita ([implied volatility — IV](https://en.wikipedia.org/wiki/Implied_volatility)). |
| **Net DEX** | $\sum \Delta \cdot W \cdot 100 \cdot S$ | Exposição direcional líquida acumulada na cadeia de opções. |
| **Net VEX** | $\sum \nu \cdot W \cdot 100 \cdot (\pm 1)$ | Sensibilidade financeira da carteira dos *dealers* a variações na volatilidade implícita. |
| **Net Charm** | $\sum \frac{\partial \Delta}{\partial t} \cdot W \cdot 100 \cdot S$ | Pressão mecânica de *delta decay* gerada pela passagem do tempo (efeito vencimentos curtos). |
| **IV ATM (%)** | Média da volatilidade implícita no intervalo $S \pm 1.5\%$ | Termômetro histórico da volatilidade implícita no dinheiro. |

<br>

## 6. Referências e Fontes de Dados

#### Bases de Dados e APIs
* **DoltHub — Cadeia Histórica de Opções (`post-no-preference/options`):** Base comunitária utilizada para extração histórica diária de gregas e volatilidade implícita do `SPY`. Disponível em: [https://dolthub.com](https://dolthub.com)
* **DoltHub — Histórico de Ações (`post-no-preference/stocks`):** Base complementar de séries históricas OHLCV avaliada durante o desacoplamento das consultas SQL. Disponível em: [https://dolthub.com](https://dolthub.com)
* **Yahoo Finance (`yfinance`):** Fonte utilizada para mapeamento rápido do calendário de pregões úteis e preços nominais de fechamento (*Spot*) do `SPY`. Disponível em: [https://pypi.org](https://pypi.org)

#### Fundamentação Teórica e Microestrutura de Opções
* **Black, F., & Scholes, M. (1973):** *The Pricing of Options and Corporate Liabilities*. Journal of Political Economy, 81(3), 637–654. (Base analítica para derivação de $d_1$, $d_2$, Vanna e Charm).
* **SqueezeMetrics (2017–2020):** *The Implied Order Book* & *Gamma Exposure (GEX) Whitepapers*. (Metodologia de referência para posicionamento líquido de *Market Makers*, *Gamma Flip* e exposição nocional por variação percentual). Disponível em: [https://squeezemetrics.com](https://squeezemetrics.com)

#### Stack Tecnológica e Automação
* **GitHub Actions Documentation:** Orquestração de workflows agendados (`cron`) e integração contínua para persistência automatizada em repositórios Git. Disponível em: [https://github.com](https://github.com)
* **SciPy (`scipy.stats.norm`):** Implementação numérica da função densidade de probabilidade normal padrão utilizada no cálculo das gregas de 2ª e 3ª ordem. Disponível em: [https://scipy.org](https://scipy.org)

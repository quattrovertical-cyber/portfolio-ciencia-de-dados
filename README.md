# Portfólio — Ciência de Dados & Finanças Quantitativas

Repositório central com estudos aplicados, pipelines automatizados e análises empíricas voltadas ao **mercado financeiro**, **engenharia de dados** e **ciência de dados**.

---

## Áreas de Foco

* **Mercado Financeiro & Derivativos:** Microestrutura de opções, cálculo de exposições de *market makers* (GEX, DEX, VEX, Vanna, Charm), superfícies de volatilidade e séries temporais.
* **Engenharia de Dados & Automação:** Pipelines incrementais em Python, ingestão de dados institucionais, CI/CD com GitHub Actions e integração com MetaTrader 5.
* **Analytics & Risco:** Análise exploratória, detecção de anomalias e regras de negócio aplicadas a segurança financeira.

---

## Stack Tecnológica

* **Linguagens:** Python, SQL (PostgreSQL, DuckDB, BigQuery), MQL5
* **Processamento & Estatística:** Pandas, NumPy, SciPy, Statsmodels
* **Mercado & Backtesting:** Databento OPRA, yfinance, VectorBT, Riskfolio-Lib, QuantStats
* **Visualização & Automação:** Matplotlib, Seaborn, Jupyter Notebook, GitHub Actions, uv

---

## Estrutura do Repositório

### 1. Microestrutura de Opções & Dealer Exposure (SPY / S&P 500)
* **Pasta:** `./projeto_databento_greeks`
* **Status:** Concluído (Automação diária ativa via GitHub Actions)
* **Resumo:** Extração incremental via Databento (`OPRA.PILLAR`), inversão vetorial de IV (Black-Scholes) e cálculo de Net GEX ajustado, DEX, VEX, Vanna, Charm, Zero-Gamma dinâmico e Walls, validados contra séries reais do US500 e VIX (Tickmill).

### 2. Detecção de Fraudes em Transações Financeiras
* **Pasta:** `./projeto-sql-fraude`
* **Status:** Concluído
* **Resumo:** Investigação analítica em SQL, identificação de padrões atípicos de movimentação e estruturação de regras de prevenção a risco.

### 3. Estudo Comparativo de Schemas Históricos (DoltHub)
* **Pasta:** `./projeto_dolthub_greeks`
* **Status:** Arquivado (Fase exploratória)
* **Resumo:** Protótipo inicial de ingestão de cadeias de opções via DoltHub, utilizado para validar limitações de schema (`open_interest` ausente) antes da migração para o Databento OPRA.

### 4. Artigos & Notas Técnicas
* **Pasta:** `./artigos`
* **Status:** Em evolução contínua
* **Resumo:** Textos técnicos, revisões metodológicas e estudos quantitativos publicados.

---

## Próximos Projetos (Roadmap)

* **Otimização de Portfólios & Risco/Retorno:** Alocação quantitativa com `Riskfolio-Lib` e análise de métricas com `QuantStats`.
* **Integração & Backtesting Algorítmico (MQL5 + Python):** Execução e validação de estratégias baseadas em regimes de volatilidade e níveis institucionais de opções.

---

## Contato

* **LinkedIn:** [linkedin.com/in/matheus-banos-ds](https://www.linkedin.com/in/matheus-banos-ds/)
* **E-mail:** matheus.banos-data@outlook.com

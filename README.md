# Portfólio — Ciência de Dados & Finanças Quantitativas

![Status](https://img.shields.io/badge/Portf%C3%B3lio-Ativo%20%26%20Em%20Evolu%C3%A7%C3%A3o-brightgreen?style=for-the-badge)
![Python](https://img.shields.io/badge/Python-3776AB?style=for-the-badge&logo=python&logoColor=white)
![SQL](https://img.shields.io/badge/SQL-BigQuery%20%7C%20PostgreSQL-4285F4?style=for-the-badge)
![MQL5](https://img.shields.io/badge/MQL5-MetaTrader%205-2088FF?style=for-the-badge)

> [!TIP]
> **Visão Geral:** Repositório central de pesquisa quantitativa, engenharia de dados e analytics aplicado ao mercado financeiro e risco operacional — unindo pipelines automatizados em produção, indicadores institucionais em MQL5, artigos técnicos e investigação científica sob *Spec-Driven Development* (SDD).

---

## Projetos Concluídos & Em Produção

* **[Dealer Exposure & Microestrutura (Databento OPRA)](./projeto_databento_greeks)** — **✅ Concluído & Em Produção**
  Pipeline diário automatizado via GitHub Actions que extrai cadeias de opções do SPY, inverte volatilidade implícita e consolida Net GEX, DEX, VEX, Vanna, Charm e Zero-Gamma dinâmico validados contra o US500.
* **[Detecção de Fraude em Transações (SQL / BigQuery)](./projeto_sql_fraude)** — **✅ Concluído**
  Análise end-to-end sobre 150 mil operações financeiras, auditoria de modelo de score por decis e desenho de política híbrida de revisão manual (70% de captura revisando 30% da fila), com relatório em PDF e deck executivo.

---

## Projetos & Pesquisa Ativa

* **[Detecção de Fraude em Compras Online — Capstone Python](./projeto_capstone_fraude)** — **🔄 Em Implementação**
  Pipeline reprodutível em Python (`Pandas`, `PyArrow`, `uv`) que integra múltiplas fontes (`xlsx`, `csv`, `json`), persiste bases analíticas em Parquet e executa análise exploratória univariada e bivariada (valor, horário, entrega de documentos e correlação de 10 scores) sobre 150.000 compras, preparando a etapa de modelagem preditiva.
* **[Direção, Retorno à Média e Fadiga — US500 M1](./projeto_features_prediction)** — **🔄 Em Implementação**
  Estudo probabilístico em 8 classes de atributos e 9 alvos desacoplados (`H1`, `H5`, `H30`) com contratos de dados (`Spec.C.00`) e chaves temporais (`Spec.B.00`) aprovados sob fluxo SDD.
* **[Quantitative SMC — Reversão e Continuidade](./projeto_quantitative_smc)** — **🔄 Em Implementação**
  Arquitetura científica mapeada em 25 domínios (`A–Y`) combinando *Market Profile*, *Volume Profile*, *SMC/ICT* e redes neurais sob validação *Walk-Forward* para avaliar passagens em extremos de liquidez.

---

## Artigos Técnicos & Estudos Quantitativos ([`./artigos`](./artigos))

* **[Acidentes, probabilidade, estatística e sociedade](./artigos/acidentes-probabilidade-estatistica-e-sociedade.md)**
  Como comunicar o risco acumulado no chão de fábrica? O exemplo de um trabalhador com uma marreta mostra por que, mesmo com 99,9% de chance de sair ileso a cada golpe, a probabilidade de pelo menos um acidente ultrapassa 50% em 693 golpes independentes.
* **[Curva a Termo e Carrego do Ouro — Gold Term Structure Panel (v5.00)](./artigos/curva_a_termo_e_carrego_do_ouro.md)**
  Modelagem institucional de *Cost-of-Carry* para o ouro (COMEX `GC1..GC6`, *Spot Sync -15m*, `^GVZ` e US T-Bill `^IRX`), formalizando *Roll Yield Daily* (RYD), *Gold Lease Rate* implícito e *Volatility Risk Premium* (VRP) com arquitetura desacoplada (*Service* + Indicador) no MetaTrader 5.
* **[Ecossistema Quantitativo GEX & DIX para MetaTrader 5](./artigos/ecossistema_quantitativo_GEX-DIX_para_MT5.md)**
  Arquitetura completa de 2 *Services* e 2 Indicadores MQL5 para monitoramento em tempo real do regime de *Gamma Exposure* (Cboe SPX — *Gamma Flip*, *Call/Put Walls*, *HVL*, *Magneto* e perfil lateral de strikes) integrado ao histórico de *Dark Pools* (*DIX / SqueezeMetrics* desde 2011).
* **[Arbitragem Estatística e Detecção de Regimes de Volatilidade (S&P 500 vs. VIX)](./artigos/estudo_de_caso_vix%26sp.md)**
  Estudo de caso histórico (2020–2026) propondo um modelo híbrido de dupla camada (regressão OLS em retornos logarítmicos + nível logarítmico) com **Trava de Regime** e evolução para **Trava Elástica criticamente amortecida (MMA-02)** em tempo constante $O(1)$ para evitar contaminação de janela móvel em crises.
* **[Arquitetura de Dados e Isolamento de Ambientes Virtuais com `uv`](./artigos/venvs.md)**
  Guia prático de engenharia de dados demonstrando como resolver conflitos críticos de dependências (ex.: `yfinance` vs. `alpaca-trade-api` no mesmo pipeline ETL) isolando extratores em ambientes `.venv` independentes orquestrados por um motor central Python.

---

## Estudos Arquivados & Referências Históricas

* **[Pipeline SPY via DoltHub SQL](./projeto_dolthub_greeks)** — **⏸️ Suspenso / Em Hibernação**
  Protótipo ETL paralelo com ponderação sintética de liquidez; substituído pelo pipeline Databento devido à ausência de *Open Interest* oficial no schema público.
* **[ML Regimes — Statistical Candles M5](./projeto_ml_regimes)** — **⏸️ Pausado**
  Extração determinística de 28 descritores de *ticks* US500 (`Spec A2` concluída nas Issues #10 e #11), com etapas de modelagem causal e WFA congeladas no backlog.

---

## Stack Tecnológica

* **Linguagens & Dados:** Python, SQL (BigQuery, PostgreSQL, DuckDB), MQL5, Parquet, TOML
* **Ciência de Dados & Estatística:** Pandas, NumPy, SciPy, Statsmodels, LightGBM, CatBoost
* **Qualidade & Automação:** GitHub Actions (CI/CD), `uv`, Pytest (TDD), Spec-Driven Development

## Contato

* **LinkedIn:** [linkedin.com/in/matheus-banos-ds](https://www.linkedin.com/in/matheus-banos-ds/)
* **E-mail:** matheus.banos-data@outlook.com

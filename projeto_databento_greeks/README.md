# Pipeline Quantitativo de Exposições de Opções (SPY / S&P 500) via Databento OPRA

# Pipeline Quantitativo de Exposições de Opções (SPY / S&P 500)

![Status](https://shields.io/badge/Status-Conclu%C3%ADdo%20%26%20Em%20Produ%C3%A7%C3%A3o-brightgreen?style=for-the-badge)
![Python](https://shields.io/badge/Python-3776AB?style=for-the-badge&logo=python&logoColor=white)
![NumPy](https://shields.io/badge/NumPy-013243?style=for-the-badge&logo=numpy&logoColor=white)
![GitHub Actions](https://shields.io/badge/GitHub%20Actions-Automatizado-2088FF?style=for-the-badge&logo=githubactions&logoColor=white)

> [!TIP]
> **Status do Projeto:** Concluído e em Produção (Atualização diária automatizada).
> 
> - **1. Extração e Filtro OCC:** Coleta histórica e incremental de contratos ativos via API — ✅ Concluído
> - **2. Cálculo Vetorial:** Inversão de volatilidade implícita e agregação das 10 métricas de gregas — ✅ Concluído
> - **3. Validação Empírica:** Cruzamento com séries diárias de índice e volatilidade (203 pregões) e painel visual — ✅ Concluído
> - **4. Automação:** Rotina agendada em dias úteis após o fechamento de mercado — ✅ Concluído

Pipeline automatizado de engenharia de dados quantitativos e microestrutura de opções que extrai séries históricas consolidadas da cadeia de opções do **SPY** (`OPRA.PILLAR`) via **Databento**, calcula a superfície de Volatilidade Implícita (IV) e agrega as exposições institucionais dos *market makers* (**Net GEX**, **Adjusted Net GEX**, **Net DEX**, **Net VEX**, **Net Vanna**, **Net Charm**, **Zero-Gamma / Gamma Flip**, **Call Wall**, **Put Wall** e **IV ATM**).

## 1. Arquitetura e Evolução de Engenharia de Dados

A construção do pipeline passou por uma validação rigorosa de fontes institucionais para garantir **Open Interest (`open_interest`)** e **preços de liquidação (`settlement/close`)** reais sem distorções:

1. **DoltHub (Descartado):** Schema público não contempla `open_interest` histórico, inviabilizando o cálculo de posicionamento líquido dos *dealers*.
2. **Alpha Vantage (Descartado):** Endpoint histórico de opções (`HISTORICAL_OPTIONS`) restrito a planos corporativos pagos.
3. **Databento OPRA (`OPRA.PILLAR` — Arquitetura Final):**
   - **Pré-filtragem determinística OCC:** Geração local da grade de contratos ativos (vencimentos diários/semanais até 14 dias + sextas-feiras até 90 dias, strikes de US$ 1 dentro de ±6% do Spot e US$ 5 até ±15%).
   - **Extração cirúrgica (`statistics`):** Consumo exclusivo do schema `statistics` (US$ 11/GB), unindo `stat_type == 9` (*Open Interest* oficial da OCC) e `stat_type` `3`/`11` (*Settlement/Close Price*), com trava preventiva de custo via `metadata.get_cost()`.
   - **Inversão Vetorial de IV:** Resolução simultânea via método de **Newton-Raphson vetorizado em NumPy** sobre o modelo de **Black-Scholes-Merton**.

## 2. Metodologia Matemática das Exposições

Para cada contrato ativo $(i)$ com *Open Interest* $(\text{OI}_i)$, multiplicador $(M = 100)$, preço à vista $(S)$ e volatilidade implícita $(\sigma_i)$:

| Métrica | Formulação / Definição | Papel na Microestrutura |
| :--- | :--- | :--- |
| **Net GEX (\$B)** | $(\sum \Gamma_i \cdot \text{OI}_i \cdot M \cdot S^2 \cdot 0.01 \cdot \text{sign}_i)$ | Fluxo mecânico de *delta-hedging* dos *dealers* por variação de 1% no índice. |
| **Adjusted Net GEX (\$B)** | $(\text{Net GEX}_t - \text{Mediana}_{60d}(\text{Net GEX}))$ | Remove o viés estrutural de *Put-Skew* (hedge institucional contínuo no SPY). |
| **Zero-Gamma (`gamma_flip_adj`)** | Nível teórico $(S^*)$ onde $(\text{Adjusted Net GEX}(S^*) = 0)$ | Fronteira dinâmica entre regime de amortecimento (*Long Gamma*) e expansão (*Short Gamma*). |
| **Net DEX (\$B)** | $(\sum \Delta_i \cdot \text{OI}_i \cdot M \cdot S)$ | Exposição direcional equivalente em ações/futuros acumulada na cadeia. |
| **Net VEX (\$M)** | $(\sum \mathcal{V}_i \cdot \text{OI}_i \cdot M \cdot \text{sign}_i)$ | Sensibilidade da carteira de opções a choques de Volatilidade Implícita (Vega). |
| **Net Vanna (\$B)** | $(\sum \frac{\partial \Delta_i}{\partial \sigma} \cdot \text{OI}_i \cdot M \cdot S \cdot \text{sign}_i)$ | Fluxo de re-hedging gerado pela variação conjunta de preço e volatilidade implícita. |
| **Net Charm (\$B)** | $(\sum -\frac{\partial \Delta_i}{\partial t} \cdot \text{OI}_i \cdot M \cdot S)$ | Pressão mecânica de *delta-decay* gerada pela passagem do tempo até o vencimento. |
| **Call / Put Wall** | Strikes de máxima concentração de GEX positivo e negativo | Níveis institucionais de resistência (teto magnético) e suporte estrutural. |

## 3. Validação Empírica: US500 & VIX (Tickmill) vs. Exposições SPY (2026)

O estudo empírico (`N = 203` pregões úteis entre Dezembro/2025 e Dezembro/2026) cruza as séries diárias de execução (**US500** e **VIX**, exportadas do MetaTrader 5 / Tickmill) com as exposições calculadas a partir do OPRA:

![Painel Empírico Multi-Eixos](images/databento_empirical_panel.jpeg)

### Principais Evidências Observadas:
1. **Aderência de Volatilidade Implícita (`r = 0.90`):** A curva **SPY ATM IV (%)** reconstruída via inversão vetorial de Black-Scholes acompanha com alta fidelidade o **VIX** oficial ao longo de todos os regimes de 2026.
2. **Regimes de Gamma e Comportamento do Índice:**
   - **Jan–Abr/2026 (Expansão de Volatilidade):** Com o *Adjusted Net GEX* em terreno negativo (até `-7.6B`) e o índice operando abaixo do *Gamma Flip*, o US500 corrigiu até ~`6.350` enquanto o VIX atingiu `27.8`.
   - **Mai–Out/2026 (Amortecimento Institucional):** A virada sustentada para *Gamma Positivo* (até `+16.2B`) manteve o índice acima da linha de *Gamma Flip* e comprimiu o VIX para a faixa de `17–19` durante o rali até ~`7.840`.
   - **Nov–Dez/2026 (Descompressão de Fluxos):** Quedas acentuadas no *Net DEX* (`-81.5B`) e *Net VEX* (`-138M`) precederam a realização para ~`6.950` e o repique do VIX para `24.6`.

## 4. Estrutura do Projeto

```text
projeto_databento_greeks/
├── data/
│   ├── spy_greeks_history.csv         # Série histórica consolidada (13 métricas diárias)
│   ├── US500_Daily_*.csv              # Série histórica diária US500 (MetaTrader 5 / Tickmill)
│   └── VIX_Daily_*.csv                # Série histórica diária VIX (MetaTrader 5 / Tickmill)
├── images/
│   └── databento_empirical_panel.jpeg # Painel visual comparativo de 5 eixos
├── src/
│   ├── engine.graficos.ipynb          # Geração local de gráficos e painéis comparativos
│   └── build_databento_greeks.py      # Pipeline ETL + cálculo vetorial de gregas
├── requirements.txt                   # Dependências Python do pipeline
└── README.md                         -> Você está aqui!
```

## 5. Automação Diária (GitHub Actions)

O workflow `.github/workflows/update_databento_greeks.yml` executa automaticamente de **segunda a sexta-feira às 22:30 UTC** (após o fechamento de Nova York e consolidação do `open_interest` pela OCC):

1. Consulta a última data consolidada no dataset `OPRA.PILLAR`.
2. Valida o custo estimado antes do download (`MAX_COST_USD`) e extrai apenas os pregões ainda ausentes no CSV.
3. Recalcula o *Adjusted Net GEX* (janela móvel de 60 pregões) e o *Zero-Gamma* dinâmico (`gamma_flip_adj`).
4. Gera backup como *Artifact* e realiza o *commit* incremental em `data/spy_greeks_history.csv`.

### Execução Local
```bash
pip install -r projeto_databento_greeks/requirements.txt
export DATABENTO_API_KEY="sua_chave_databento"
export DAYS_BACK="1"
python projeto_databento_greeks/src/build_databento_greeks.py
```

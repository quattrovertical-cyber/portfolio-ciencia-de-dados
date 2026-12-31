# Manual Completo — Gold Term Structure Panel (v5.00)
**Arquitetura Institucional: COMEX Futures (`GC1..GC6`) + Spot Sync + Cboe `GVZ` + US T-Bill (`^IRX`) + `VRP`**

<br>

## Índice

1. [Fundamentos Econômicos e Institucionais do Ouro](#1-fundamentos-econômicos-e-institucionais-do-ouro)
   - [A Equação de Preço Futuro do Ouro](#11-a-equação-de-preço-futuro-do-ouro-cost-of-carry)
   - [Os Dois Estados Estruturais da Curva](#12-os-dois-estados-estruturais-da-curva)
   - [O Papel do GVZ](#13-o-papel-do-gvz-cboe-gold-etf-volatility-index)
2. [Arquitetura de Dados e Fórmulas Matemáticas Exatas](#2-arquitetura-de-dados-e-fórmulas-matemáticas-exatas)
   - [Sincronização de Latência](#21-sincronização-de-latência-spot-sync--15m-vs-cfd-live)
   - [Contango, Backwardation e Taxa Diária](#22-contango-backwardation-e-taxa-diária-ryd--roll-yield-daily)
   - [Carrego Anualizado e Gold Lease Rate](#23-carrego-anualizado-carry-anual-e-gold-lease-rate)
   - [Volatilidade Realizada e VRP](#24-volatilidade-realizada-rv20-e-volatility-risk-premium-vrp)
3. [Guia Visual — Como Ler Cada Painel da Tela](#3-guia-visual--como-ler-cada-painel-da-tela)
   - [Coluna Esquerda](#31-coluna-esquerda-70--curva-a-termo-e-memória-histórica)
   - [Coluna Central](#32-coluna-central-15--regime-gvz--curva)
   - [Coluna Direita](#33-coluna-direita-15--carrego-anual--vrp)
   - [Janela Flutuante Minimizável](#34-janela-flutuante-minimizável-golddlg5_-no-gráfico-principal)
4. [Playbook Operacional — Como Operar Usando o Painel no XAUUSD](#4-playbook-operacional--como-operar-usando-o-painel-no-xauusd)
   - [Matriz de Decisão Institucional](#41-matriz-de-decisão-institucional-cruzando-os-3-pilares)
   - [Os 4 Cenários Práticos no Intraday](#42-os-4-cenários-práticos-no-intraday-passo-a-passo)
   - [As 3 Armadilhas de Leitura](#43-as-3-armadilhas-de-leitura-que-você-deve-evitar)
   - [Checklist Rápido Pré-Trade](#44-checklist-rápido-pré-trade-30-segundos-antes-de-clicar)
5. [Guia de Instalação e Configuração no MetaTrader 5](#5-guia-de-instalação-e-configuração-no-metatrader-5)
   - [Passo 1 — Liberar as URLs de WebRequest](#51-passo-1--liberar-as-urls-de-webrequest-no-metatrader-5)
   - [Passo 2 — Salvar e Compilar os Arquivos](#52-passo-2--salvar-e-compilar-os-dois-arquivos-no-metaeditor)
   - [Passo 3 — Iniciar o Service](#53-passo-3--iniciar-o-service-goldterm_updater-em-segundo-plano)
   - [Passo 4 — Aplicar o Painel no Gráfico](#54-passo-4--aplicar-o-painel-no-gráfico-do-ouro-xauusd)
   - [Solução Rápida de Problemas](#55-solução-rápida-de-problemas-troubleshooting)
6. [Referências Técnicas e Leituras Recomendadas](#6-referências-técnicas-e-leituras-recomendadas)

<br>

## 1. Fundamentos Econômicos e Institucionais do Ouro

Diferente de ações (que pagam dividendos) ou títulos públicos (que pagam cupons), o ouro físico não gera fluxo de caixa. Por isso, o preço do ouro no mercado futuro (**COMEX / CME Group**) em relação ao preço à vista (**Spot `XAUUSD` / Londres OTC**) é governado por uma equação rigorosa de **não-arbitragem financeira e oferta física**.

### 1.1. A Equação de Preço Futuro do Ouro (*Cost-of-Carry*)
Teoricamente, o preço de um contrato futuro de ouro ($F$) com vencimento em $T$ anos é dado por:

$$F = S \cdot e^{(r + u - y) \cdot T}$$

Onde:
*   **$S$ (`Spot`):** Preço do ouro à vista para liquidação imediata.
*   **$r$ (`Risk-Free Rate` — coletado via `^IRX`):** Taxa livre de risco em dólares (US 13-Week Treasury Bill). Comprar ouro físico hoje exige imobilizar dólares que poderiam render juros no Tesouro Americano.
*   **$u$ (`Storage & Insurance`):** Custo de custódia em cofre (*vaulting*) e seguro do metal físico.
*   **$y$ (`Convenience Yield` / *Gold Lease Rate*):** O "rendimento de conveniência" ou taxa de empréstimo do ouro físico. Quando bancos centrais, refinarias ou *bullion banks* precisam desesperadamente do metal físico hoje, eles pagam um prêmio para tomar ouro emprestado, elevando $y$.

### 1.2. Os Dois Estados Estruturais da Curva
1.  **Contango Normal ($F > S$ e $GC_{n+1} > GC_n$):**
    *   Ocorre quando $r + u > y$.
    *   Cada vencimento futuro negocia mais caro que o anterior de forma linear e previsível, refletindo basicamente a taxa de juros americana mais o custo de armazenagem.
    *   **Significado:** Oferta física abundante; não há corrida por entrega imediata. É o estado padrão do ouro em ~90% do tempo.
2.  **Backwardation ($F < S$ ou $GC_1 > GC_2$):**
    *   Ocorre quando a demanda imediata pelo metal físico explode ($y > r + u$), fazendo o contrato curto negociar **acima** dos vencimentos mais longos.
    *   **Significado:** Escassez física aguda ou estresse de liquidez/entrega nos cofres da COMEX. Historicamente, o *backwardation* genuíno entre contratos futuros líquidos de ouro precede **movimentos explosivos de alta (Physical Squeeze)**.

### 1.3. O Papel do `GVZ` (Cboe Gold ETF Volatility Index)
*   O **`^GVZ`** mede a volatilidade implícita de 30 dias precificada nas opções do **GLD** (SPDR Gold Shares, o maior ETF lastreado em ouro físico do mundo).
*   Ele funciona como o **"VIX do Ouro"**:
    *   **`GVZ < 14.0`:** Complacência / baixa demanda por proteção (*hedge*). O mercado espera movimentos contidos.
    *   **`GVZ 14.0 – 20.0`:** Regime normal / atenção moderada. Precifica eventos macroeconômicos de rotina (CPI, Payroll, FOMC).
    *   **`GVZ > 20.0`:** Zona de estresse ou choque geopolítico/monetário. Grandes players estão comprando opções (*puts* e *calls*) agressivamente para proteção. Indica **alta amplitude direcional**, mas também alto risco de **rompimentos falsos (violinadas)** no intraday.

<br>

## 2. Arquitetura de Dados e Fórmulas Matemáticas Exatas

O sistema proposto para monitorar a curva a termo do ouro opera em duas camadas desacopladas dentro do MetaTrader 5:
1.  **Camada de Coleta (`GoldTerm_Updater.mq5` — Service):** Roda em segundo plano a cada `60s`, consulta os endpoints JSON públicos do Yahoo Finance (`^GVZ`, `^IRX` e os 6 contratos líquidos pares da COMEX `G, J, M, Q, V, Z` com `DTE >= 2`), sincroniza o Spot e grava `gold_term_live.csv` e `gold_term_history.csv` na pasta comum (`FILE_COMMON`).
2.  **Camada Visual (`GoldTermStructure_Panel_v5.mq5` — Indicador):** Lê os CSVs a cada `5s`, combina com a cotação em tempo real da sua corretora (`SYMBOL_BID` do `XAUUSD`) e calcula os indicadores de volatilidade realizada, carrego anualizado e prêmios de risco.

<br>
<div align="center">
<b>Figura 1 — Indicador MT5</b><br>
<img src="images/images_curva-ouro/XAUUSDH1.png" alt="Figura 1"><br>
<small><i><b>Legenda:</b> Painel que exibe a curva a termo do ouro, os indicadores de volatilidade realizada, carrego anualizado e prêmios de risco.</i></small>
</div>
<br>

### 2.1. Sincronização de Latência (`Spot Sync -15m` vs. `CFD Live`)
Os dados públicos dos futuros da COMEX (`GC1..GC6`) possuem um atraso regulatório padrão de **10 a 15 minutos**. Comparar um futuro atrasado em 15 minutos com o `XAUUSD` em tempo real geraria falsos sinais de *backwardation* toda vez que o ouro se movesse rapidamente.

*   **Solução do Sistema:** O Service busca o fechamento exato do candle de 1 minuto (`M1`) de **15 minutos atrás** (`iClose("XAUUSD", PERIOD_M1, 15)`), chamado de **`Spot Sync`**.
*   **Como interpretar a divergência entre eles:**
    *   `Spot Sync` (`DTE = 0`, linha laranja): Ancora a curva futura ao preço à vista do mesmo instante temporal em que os futuros `GC1..GC6` foram fotografados.
    *   `CFD Live` (linha horizontal verde tracejada): Mostra onde o `XAUUSD` está **agora**.
    *   $\Delta \text{Fluxo 15m} = \text{CFD Live} - \text{Spot Sync}$: Mede o impulso líquido acumulado nos últimos 15 minutos que a curva futura ainda vai absorver.

### 2.2. Contango, Backwardation e Taxa Diária (`RYD — Roll Yield Daily`)

#### O que é Contango e o que é Backwardation?
Quando você olha para os 6 contratos futuros do ouro (`GC1` até `GC6`), cada um vence em uma data futura diferente (daqui a 30, 90, 150, 300 dias):
*   **Contango (`GC2 > GC1` — Curva Inclinada para Cima):** Significa que o ouro para entrega no futuro está **mais caro** que o ouro para entrega hoje. Por quê? Porque se um banco precisa entregar ouro daqui a 6 meses, ele compra o ouro hoje, guarda no cofre, paga seguro e deixa de ganhar juros sobre o dinheiro parado *(custo de oportunidade)*. Esse custo financeiro é embutido no preço futuro.
    *   **Efeito frente ao Spot:** É o estado normal e saudável do ouro. Mostra que há metal físico suficiente disponível hoje e que a diferença entre futuros e Spot é apenas custo financeiro.
*   **Backwardation (`GC2 < GC1` ou `GC1 < Spot` — Curva Invertida para Baixo):** Significa que o mercado está aceitando pagar **mais caro pelo ouro imediato** do que pelo ouro daqui a meses.
    *   **Efeito frente ao Spot:** É um sinal de alerta máximo de **escassez física ou corrida por entrega**. Grandes players não querem esperar 60 dias — eles querem o metal agora. Historicamente, quando a curva futura inverte para *backwardation*, o Spot (`XAUUSD`) sofre forte pressão compradora (*short squeeze* físico), com movimentos de preço rápidos e de grande amplitude.

#### O que é a Taxa Diária (`RYD — Roll Yield Daily`)?
Fundos institucionais e ETFs que operam o ativo financeiro "Ouro futuro" não seguram os contratos até o vencimento, e fazem isso para evitar a entrega ou o recebimento de barras físicas. Nos contratos padrão de ouro da COMEX (`GC`), não há liquidação financeira — apenas liquidação física do metal. Por isso, antes de cada vencimento (que ocorre a cada dois meses nos contratos líquidos), esses participantes vendem o contrato curto (`GC1`) que está perto de vencer e compram o próximo futuro (`GC2`), operação conhecida como **rolagem (*roll*)**.

*   O **`RYD`** mede **quanto custa (em pontos e em % por dia útil) carregar ou rolar essa posição** entre o primeiro e o segundo vencimento (`GC1` e `GC2`).
*   **Por que importa:** Se o `RYD` positivo está alto e estável, quem está comprado no futuro paga um "aluguel diário" previsível; se o `RYD` começa a cair para zero ou fica negativo, significa que o aperto físico já chegou na ponta curta da curva (`GC1`), favorecendo compras no `XAUUSD`.

#### Fórmulas Técnicas (Contango e RYD)

**Spread em Pontos (`diff_pts`):**

$$\text{Diff}_1 = GC_1 - \text{Spot Sync}, \qquad \text{Diff}_i = GC_i - GC_{i-1} \quad (i \ge 2)$$

**Contango Percentual (`contango_pct`):**

$$\text{Contango}_1(\\%) = \left(\frac{GC_1}{\text{Spot Sync}} - 1\right) \times 100, \qquad \text{Contango}_i(\\%) = \left(\frac{GC_i}{GC_{i-1}} - 1\right) \times 100$$

**RYD (`GC2 - GC1` por dia útil):**

Converte os dias corridos entre `GC1` e `GC2` em dias úteis:

$$\text{Dias Úteis} = \text{round}\left((\text{DTE}_2 - \text{DTE}_1) \times \frac{5}{7}\right)$$

$$\text{RYD}_{\text{pts/d}} = \frac{GC_2 - GC_1}{\text{Dias Úteis}}, \qquad \text{RYD}_{\\%/\text{d}} = \frac{\left(\frac{GC_2}{GC_1} - 1\right) \times 100}{\text{Dias Úteis}}$$

<br>

### 2.3. Carrego Anualizado (`CARRY ANUAL`) e *Gold Lease Rate*

#### O que é o Carrego Anualizado Implícito?
Como cada contrato futuro tem um prazo diferente (30 dias, 120 dias, 300 dias), comparar `GC1` com `GC6` diretamente em pontos não diz se a curva está "cara" ou "barata" em termos de juros.
O **Carrego Anualizado** transforma a inclinação inteira da curva (`GC1` até `GC6`) em uma **taxa percentual ao ano (`% a.a.`)**, exatamente como se fosse um CDB ou um título do Tesouro Americano.

#### O que é o *Gold Lease Rate* (Taxa de Empréstimo do Ouro)?
Pouca gente fora das mesas institucionais sabe disso, mas **bancos centrais e *bullion banks* emprestam ouro físico entre si** mediante o pagamento de uma taxa de juros chamada **Gold Lease Rate**.
*   Em um mercado perfeitamente equilibrado, o **Carrego Anualizado** do ouro futuro deveria ser igual à **taxa de juros americana (`^IRX` — US 13-Week T-Bill)**.
*   A diferença entre a taxa americana e o carrego implícito do ouro revela exatamente quanto o mercado está cobrando para emprestar ouro físico hoje (**Lease Rate**):
    *   **`Lease Rate` Negativo ou Próximo de Zero (`Carry >= Taxa EUA`):** Existe excesso de barras de ouro paradas nos cofres. Os bancos praticamente não cobram nada para emprestar metal. **Efeito no Spot:** Sem pressão física de compra; o ouro tende a respeitar resistências e operar em retorno à média.
    *   **`Lease Rate` Positivo e Subindo (`Carry < Taxa EUA`):** Mesmo antes de a curva inverter para *backwardation*, a curva vai ficando "achatada". Isso acontece porque bancos centrais ou grandes compradores estão tomando ouro físico emprestado e pagando prêmio por ele. **Efeito no Spot:** É o **sinal antecedente mais limpo de acumulação institucional**, indicando que uma pernada de alta no `XAUUSD` está sendo gestada nos bastidores.

#### Fórmulas Técnicas (Carrego Anualizado e Lease Rate)
$$\text{Carry Anualizado}(\\%) = \left(\frac{GC_6 - GC_1}{GC_1}\right) \times \left(\frac{365}{\text{DTE}_6 - \text{DTE}_1}\right) \times 100$$

$$\text{Lease Rate}(\\%) = r_{\text{EUA}}(\text{\textasciicircum IRX}) - \text{Carry Anualizado}(\\%)$$

<br>

> **ATENÇÃO — Gold Lease Rate:** O Gold Lease Rate real é uma taxa associada ao empréstimo, depósito ou swap de ouro físico por prazo definido. O valor exibido pelo painel é um `Lease Implícito`, calculado como `^IRX − Carry Anualizado`; ele é um residual derivado da curva e não uma cotação direta de lease OTC.

### 2.4. Volatilidade Realizada (`RV20`) e *Volatility Risk Premium* (`VRP`)

#### O que é Volatilidade Realizada (`RV20`) vs. Volatilidade Implícita (`GVZ`)?
*   **Volatilidade Implícita (`GVZ`):** É a expectativa de turbulência **para os próximos 30 dias** que o mercado de opções está cobrando agora. É o "preço do seguro" contra movimentos bruscos no ouro.
*   **Volatilidade Realizada (`RV20`):** É o quanto o `XAUUSD` **realmente oscilou na prática** nos últimos 20 pregões diários (calculada no próprio MetaTrader 5). É o "sinistro real" que aconteceu no gráfico.

#### O que é o *Volatility Risk Premium* (`VRP`) e como ele afeta o `XAUUSD`?
O painel compara a volatilidade implícita (`GVZ`) com a volatilidade realizada de duas formas. Os saldos são expressos em pontos percentuais.

*   **`VRP_PRX = GVZ − RV20(XAUUSD)`** acompanha o ouro no gráfico da corretora e responde às oscilações do `XAUUSD` durante o pregão.
*   **`VRP_GLD = GVZ − RV30(GLD)`** compara o `GVZ` com a volatilidade realizada nos últimos 30 pregões do `GLD`, o mesmo ETF cujas opções dão origem ao índice.

Nas interpretações operacionais deste artigo, **`VRP`** sem sufixo corresponde ao **`VRP_PRX`**, como aparece no painel. O `VRP_GLD` oferece uma leitura complementar.

*   **`VRP > 0` (`GVZ > RV20` — Opções Caras / Prêmio Positivo):**
    *   **O que significa:** O mercado está pagando caro por proteção (ex: antes de uma notícia ou após um susto), mas o preço do `XAUUSD` na prática está oscilando menos do que as opções embutem.
    *   **Efeito mecânico no preço (*Dealer Long Gamma*):** Grandes bancos que venderam essas opções caras fazem *hedge* dinâmico vendendo nas altas e comprando nas quedas para travar seu lucro. Esse fluxo institucional **amortece o mercado**, faz o preço respeitar suportes/resistências e favorece operações de **retorno à média (*mean reversion*)**.
*   **`VRP < 0` (`GVZ < RV20` — Opções Baratas / Prêmio Negativo):**
    *   **O que significa:** O ouro começou a se mover violenta e rapidamente, superando a volatilidade que os vendedores de opções tinham precificado.
    *   **Efeito mecânico no preço (*Dealer Short Gamma*):** Os *market makers* de opções ficam descobertos (*short gamma*). Para não quebrarem com o movimento, eles são obrigados a **comprar `XAUUSD` enquanto ele sobe** e **vender `XAUUSD` enquanto ele cai**. Esse fluxo mecânico **realimenta a tendência e acelera rompimentos**.

#### Fórmulas Técnicas (`RV20`, `RV30` e `VRP`)

Para o `XAUUSD`, usamos 21 fechamentos para calcular 20 retornos diários ($n = 20$). Para o `GLD`, usamos 31 fechamentos para calcular 30 retornos ($n = 30$).

$$R_t = \ln\left(\frac{C_t}{C_{t-1}}\right), \qquad \sigma_{\text{diária}} = \sqrt{\frac{1}{n-1} \sum_{t=1}^{n} (R_t - \bar{R})^2}$$

$$\text{RV}_{n}(\\%) = \sigma_{\text{diária}} \times \sqrt{252} \times 100$$

<br>

> **ATENÇÃO — snapshots intraday de `RV20`/`VRP_PRX` e `RV30`/`VRP_GLD`** — As duas leituras refletem os dados disponíveis no momento da consulta. O candle diário pode estar em formação e seu retorno parcial pode entrar no cálculo. Os valores podem mudar até o fechamento do pregão.

## 3. Guia Visual — Como Ler Cada Painel da Tela

A interface do **`GoldTermStructure_Panel_v5`** divide a subjanela em **3 colunas verticais (`70%` | `15%` | `15%`)**, complementadas pela **Janela Flutuante Minimizável** no gráfico principal do `XAUUSD`.

### 3.1. Coluna Esquerda (`70%`) — Curva a Termo e Memória Histórica

#### A. Cabeçalho Superior
*   **Título (`GOLD TERM STRUCTURE (HH:MM GMT) | Spot(-15m): XXXX | GVZ: XX.XX (+X.XX) | XAUUSD: XXXX`):**
    *   **Horário GMT:** Mostra a última atualização gravada pelo Service (`GoldTerm_Updater`).
    *   **`Spot(-15m)`:** Preço do `XAUUSD` exatamente 15 minutos atrás, sincronizado com o atraso regulatório da COMEX.
    *   **`GVZ: 27.74 (-1.41)`:** Nível atual da volatilidade implícita e sua variação em pontos em relação ao fechamento anterior (`gvzPrev`). Se o `GVZ` está caindo forte no dia (`-1.41`), o prêmio de risco está sendo desmontado.
*   **Legenda à Direita (`■ GC1..GC6` | `■ Spot Sync` | `■ CFD Live`):** Identifica as três séries plotadas no Quadro 1 (as cores são personalizáveis na aba *Cores* do indicador no MT5).

#### B. Quadro 1 (Topo Esquerdo — `70% x 50%`): Fotografia Atual da Curva
*   **Eixo Horizontal (`0d` a `360d`):** Dias corridos até o vencimento (*DTE — Days to Expiration*) de cada contrato futuro líquido par da COMEX (`G` Fev, `J` Abr, `M` Jun, `Q` Ago, `V` Out, `Z` Dez).
*   **Ponto Laranja (`SPOT: XXXX.X` em `DTE = 0`):** Ancora o preço à vista sincronizado ao primeiro contrato futuro (`GC1`).
*   **Curva Azul (`GC1..GC6`):** Mostra a estrutura a termo completa dos próximos ~11 meses.
    *   **Curva subindo da esquerda para a direita:** Estrutura em **Contango** (normal). Quanto mais íngreme a subida, maior o custo financeiro/juros embutido.
    *   **Curva inclinando para baixo ou "quebrando" na ponta curta:** Sinal de aperto físico ou choque imediato.
*   **Linha Horizontal Verde Tracejada (`LIVE XXXX.XX`):** Cotação do `XAUUSD` em tempo real na sua corretora.
    *   **Como ler o cruzamento visual:** Compare imediatamente a altura da linha verde `LIVE` com a altura do ponto laranja `SPOT`:
        *   **`LIVE` acima de `SPOT`:** Fluxo comprador nos últimos 15 minutos.
        *   **`LIVE` abaixo de `SPOT`:** Fluxo vendedor / realização nos últimos 15 minutos.

#### C. Quadro 2 (Base Esquerda — `70% x 50%`): Histórico Comparativo (5 Pregões)
Plota a curva de **Hoje (`*`)** sobreposta aos **4 pregões anteriores (`D-1` a `D-4`)**:
*   **Deslocamento Paralelo (todas as curvas sobem ou descem juntas mantendo o mesmo espaçamento):** O movimento do ouro é puramente direcional/macro (ex: variação do Dólar ou Treasuries), sem mudança na estrutura física.
*   **Achatamento ou Inclinação Relativa (a ponta curta sobe mais rápido que a ponta longa, encostando nas curvas de cima):** Aperto físico real acontecendo na COMEX — sinal de alta convicção para compras no `XAUUSD`.

### 3.2. Coluna Central (`15%`) — `REGIME GVZ & CURVA`

#### A. Gráfico Normalizado (`0.00` a `2.00`)
*   **Linha Tracejada Central (`1.00`):** Divisor de regime.
    *   **Zona Azul (Abaixo de `1.00`):** Ambiente de calma / contango normal.
    *   **Zona Vermelha (Acima de `1.00`):** Ambiente de estresse de volatilidade ou *backwardation*.
*   **Marcador 1 (`GVZ`):** Normalizado por `GVZ / 20.0`. Quando o ponto cruza para cima da linha `1.00`, significa que o `GVZ` ultrapassou `20.0` (zona de estresse).
*   **Marcador 2 (`GC1/GC2`):** Razão direta entre o primeiro e o segundo contrato futuro (`GC1 / GC2`).
    *   Abaixo de `1.000` (ex: `0.987`): `GC1 < GC2` (**Contango**).
    *   Acima de `1.000` (ex: `1.004`): `GC1 > GC2` (**Backwardation**).

#### B. Zonas de Leitura Operacional (Pilares 1 e 2)
*   **`PILAR 1 - GVZ`:** Classifica automaticamente o nível de medo do mercado em 3 faixas (`< 14` Calma em verde, `14–20` Atenção em dourado, `> 20` Estresse/Evento em coral).
*   **`PILAR 2 - CURVA (GC2 - GC1)`:** Mede o spread em pontos entre os dois primeiros vencimentos (`> +1.00 pt` Contango Normal em verde, `0.00 a +1.00 pt` Contango Achatado em dourado, `< 0.00 pt` **Backwardation** em vermelho).

### 3.3. Coluna Direita (`15%`) — `CARREGO ANUAL & VRP`

#### A. Gráfico Normalizado Espelhado (`0.00` a `2.00`)
*   **Linha Tracejada Central (`1.00`):** Indica paridade. Para o `CARRY`, o carrego iguala a taxa americana (`^IRX`). Para cada marcador de volatilidade, o `GVZ` iguala a volatilidade realizada do respectivo ativo.
    *   **Zona Azul (Acima de `1.00`):** Carrego abundante e/ou opções caras (*VRP > 0* — favorece retorno à média).
    *   **Zona Vermelha (Abaixo de `1.00`):** Carrego comprimido por demanda física e/ou opções baratas (*VRP < 0* — favorece rompimentos direcionais).
*   **Marcador 1 (`CARRY`):** Plotado em `Carry Anualizado / Taxa EUA (^IRX)`.
*   **Marcador 2 (`VRP`, correspondente ao `VRP_PRX`):** A altura do ponto indica `GVZ / RV20(XAUUSD)`. O número mostra a diferença `GVZ − RV20(XAUUSD)`.
*   **Marcador 3 (`VRP_GLD`):** A altura do ponto indica `GVZ / RV30(GLD)`. O número mostra a diferença `GVZ − RV30(GLD)`.

#### B. Bloco `LEITURA CARRY & VRP`
*   **Bloco Superior (`CARRY ANUAL`):** Exibe a taxa anualizada da curva, a taxa livre de risco americana (`EUA: X.XX%`) e a taxa implícita de empréstimo do metal (`Lease: X.XX%`), traduzindo automaticamente se há excesso de oferta física, paridade de juros, compressão silenciosa ou *backwardation* anualizado.
*   **Bloco Intermediário (`VRP`):** Exibe `VRP: +X.XX (GVZ vs RV20)` e apresenta a diretriz operacional imediata: se o ambiente favorece **retorno à média e defesa de suportes/resistências (`VRP > 0`)** ou **aceleração de rompimentos por *short gamma* (`VRP < 0`)**.
*   **Bloco Inferior (`VRP_GLD`):** Se o saldo for positivo, as opções do `GLD` embutem mais volatilidade do que o ETF apresentou nos últimos 30 pregões. Se for negativo, o ETF oscilou mais do que as opções precificam hoje. Como os ativos e as janelas de cálculo diferem, os dois marcadores podem ter sinais opostos.

### 3.4. Janela Flutuante Minimizável (`GoldDlg5_`) no Gráfico Principal
Permite acompanhar todos os números exatos sem precisar olhar para a subjanela (pode ser arrastada pelo cabeçalho ou minimizada no botão `-`/`+`):
*   **Linhas 1 a 6 (`GC1..GC6`):** Mostra o código do contrato (ex: `GCZ26`), dias para vencer (`(44d)`), variação percentual e em pontos contra o degrau anterior e o status (`CONTANGO` em verde ou `BACKWARDATION` em vermelho).
*   **Linha 7 (`CURVA TOTAL`):** Spread acumulado de ponta a ponta (`GC6 vs GC1`).
*   **Linha 8 (`XAUUSD Live vs GC1 / GC2`):** Distância em tempo real entre o preço da sua tela e os dois primeiros vencimentos da COMEX.
*   **Linha 9 (`RYD`):** Custo/rendimento diário de rolagem em `%/dia` e `pts/dia`.
*   **Linha 10 (`CARRY ANUAL`):** Taxa anualizada da curva comparada em tempo real aos juros americanos (`^IRX`) e à taxa de empréstimo físico (`Lease`).

<br>

> **AVISO:** As leituras apresentadas neste artigo são interpretações heurísticas de condições observadas no mercado. Elas não estabelecem relações causais, não garantem resultados e não constituem recomendação financeira.

## 4. Playbook Operacional — Como Operar Usando o Painel no `XAUUSD`

Este painel **não é um indicador de cruzamento de médias que dá sinal cego de compra ou venda**. Ele é um **mapa de regime institucional**: ele responde **qual tipo de estratégia tem vantagem estatística agora** (operar retorno à média nos extremos ou operar rompimentos a favor da tendência) e **se existe força física real sustentando um movimento de alta**.

### 4.1. Matriz de Decisão Institucional (Cruzando os 3 Pilares)

Antes de abrir qualquer operação no `XAUUSD`, cruze as leituras das duas colunas laterais (`REGIME GVZ & CURVA` + `CARREGO ANUAL & VRP`):

| Regime da Curva (`GC1..GC6` & `Carry`) | Regime de Volatilidade (`GVZ` & `VRP`) | Comportamento Esperado do `XAUUSD` | Estratégia Operacional Recomendada |
| :--- | :--- | :--- | :--- |
| **Contango Normal** (`GC2 > GC1`) + **Carrego Abundante** (`Carry >= Taxa EUA`) | **`VRP > 0`** (`GVZ > RV20`) + `GVZ` estável ou caindo | Mercado travado em faixas (*ranges*); movimentos esticados perdem força e voltam para a média. | **Retorno à Média (*Mean Reversion*):** Vender resistências e comprar suportes claros com alvos curtos/médios. |
| **Contango Normal** (`GC2 > GC1`) + **Paridade de Juros** | **`VRP < 0`** (`GVZ < RV20`) ou `GVZ` subindo rápido | Rompimentos ganham velocidade (*dealers* em *short gamma* precisam correr atrás do preço). | **Seguidor de Tendência / Rompimento (*Breakout*):** Operar a favor do rompimento de máxima/mínima do dia. |
| **Compressão de Carrego** (`Carry < Taxa EUA - 0.50%`, `Lease > 0.50%`) | Qualquer `VRP` (especialmente com `GVZ` subindo) | Acumulação silenciosa de ouro físico por grandes players antes da notícia estourar. | **Viés Comprador Assimétrico:** Evitar vendas descobertas; priorizar compras em recuos (*pullbacks*). |
| **Backwardation** (`GC1 > GC2` ou `Carry <= 0%`) | **`GVZ > 20`** + **`VRP < 0`** | **Choque Físico / Pânico (*Physical Squeeze*):** Corrida por entrega imediata na COMEX. | **Compra Direcional Forte:** Nunca tentar adivinhar topo; conduzir posição comprada com *trailing stop*. |

### 4.2. Os 4 Cenários Práticos no Intraday (Passo a Passo)

#### Cenário 1: O Dia de "Estica e Puxa" (*Mean Reversion* Clássico)
*   **O que você vê no painel:**
    *   Coluna Direita mostra **`VRP > 0`** (ex: `VRP: +2.80`) e **`CARRY ANUAL >= Taxa EUA`** (ex: `+5.08%/a` vs `4.33%`).
    *   Cabeçalho mostra **`GVZ` caindo no dia** (ex: `GVZ: 27.74 (-1.41)`).
    *   Quadro 1 mostra a linha verde **`LIVE` voltando para baixo do ponto laranja `SPOT(-15m)`** após um puxão rápido.
*   **Por que isso acontece:** O mercado de opções cobrou caro pelo medo, mas o movimento real (`RV20`) não acompanhou e não existe falta de ouro físico na COMEX. Os *market makers* vendem as altas e compram as baixas para capturar o prêmio das opções.
*   **Como operar:** Aguarde o `XAUUSD` testar uma resistência ou suporte relevante do dia, confirme a perda de momento no gráfico de preço (ex: rejeição em M5/M15) e opere o retorno em direção à VWAP ou abertura do dia.

#### Cenário 2: O Rompimento Acelerado (*Short Gamma Breakout*)
*   **O que você vê no painel:**
    *   Coluna Direita mostra **`VRP < 0`** (ex: `VRP: -1.35`, onde `RV20` ultrapassou o `GVZ`).
    *   Quadro 1 mostra a linha verde **`LIVE` disparando acima do ponto laranja `SPOT(-15m)`** com distância crescente.
    *   Cabeçalho mostra **`GVZ` subindo no dia** (`+0.80` ou mais).
*   **Por que isso acontece:** Os vendedores de opções foram pegos de surpresa pela velocidade do `XAUUSD`. Para se protegerem (*delta hedging*), os bancos são obrigados a comprar mais ouro enquanto ele sobe, alimentando o movimento.
*   **Como operar:** **Não venda contra o movimento achando que "já subiu demais".** Opere rompimentos de consolidação a favor da direção do `LIVE` vs `Spot(-15m)`.

#### Cenário 3: O Aperto Físico Silencioso (*Pre-Rally Institutional*)
*   **O que você vê no painel:**
    *   A curva `GC1..GC6` ainda parece normal (verde na janela flutuante), **mas** na Coluna Direita você nota que o **`CARRY ANUAL` caiu para `2.10%/a`** enquanto a **taxa americana (`EUA`) está em `4.33%`** (gerando um **`Lease Rate` positivo de `+2.23%`**).
    *   No Quadro 2 (*Histórico Comparativo*), a curva de Hoje (`*`) está mais "deitada" (menos inclinada) do que nos pregões anteriores (`D-1` a `D-4`).
*   **Por que isso acontece:** Bancos centrais e *bullion banks* estão tomando ouro físico emprestado e pagando prêmio para ter posse imediata do metal, absorvendo a oferta da COMEX antes de o preço à vista explodir.
*   **Como operar:** Prepare operações de *swing* ou *day trade* exclusivamente na ponta compradora. Qualquer correção técnica em suportes diários torna-se ponto de entrada de alta probabilidade.

#### Cenário 4: A Violinada Pós-Notícia (`GVZ > 20` + Exaustão)
*   **O que você vê no painel:**
    *   Coluna Central acusa **`PILAR 1 - GVZ (>20.0): Zona de Estresse / Evento`**.
    *   Sai um dado macro (CPI, Payroll, FOMC) e o `XAUUSD` dá uma vela gigante de `$30-$50`, mas o **`VRP` permanece positivo (`GVZ > RV20`)** e o **`Carry Anual` não muda**.
*   **Por que isso acontece:** Um choque de notícia desloca o preço momentaneamente, mas se a estrutura física (`Carry`) e o `VRP` não confirmarem fuga para *backwardation*, o pico costuma ser devolvido nas horas seguintes.
*   **Como operar:** Reduza o tamanho do lote pela metade (devido ao `GVZ > 20`) e espere 15 a 30 minutos para observar se `LIVE` se sustenta acima de `Spot(-15m)` ou se começa a devolver o movimento.

### 4.3. As 3 Armadilhas de Leitura que Você Deve Evitar

1.  **Confundir atraso do Yahoo (`GC1 vs Spot`) com Backwardation Real:**
    *   **Sintoma:** Apenas a primeira linha da janela flutuante (`GCZ26 vs Spot`) fica vermelha (`BACKWARDATION`), enquanto todas as outras linhas (`GCG27`, `GCJ27`, `GCM27`, `GCQ27`, `GCV27`) continuam verdes (`CONTANGO`) e o `GC1/GC2` está abaixo de `1.000`.
    *   **Realidade:** Isso **não é backwardation estrutural**. Significa apenas que o `XAUUSD` deu um salto rápido nos últimos minutos que os futuros atrasados do Yahoo ainda não refletiram. Só considere *backwardation* real quando **`GC1 > GC2` (`GC1/GC2 > 1.000`)**.
2.  **Operar contra a tendência com `VRP < 0`:**
    *   Quando `VRP` está negativo, suportes e resistências tradicionais são rompidos com facilidade. Nunca tente "pegar faca caindo" ou vender topo quando `GVZ < RV20`.
3.  **Ignorar o tamanho do lote quando `GVZ > 22`:**
    *   Com `GVZ` acima de `22`, a oscilação diária esperada do ouro é muito maior que a média histórica. Se você mantiver o mesmo lote de quando o `GVZ` estava em `13`, seu stop técnico será atingido pelo ruído normal do mercado. Ajuste sua mão inversamente ao `GVZ`.

### 4.4. Checklist Rápido Pré-Trade (30 Segundos Antes de Clicar)

1.  **O Service está atualizado?** Confira o horário `(HH:MM GMT)` no topo esquerdo (deve estar dentro dos últimos 1–2 minutos).
2.  **Qual é o regime de volatilidade?** Olhe o `VRP` na coluna direita:
    *   `VRP > 0` $\rightarrow$ Priorize **retorno à média** (extremos).
    *   `VRP < 0` $\rightarrow$ Priorize **rompimentos / tendência**.
3.  **Qual é o estado físico da COMEX?** Olhe o `CARRY ANUAL` e o `Lease Rate`:
    *   `Carry >= Taxa EUA` (`Lease <= 0`) $\rightarrow$ Mercado equilibrado / sem aperto físico.
    *   `Carry << Taxa EUA` (`Lease >> 0`) ou `GC1 > GC2` $\rightarrow$ Aperto físico / viés fortemente comprador.
4.  **O fluxo imediato (últimos 15m) confirma?** Compare a linha verde `LIVE` com o ponto laranja `Spot(-15m)` no Quadro 1.

<br>

## 5. Guia de Instalação e Configuração no MetaTrader 5

Os indicadores e o *updater* para Metatrader5 estão disponíveis para download no meu repositório [*Forge*](https://forge.mql5.io/matheusbanos/mql5/src/branch/main/gold_term_structure) no formato *ex5*. Caso queira ter acesso ao código, entre em contato comigo!

Para que o painel funcione corretamente em qualquer terminal MetaTrader 5 (inclusive em uma nova instalação ou VPS), siga exatamente os **4 passos** abaixo.

### 5.1. Passo 1 — Liberar as URLs de WebRequest no MetaTrader 5
O Service (`GoldTerm_Updater`) precisa de permissão explícita do terminal para consultar os dados da COMEX (`GC1..GC6`), volatilidade (`^GVZ`) e taxa americana (`^IRX`).

1. No MetaTrader 5, acesse o menu superior: **`Ferramentas` → `Opções`** (ou pressione **`Ctrl + O`**).
2. Clique na aba **`Experts`** (ou *Expert Advisors*).
3. Marque a caixa **`Permitir WebRequest para as seguintes URLs:`**.
4. Clique em **`Adicionar nova URL`** e insira exatamente estes dois endereços (um em cada linha):
   * `https://query1.finance.yahoo.com`
   * `https://query2.finance.yahoo.com`

5. Clique em **`OK`** para salvar.

> **Importante:** Não inclua barras extras no final nem caminhos parciais; os domínios-raiz `query1` e `query2` autorizam automaticamente todas as rotas `/v8/finance/chart/...` usadas pelo coletor.

### 5.2. Passo 2 — Salvar e Compilar os Dois Arquivos no MetaEditor
Abra o **MetaEditor** pressionando **`F4`** dentro do MetaTrader 5:

1. **Arquivo 1 — O Coletor (Service):**
   * Salve o código do coletor em: `MQL5\Services\GoldTerm_Updater.mq5`
   * Pressione **`F7`** para compilar e confirme **`0 errors, 0 warnings`** na aba *Erros*.
2. **Arquivo 2 — O Painel Visual (Indicador):**
   * Salve o código do painel em: `MQL5\Indicators\GoldTermStructure_Panel_v5.mq5`
   * Pressione **`F7`** para compilar e confirme **`0 errors, 0 warnings`**.

### 5.3. Passo 3 — Iniciar o Service (`GoldTerm_Updater`) em Segundo Plano
Diferente de um indicador ou robô, um **Service** roda continuamente no terminal sem precisar ficar preso a um gráfico específico:

1. Volte ao MetaTrader 5 e abra a janela **`Navegador`** (**`Ctrl + N`**).
2. Expanda a pasta **`Serviços`** (*Services*), localize **`GoldTerm_Updater`**, clique com o botão direito sobre ele e selecione **`Iniciar`** (ou *Start*).
3. Abra a aba **`Experts`** na janela *Caixa de Ferramentas* (**`Ctrl + T`**) e confirme a mensagem de sucesso (exemplo):
   ```text
   [GoldTerm] Servico iniciado. Atualizando a cada 60s...
   [GoldTerm] OK! SpotSync=3593.17 | GVZ=27.97 | IRX=4.33% | GC1=GCZ26 (3579.80) | GC2=GCG27 (3613.20)
   ```

> **Dica de Operação Contínua:** Uma vez iniciado, o MetaTrader 5 memoriza o estado do Service e o reinicia automaticamente sempre que você abrir o terminal novamente.

### 5.4. Passo 4 — Aplicar o Painel no Gráfico do Ouro (`XAUUSD`)
1. Abra o gráfico do **`XAUUSD`** (ou do símbolo equivalente de Ouro Spot da sua corretora) em qualquer tempo gráfico (`M5`, `M15`, `H1`, `D1`).
   * *Nota:* Se o símbolo do ouro na sua corretora tiver sufixo (ex: `XAUUSD.m` ou `GOLD`), ajuste o parâmetro **`InpSpotSymbol`** nas propriedades do `GoldTerm_Updater` para o nome exato do ativo na sua corretora.
2. No **`Navegador`** (**`Ctrl + N`**), expanda **`Indicadores`**, arraste **`GoldTermStructure_Panel_v5`** para dentro do gráfico e clique em **`OK`**.
3. **Personalização Visual:**
   * Na aba **`Cores`** do indicador, você pode alterar a espessura, o estilo e a cor das 8 curvas (`GC Atual`, `Spot Sync`, `CFD Live` e os 5 dias históricos) a qualquer momento.
   * Na aba **`Parâmetros de Entrada`**, você pode ajustar a altura do painel (`InpPanelHeight = 500`) ou iniciar a janela flutuante recolhida (`InpStartMinimized = true`). As larguras padrão são `InpLeftPanelRatio = 0.70` (esquerda), `InpCenterPanelRatio = 0.15` (centro) e `InpRightPanelRatio = 0.15` (direita). Ao ajustá-las, mantenha a soma em `1.00` (100%).

### 5.5. Solução Rápida de Problemas (*Troubleshooting*)

| Sintoma na Tela | Causa Provável | Como Resolver |
| :--- | :--- | :--- |
| Mensagem amarela: *"Aguardando dados do servico GoldTerm_Updater..."* | O Service ainda não foi iniciado ou está bloqueado pelo `WebRequest`. | Verifique a aba `Experts` (`Ctrl+T`). Se aparecer `Erro 4060` ou `4014`, revise as duas URLs do Passo 1 e reinicie o Service. |
| Alerta vermelho `ATENCAO: dados em fallback - ultimo snapshot valido` | O Service não conseguiu atualizar a curva e preservou o último snapshot válido. | Verifique as permissões de `WebRequest`, a disponibilidade do Yahoo Finance e o ticker do contrato. O alerta desaparece após uma nova coleta válida. |
| `VRP` aparecendo como `0.00` na primeira abertura | Histórico diário (`D1`) do `XAUUSD` ainda não foi baixado pelo terminal. | Abra rapidamente um gráfico `D1` do `XAUUSD` para o MT5 carregar os últimos 21 candles diários; na atualização seguinte (`5s`), o `RV20` e o `VRP` aparecem automaticamente. |
| `Spot(-15m)` igual a `0` ou descolado da corretora | O nome do símbolo do ouro na corretora difere de `"XAUUSD"`. | Clique com o botão direito em `GoldTerm_Updater` $\rightarrow$ *Propriedades* $\rightarrow$ altere `InpSpotSymbol` para o ticker exato da corretora (ex: `GOLD` ou `XAUUSD.pro`). |
| Janela flutuante (`GoldDlg5_`) fora de posição após redimensionar o monitor | Coordenada salva antes da mudança de resolução. | Dê um duplo clique no painel para abrir os parâmetros e clique em `OK` (ou recompile) para reposicionar na margem padrão. |

<br>

## 6. Referências Técnicas e Leituras Recomendadas

### Estrutura a Termo e Mercado Futuro (COMEX)

1. **CME Group Institute.** [*What is Contango and Backwardation*](https://www.cmegroup.com/education/courses/introduction-to-ferrous-metals/what-is-contango-and-backwardation) — Guia educacional sobre a formação da curva a termo, custos de armazenagem/financiamento e inversão para *backwardation*.
2. **CME Group.** [*Gold Futures (GC) Contract Specifications*](https://www.cmegroup.com/markets/metals/precious/gold/specs) — Especificações técnicas dos contratos futuros de ouro da COMEX, regras de liquidação física e calendário de vencimentos.
3. **CME Group.** [*A Golden Opportunity: Revisiting Gold Futures and Options*](https://www.cmegroup.com/articles/files/2023/a-golden-opportunity-revisiting-gold-futures-and-options-webinar-slides.pdf) — Material técnico sobre a mecânica de entrega física (*warrants*) e convergência entre *Spot* e futuros.

### Cost-of-Carry e Gold Lease Rate

4. **World Gold Council.** [*Gold Deposit Rates: Guidance Paper*](https://www.gold.org/goldhub/research/gold-deposit-rates-guidance-paper) — Estudo sobre a relação entre *convenience yield*, *Gold Lease Rates* e o achatamento/inversão da curva a termo do ouro.
5. **LBMA (London Bullion Market Association).** [*The OTC Guide: Lending and Borrowing Metal*](https://www.lbma.org.uk/publications/the-otc-guide/lending-and-borrowing-metal) — Guia institucional sobre empréstimo de ouro físico entre *bullion banks* e bancos centrais.
6. **LBMA Alchemist.** [*The Effect of Lease Rates on Precious Metals Markets*](https://www.lbma.org.uk/alchemist/issue-29/the-effect-of-lease-rates-on-precious-metals-markets) — Análise prática do impacto das taxas de empréstimo do metal na dinâmica de oferta e demanda do ouro *Spot*.
7. **HULL, John C.** *Options, Futures, and Other Derivatives* (Cap. 5: *Determination of Forward and Futures Prices*). Pearson — Fundamentação matemática da equação de não-arbitragem $F = S \cdot e^{(r + u - y)T}$.

### Volatilidade Implícita (GVZ) e Volatility Risk Premium (VRP)

8. **Cboe Global Indices.** [*Cboe Gold ETF Volatility Index (GVZ) Dashboard*](https://www.cboe.com/us/indices/dashboard/GVZ-OVX/) — Documentação conceitual sobre a medição da volatilidade implícita de 30 dias do ouro via opções do ETF GLD.
9. **Cboe.** [*Cboe Volatility Index Mathematics Methodology*](https://cdn.cboe.com/resources/indices/Cboe_Volatility_Index_Mathematics_Methodology.pdf) — Metodologia matemática completa de interpolação de variância implícita utilizada no cálculo do GVZ.
10. **Banco Central do Brasil.** [*Volatility Risk Premia and Future Commodity Returns (Working Paper 455)*](https://www.bcb.gov.br/pec/wps/ingl/wps455.pdf) — Formalização empírica e quantitativa do prêmio de risco de volatilidade (VRP) aplicado a mercados de commodities.

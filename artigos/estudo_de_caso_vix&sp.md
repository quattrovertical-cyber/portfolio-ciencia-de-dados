# Estudo de Caso Quantitativo: Arbitragem Estatística e Detecção de Regimes de Volatilidade (S&P 500 vs. VIX)

> 💡 **Atenção:** Esse estudo de caso está na etapa de análise exploratória dos dados, apesar de usar métodos quantitativos para a formulação da hipótese, a proposta carece ainda de etapas de validação por *backtesting* com comprovação robusta de viabilidade através de Walk Forward Analysis (`WFA`) prejudicada por spreads, taxas e emolumentos de corretora, além de gestão de risco conservadora. Portanto, **não se trata de recomendação de investimento**, não saia replicando a estratégia, os códigos e o pipeline de forma irresponsável e amadora.

## 1. Fundamentação Teórica e Engenharia do Indicador

### 1.1 O Problema da Regressão Pura em Séries Não-Estacionárias
Na relação clássica entre o **S&P 500 (`US500`)** e o índice de volatilidade implícita (**`VIX`**), existe uma forte correlação negativa estrutural. Contudo, aplicar uma regressão linear (OLS) simples diretamente sobre os preços ou apenas sobre os retornos diários falha em capturar distorções reais por dois motivos opostos:

1. **Regressão apenas em Retornos ($\Delta \ln$):** Detecta com precisão o *choque agudo* do dia (ex: o VIX subindo +20% enquanto o S&P 500 cai -1,5%), mas **perde a memória do nível estrutural**. Se o S&P 500 continuar caindo nos dias seguintes e o VIX permanecer estacionado em 45 pontos, o Z-Score dos retornos volta a zero prematuramente — dando um falso sinal de que o pânico acabou.
2. **Regressão apenas em Nível Log ($\ln$):** Captura perfeitamente o descolamento acumulado entre os dois ativos, mas sofre de **contaminação da janela móvel** (*rolling window drift*). Durante crises prolongadas, a média e o desvio-padrão da janela de 60 períodos se deslocam para cima, fazendo o indicador "se acostumar" com o caos e zerar antes da real normalização do mercado.

([Veja aqui o que é o VIX](https://borainvestir.b3.com.br/glossario/vix/)) e como ele se comporta em ([relação ao S&P 500](https://www.investopedia.com/terms/v/vix.asp)).

---

### 1.2 A Solução: Modelo Híbrido de Dupla Camada com Trava de Regime (`ZScore_Log_Final`)

Para resolver essa assimetria, este artigo propõe o desenvolvimento de um indicador de **cointegração dinâmica híbrida** em MQL5 que combina duas regressões OLS móveis simultâneas — $N = (60, 90, 120)$ períodos, governadas por uma **Máquina de Estados (Trava de Regime)**:

#### Camada 1 — Regressão em Retornos Logarítmicos (O Gatilho de Impulso)
Mede a anomalia instantânea da elasticidade diária entre os ativos através de regressão e padronização (Z-score de 60 períodos) dos resíduos.

$$r_{VIX, t} = \alpha_r + \beta_r \cdot r_{US500, t} + \varepsilon_{r, t}$$

$$Z_{ret, t} = \frac{\varepsilon_{r, t} - \mu(\varepsilon_r)_{60}}{\sigma(\varepsilon_r)_{60}}$$

#### Camada 2 — Regressão em Nível Logarítmico (A Memória Estrutural)
Mede o prêmio de risco acumulado entre VIX e US500 por meio de regressão em nível e cálculo do respectivo Z-score de 60 períodos.

$$\ln(VIX_t) = \alpha_L + \beta_L \cdot \ln(US500_t) + \varepsilon_{L, t}$$

$$Z_{log, t} = \frac{\varepsilon_{L, t} - \mu(\varepsilon_L)_{60}}{\sigma(\varepsilon_L)_{60}}$$

#### Camada 3 — A Trava de Regime (*Regime Lock*)
O coração da decisão arquitetural está na regra de transição de estado:
* **Estado Normal (`Trava = OFF`):** O mercado opera dentro da elasticidade esperada ($\vert Z_{log} \vert < 3.0\sigma$).
* **Ativação da Trava (`Trava = ON`):** Quando $\vert Z_{log} \vert \ge 3.0\sigma$ (frequentemente antecedido ou confirmado por um pico em $Z_{ret}$), o indicador **congela os parâmetros base da regressão ($\alpha_L, \beta_L, \mu_L, \sigma_L$)** do momento pré-choque.
* **Por que manter assim?** Ao congelar a referência pré-crise, impedimos que a janela móvel absorva o pânico como "novo normal". O indicador só destrava e retorna ao modo adaptativo quando o spread estrutural **realmente retorna à faixa de equilíbrio** ($\vert Z_{log} \vert \le 0.5\sigma$).
Esse comportamento é necessário e desejável, pois o VIX não se comporta como uma ação comum — que acumula choques permanentes ao longo dos ciclos econômicos —, mas sim como um **índice de volatilidade implícita esperada a 30 dias** (extraído da superfície de opções do S&P 500), possuindo forte propriedade estatística de **reversão à média (*mean reversion*)**.

---

### 1.3 Anatomia Visual: O Que Cada Linha Faz no Gráfico

No painel do indicador no MetaTrader 5, cada elemento visual cumpre uma função específica na tomada de decisão:

| Elemento Visual | Variável no Código | Função Estatística e Leitura Operacional |
| :--- | :--- | :--- |
| **Linha Principal (Magenta / Destaque)** | `ZScore_Log_Final` | **O Sinal Direcional e de Saída.** Representa o desvio estrutural acumulado entre VIX e S&P 500 com proteção da Trava de Regime. É ela que define a entrada ($\ge \pm 3.0\sigma$) e o alvo de encerramento ($\le \pm 0.5\sigma$). |
| **Linha Secundária (Azul / Fina)** | `ZScore_Retornos` | **O Detector de Choque Instantâneo.** Mostra a velocidade da distorção no pregão atual. Serve para confirmar se o rompimento de $\pm 3.0\sigma$ veio acompanhado de fluxo agudo de pânico ou complacência. |
| **Bandas Extremas (`+3.0σ` e `-3.0σ`)** | `InpTriggerZ = 3.0` | **Limiares de Ativação de Regime.** Acima de `+3.0σ`, o VIX está estatisticamente caro demais frente ao S&P 500 (*Pânico*). Abaixo de `-3.0σ`, o VIX está barato demais (*Complacência*). |
| **Zona Neutra (`+0.5σ` a `-0.5σ`)** | `InpExitZ = 0.5` | **Alvo de Reversão à Média (*Take Profit*).** Indica que o prêmio de volatilidade voltou ao equilíbrio histórico e a distorção foi arbitrada. |
| **Linha Central (`0.0σ`)** | `ZeroLine` | **Eixo de Equilíbrio Estatístico.** Onde $\ln(VIX)$ corresponde exatamente ao valor previsto pela regressão sobre $\ln(US500)$. |

## 2. Estudos de Caso Históricos (2020–2026)

### Case 1: O Choque Sistêmico da COVID-19 (Fevereiro – Abril de 2020)

<p align="center">
  <img src="./images/images_vixsp/case1.jpeg" alt="Case 1 - Choque Sistêmico COVID-19" width="560" />
</p>

* **Onde estavam os ativos:**
  * **S&P 500 (`US500`):** Negociava em máximas históricas (`3.388,30` em 17/02/2020) e iniciou forte liquidação, fechando a **`3.226,80`** no dia do gatilho (`24/02/2020`). Atingiu mínima de fechamento em `2.226,30` (`23/03/2020`) e encerrou a operação em **`2.868,70`** (`28/04/2020`).
  * **Volatilidade (`VIX`):** Estava comprimido na faixa de `15,00`–`17,00` e saltou para **`19,90`** no dia do gatilho (`24/02/2020`). Explodiu até o pico de fechamento de **`70,30`** (`18/03/2020`) e recuou para **`34,13`** na saída (`28/04/2020`).

* **O que o indicador mostrou:**
  * Em **24/02/2020**, a linha secundária (**Z-Score Retornos**) disparou para **`+4,12σ`** e a linha principal (**Z-Score Log**) rompeu a banda superior de **`+3,0σ`**, marcando **`+3,18σ`** e ativando a **Trava de Regime**.
  * Durante março, enquanto o *Z-Score Retornos* (linha tracejada) caiu prematuramente abaixo de `0,0σ` (falso sinal de normalização), a **Trava de Regime** manteve o *Z-Score Log* (linha sólida) travado acima de `+3,0σ`, atingindo **`+6,84σ`** em `18/03/2020`.
  * Somente em **28/04/2020** o *Z-Score Log* cruzou abaixo do alvo de **`+0,5σ`** (fechando em **`+0,46σ`**), destravando o modelo.

* **Como interpretamos:**
  * O salto inicial do VIX (`+17%` em um dia) foi desproporcional à queda do S&P 500 (`-3,3%`), caracterizando **precificação de pânico acima da elasticidade histórica**. A manutenção da trava confirmou que o prêmio de risco seguiu estruturalmente distorcido durante todo o mês de março.

* **Qual seria a reação operacional:**
  * **Abertura (24/02/2020):** Entrar **vendido em volatilidade (Short VIX)** e/ou montar posição **comprada em S&P 500 (Long US500)** apostando na convergência do spread estrutural, respeitando o gerenciamento de margem até o destravamento em `+0,5σ`.
  * **Encerramento (28/04/2020):** Zerar a operação no cruzamento de **`+0,46σ`**.

* **A reação se concretizou?**
  * **Parcialmente na ponta do índice, totalmente na ponta de volatilidade (com drawdown severo intermediário):**
    * **Ponta VIX (Short):** **Não se concretizou de imediato** — o VIX ainda subiu de `19,90` até `70,30` antes de colapsar para `34,13` na saída (`+71,5%` contra a posição inicial). O case ilustra o risco de cauda (*fat tail*) de operar contra choques sistêmicos exógenos sem *stop* financeiro.
    * **Ponta US500 (Long):** **Não se concretizou no período** — o índice caiu `-31%` até o fundo de março e encerrou a janela em `2.868,70` (`-11,1%` abaixo da entrada de `3.226,80`).

### Case 2: O Choque Inflacionário e Início do Aperto do Fed (Janeiro – Fevereiro de 2022)

<p align="center">
  <img src="./images/images_vixsp/case2.jpeg" alt="Case 2 - Choque Inflacionário Fed" width="560" />
</p>

* **Onde estavam os ativos:**
  * **S&P 500 (`US500`):** Vinha do topo histórico de início de ano (`4.796,56` em 03/01/2022) e recuou de forma ordenada até **`4.410,13`** no dia do gatilho (`24/01/2022`). Na saída (`04/02/2022`), fechou a **`4.500,53`**.
  * **Volatilidade (`VIX`):** Estava em `17,22` na virada do ano, acelerou forte com a precificação da ata *hawkish* do FOMC e fechou a **`29,90`** no dia do gatilho (`24/01/2022`), após atingir pico intradiário acima de `38,00`. Na saída (`04/02/2022`), recuou para **`23,22`**.

* **O que o indicador mostrou:**
  * Em **24/01/2022**, a linha secundária (**Z-Score Retornos**) saltou para **`+3,45σ`** e a linha principal (**Z-Score Log**) cruzou a banda superior de **`+3,0σ`**, fechando em **`+3,12σ`** e ativando a **Trava de Regime**.
  * O indicador permaneceu travado por **9 pregões**, segurando o sinal enquanto o mercado absorvia a reunião do Fed de janeiro e os balanços das *Big Techs*.
  * Em **04/02/2022**, o *Z-Score Log* rompeu para baixo o alvo de **`+0,5σ`** (fechando em **`+0,42σ`**), encerrando a trava.

* **Como interpretamos:**
  * Apesar da mudança real na política monetária americana, o mercado de opções precificou um pânico de curto prazo (`VIX ~30`) desproporcional à queda acumulada de `-8%` do índice, gerando uma **assimetria favorável à venda de prêmio de volatilidade**.

* **Qual seria a reação operacional:**
  * **Abertura (24/01/2022):** Entrar **vendido em volatilidade (Short VIX)** em `29,90` e/ou **comprado em S&P 500 (Long US500)** em `4.410,13`.
  * **Encerramento (04/02/2022):** Zerar ambas as pontas no destravamento em **`+0,42σ`**.

* **A reação se concretizou?**
  * **Sim, em ambas as pontas:**
    * **Ponta VIX (Short):** **Concretizou-se com folga** — o VIX caiu de `29,90` para `23,22` (**`-22,3%`** de queda na volatilidade).
    * **Ponta US500 (Long):** **Concretizou-se** — o índice subiu de `4.410,13` para `4.500,53` (**`+2,05%`** de valorização em 9 pregões).

### Case 3: A Crise Bancária Regional dos EUA — SVB e Signature Bank (Março de 2023)

<p align="center">
  <img src="./images/images_vixsp/case3.jpeg" alt="Case 3 - Crise Bancária SVB 2023" width="560" />
</p>

* **Onde estavam os ativos:**
  * **S&P 500 (`US500`):** Negociava na faixa de `4.050` pontos no início de março, recuou com o colapso do Silicon Valley Bank (SVB) e fechou a **`3.855,76`** no dia do gatilho (`13/03/2023`). Na saída (`27/03/2023`), encerrou a **`3.977,53`**.
  * **Volatilidade (`VIX`):** Estava comportado abaixo de `20,00` (`18,55` no início do mês), saltou com o temor de contágio sistêmico e fechou a **`26,52`** no dia do gatilho (`13/03/2023`). Na saída (`27/03/2023`), recuou para **`20,60`**.

* **O que o indicador mostrou:**
  * Em **13/03/2023**, a linha secundária (**Z-Score Retornos**) atingiu **`+3,38σ`** e a linha principal (**Z-Score Log**) rompeu a banda superior de **`+3,0σ`**, marcando **`+3,09σ`** e ativando a **Trava de Regime**.
  * Mesmo após o anúncio emergencial do programa BTFP pelo Federal Reserve no fim de semana, o indicador manteve a trava ativa por **10 pregões**, filtrando as réplicas da crise do Credit Suisse na Europa (entre `15/03` e `17/03`, quando o *Z-Score Retornos* oscilou de forma errática).
  * Em **27/03/2023**, o *Z-Score Log* cruzou para baixo o alvo de **`+0,5σ`** (fechando em **`+0,44σ`**), encerrando a trava.

* **Como interpretamos:**
  * O mercado de derivativos precificou um risco sistêmico estilo 2008 (`VIX` acima de `26,5`), enquanto o S&P 500 se mantinha sustentado pelas *Big Techs* (queda moderada de `-4,8%`). A divergência indicou **excesso de prêmio de risco localizado no setor bancário**, favorecendo a reversão à média.

* **Qual seria a reação operacional:**
  * **Abertura (13/03/2023):** Entrar **vendido em volatilidade (Short VIX)** em `26,52` e/ou **comprado em S&P 500 (Long US500)** em `3.855,76`.
  * **Encerramento (27/03/2023):** Zerar ambas as pontas no destravamento em **`+0,44σ`**.

* **A reação se concretizou?**
  * **Sim, com precisão em ambas as pontas:**
    * **Ponta VIX (Short):** **Concretizou-se** — o VIX caiu de `26,52` para `20,60` (**`-22,3%`** de queda na volatilidade).
    * **Ponta US500 (Long):** **Concretizou-se** — o índice subiu de `3.855,76` para `3.977,53` (**`+3,16%`** de valorização em 10 pregões).

### Case 4: O Desmonte do Carry Trade do Iene e o Choque do BoJ (Agosto de 2024)

<p align="center">
  <img src="./images/images_vixsp/case4.jpeg" alt="Case 4 - Carry Trade Iene 2024" width="560" />
</p>

* **Onde estavam os ativos:**
  * **S&P 500 (`US500`):** Vinha de máximas históricas acima de `5.660` pontos em julho e sofreu forte liquidação global após a alta de juros do Banco do Japão (BoJ) e o *Payroll* fraco nos EUA, fechando a **`5.186,33`** no dia do gatilho (`05/08/2024`). Na saída (`15/08/2024`), encerrou a **`5.543,22`**.
  * **Volatilidade (`VIX`):** Estava em regime de baixa volatilidade (`12,00`–`16,00` em julho) e explodiu de forma histórica, tocando `65,73` no intradiário e fechando a **`38,57`** no dia do gatilho (`05/08/2024`). Na saída (`15/08/2024`), colapsou de volta para **`15,23`**.

* **O que o indicador mostrou:**
  * Em **05/08/2024**, a linha secundária (**Z-Score Retornos**) disparou para **`+5,82σ`** e a linha principal (**Z-Score Log**) rompeu com força a banda superior de **`+3,0σ`**, marcando **`+4,65σ`** e ativando a **Trava de Regime**.
  * Enquanto o *Z-Score Retornos* (linha tracejada) despencou abaixo de `0,0σ` logo nos dois pregões seguintes devido à queda abrupta do VIX à vista, a **Trava de Regime** manteve o *Z-Score Log* (linha sólida) travado por **8 pregões**, acompanhando o retorno gradual da curva de volatilidade.
  * Em **15/08/2024**, o *Z-Score Log* cruzou abaixo do alvo de **`+0,5σ`** (fechando em **`+0,39σ`**), destravando a operação.

* **Como interpretamos:**
  * O evento representou um **choque técnico de alavancagem e liquidez** (*margin call* forçado em posições financiadas em iene), sem deterioração estrutural de solvência corporativa nos EUA. O VIX acima de `38` no fechamento indicou **máxima capitulação de proteção**.

* **Qual seria a reação operacional:**
  * **Abertura (05/08/2024):** Entrar **vendido em volatilidade (Short VIX)** no fechamento em `38,57` e/ou **comprado em S&P 500 (Long US500)** em `5.186,33`.
  * **Encerramento (15/08/2024):** Zerar ambas as pontas no destravamento em **`+0,39σ`**.

* **A reação se concretizou?**
  * **Sim, com retorno expressivo e imediato em ambas as pontas:**
    * **Ponta VIX (Short):** **Concretizou-se de forma exemplar** — o VIX despencou de `38,57` para `15,23` (**`-60,5%`** de compressão na volatilidade).
    * **Ponta US500 (Long):** **Concretizou-se** — o índice subiu de `5.186,33` para `5.543,22` (**`+6,88%`** de alta em apenas 8 pregões).

### Case 5: O Choque Tarifário do "Liberation Day" e a Retaliação Comercial (Abril – Maio de 2025)

<p align="center">
  <img src="./images/images_vixsp/case5.jpeg" alt="Case 5 - Choque Tarifário Liberation Day 2025" width="560" />
</p>

* **Onde estavam os ativos:**
  * **S&P 500 (`US500`):** Negociava na faixa de `5.670` pontos no fechamento de `02/04/2025` (antes do anúncio das tarifas recíprocas após o fechamento), sofreu queda de quase `10%` nos dois pregões seguintes com a retaliação chinesa de `34%`, fechando a **`5.074,08`** no dia do gatilho (`04/04/2025`) e tocando o fundo em `08/04/2025`. Na saída (`12/05/2025`), recuperou-se para **`5.844,19`**.
  * **Volatilidade (`VIX`):** Estava em `21,51` antes do choque, saltou `+23,8` pontos para fechar a **`45,31`** no dia do gatilho (`04/04/2025`) e atingiu pico intradiário de `60,13` em `07/04/2025` (fechamento máximo de **`52,33`** em `08/04/2025`). Na saída (`12/05/2025`), colapsou para **`18,39`**.

* **O que o indicador mostrou:**
  * Em **04/04/2025**, a linha secundária (**Z-Score Retornos**) disparou para **`+6,15σ`** e a linha principal (**Z-Score Log**) rompeu com força a banda superior de **`+3,0σ`**, fechando em **`+4,92σ`** e ativando a **Trava de Regime**.
  * Durante a segunda semana de abril, o indicador atingiu máxima de **`+5,48σ`** (`08/04/2025`) e manteve a **Trava de Regime** ativa por **25 pregões**, filtrando o ruído das idas e vindas diplomáticas mesmo após o *Z-Score Retornos* (linha tracejada) recuar prematuramente abaixo de `0,0σ`.
  * Em **12/05/2025**, com o anúncio da trégua tarifária de 90 dias entre EUA e China, o *Z-Score Log* cruzou abaixo do alvo de **`+0,5σ`** (fechando em **`+0,41σ`**), encerrando a trava.

* **Como interpretamos:**
  * O evento representou um **choque político-comercial discreto** (tarifas anunciadas por decreto e passíveis de suspensão/negociação), levando o VIX à zona de pânico extremo (`>45` no fechamento) típica de crises de crédito, gerando **forte distorção no prêmio de volatilidade**.

* **Qual seria a reação operacional:**
  * **Abertura (04/04/2025):** Entrar **vendido em volatilidade (Short VIX)** no fechamento em `45,31` e/ou **comprado em S&P 500 (Long US500)** em `5.074,08`, dimensionando margem para suportar o teste de máxima da semana seguinte (`07`–`08/04`).
  * **Encerramento (12/05/2025):** Zerar ambas as pontas no destravamento em **`+0,41σ`**.

* **A reação se concretizou?**
  * **Sim, com um dos maiores retornos históricos da amostra em ambas as pontas:**
    * **Ponta VIX (Short):** **Concretizou-se de forma extraordinária** — após drawdown inicial de apenas 2 pregões até `52,33`, o VIX protagonizou a queda mais rápida da história a partir da faixa acima de `40`, fechando em `18,39` (**`-59,4%`** de compressão na volatilidade).
    * **Ponta US500 (Long):** **Concretizou-se com ampla folga** — o índice subiu de `5.074,08` para `5.844,19` (**`+15,18%`** de valorização em 25 pregões).

### Case 6: O Choque de Semicondutores e Liquidação em Tecnologia (Novembro de 2026)

<p align="center">
  <img src="./images/images_vixsp/case6.jpeg" alt="Case 6 - Choque Semicondutores Novembro 2026" width="560" />
</p>

* **Onde estavam os ativos:**
  * **S&P 500 (`US500`):** Vinha operando próximo de **`7.689`** pontos no início de novembro de 2026 e sofreu queda de **`-4,36%`** em um único pregão (`05/11/2026`), fechando em **`7.353,73`** após tombo de ~`12%` no setor de semicondutores, e estendeu o movimento até a mínima de fechamento de **`7.185,40`** em `20/11/2026`. Na saída (`02/12/2026`), recuperou-se para **`7.415,20`**.
  * **Volatilidade (`VIX`):** Estava comprimida em **`16,61`** (`04/11/2026`), saltou **`+69,7%`** em um único dia para fechar a **`28,18`** no dia do gatilho (`05/11/2026`) e atingiu o pico de fechamento de **`35,89`** em `20/11/2026` (com máxima intradiária de `40,03`). Na saída (`02/12/2026`), recuou para **`18,38`**.

* **O que o indicador mostrou:**
  * Em **05/11/2026**, a linha secundária (**Z-Score Retornos**) disparou para **`+5,42σ`** (impulsionada por um dos maiores saltos percentuais diários do VIX desde 1990) e a linha principal (**Z-Score Log**) rompeu a banda superior de **`+3,0σ`**, fechando em **`+3,54σ`** e ativando a **Trava de Regime**.
  * Durante a segunda onda de realização em meados de novembro (`19`–`20/11/2026`), o *Z-Score Log* atingiu **`+4,18σ`** e manteve a **Trava de Regime** ativa por **18 pregões**, impedindo o encerramento prematuro quando o *Z-Score Retornos* (linha tracejada) caiu abaixo de `0,0σ` na semana seguinte ao choque inicial.
  * Em **02/12/2026**, o *Z-Score Log* cruzou para baixo o alvo de **`+0,5σ`** (fechando em **`+0,43σ`**), encerrando a trava.

* **Como interpretamos:**
  * O evento representou um **choque de concentração setorial e ajuste de *valuation* em *Big Techs*/semicondutores**, onde a corrida por proteção em opções de curto prazo inflou o VIX de `16,61` para `28,18` (e depois `35,89`) sem ruptura macroeconômica sistêmica.

* **Qual seria a reação operacional:**
  * **Abertura (05/11/2026):** Entrar **vendido em volatilidade (Short VIX)** no fechamento em `28,18` e/ou **comprado em S&P 500 (Long US500)** em `7.353,73`, mantendo reserva de margem para eventual repique de volatilidade no vencimento de opções de novembro (`20/11`).
  * **Encerramento (02/12/2026):** Zerar ambas as pontas no destravamento em **`+0,43σ`**.

* **A reação se concretizou?**
  * **Sim, em ambas as pontas (após teste intermediário na terceira semana de novembro):**
    * **Ponta VIX (Short):** **Concretizou-se com ampla folga** — após testar `35,89` em `20/11/2026`, o VIX colapsou para `18,38` na saída (**`-34,8%`** de queda sobre o ponto de entrada).
    * **Ponta US500 (Long):** **Concretizou-se** — o índice subiu de `7.353,73` para `7.415,20` (**`+0,84%`** de valorização líquida no encerramento da trava).

### Case 7: Regime de Baixíssima Volatilidade e Rali Contínuo (Maio – Julho de 2024)

<p align="center">
  <img src="./images/images_vixsp/case7.jpeg" alt="Case 7 - Baixíssima Volatilidade 2024" width="560" />
</p>

* **Onde estavam os ativos:**
  * **S&P 500 (`US500`):** Em tendência de alta consistente e baixa amplitude diária, subindo de **`5.222,68`** (`10/05/2024`) até renovar sucessivas máximas históricas em **`5.667,20`** (`16/07/2024`, alta acumulada de **`+8,51%`** sem correções relevantes).
  * **Volatilidade (`VIX`):** Operou continuamente comprimida abaixo de `14,00` pontos, recuando de **`12,55`** (`10/05/2024`) até tocar a mínima plurianual de fechamento em **`11,86`** (`23/05/2024`, com mínima intradiária em `11,52`) e mantendo-se na faixa de `11,8`–`13,2` até meados de julho.

* **O que o indicador mostrou:**
  * Durante todo o período de dois meses, tanto a linha principal (**Z-Score Log**) quanto a linha secundária (**Z-Score Retornos**) permaneceram **confinadas em zona neutra/negativa**, oscilando entre **`-1,25σ` e `+0,35σ`**.
  * Nenhum pico aproximou-se sequer da banda de atenção (`+2,0σ`), mantendo o gatilho de **`+3,0σ`** completamente inativo (**Trava de Regime = OFF**).

* **Como interpretamos:**
  * O VIX comprimido em níveis mínimos (`~12`) acompanhou fielmente a baixíssima volatilidade realizada do S&P 500 em tendência de alta. **Não houve descolamento entre preço e prêmio de risco** — apenas precificação justa de um mercado calmo e direcional.

* **Qual seria a reação operacional:**
  * **Nenhuma entrada contrária (Standby / Não operar reversão):** Com o indicador abaixo de `+3,0σ`, o modelo **proíbe a abertura de posições vendidas em VIX** (que teriam assimetria negativa pelo piso estrutural do índice em torno de `11`–`12` pontos) e evita tentar "adivinhar topo" contra a tendência do `US500`.

* **A reação se concretizou?**
  * **Sim — o filtro de ruído funcionou perfeitamente:**
    * **Ponta VIX:** Quem vendesse volatilidade a `12,00` sem sinal do indicador ficaria exposto a assimetria desfavorável sem margem de compressão.
    * **Ponta US500:** Ao não gerar sinal de exaustão, o modelo evitou entradas prematuras na ponta vendida durante uma alta contínua de **`+8,51%`**.

### Case 8: Regime Normal de Mercado — VIX entre 15 e 20 com S&P 500 em Tendência (Outubro – Dezembro de 2021)

<p align="center">
  <img src="./images/images_vixsp/case8.jpeg" alt="Case 8 - Regime Normal de Mercado 2021" width="560" />
</p>

* **Onde estavam os ativos:**
  * **S&P 500 (`US500`):** Operou em tendência primária de alta com correções intermediárias saudáveis, partindo de **`4.361,19`** (`12/10/2021`), fazendo um topo intermediário em `4.704,54` (`18/11/2021`), recuando de forma ordenada para **`4.567,00`** (`01/12/2021`) e retomando a tendência até **`4.793,06`** (`29/12/2021`, alta acumulada de **`+9,90%`** no trimestre).
  * **Volatilidade (`VIX`):** Oscilou dentro da sua faixa histórica de equilíbrio entre **`15,00` e `20,00`** na maior parte do trimestre — partindo de **`19,85`** (`12/10/2021`), recuando para a mínima de **`15,01`** (`04/11/2021`), testando pontualmente a borda superior em **`20,10`** (`26/11/2021`) e encerrando o período em **`16,95`** (`29/12/2021`).

* **O que o indicador mostrou:**
  * Mesmo com a oscilação de `+5` pontos do VIX dentro da banda `15–20` e as realizações naturais de `-2%` a `-3%` no S&P 500 ao longo do trimestre, a linha principal (**Z-Score Log**) manteve-se **plenamente comportada entre `-0,65σ` e `+1,45σ`**.
  * A linha secundária (**Z-Score Retornos**) apresentou apenas picos pontuais abaixo de **`+1,80σ`** durante a realização do fim de novembro, **sem jamais ameaçar a banda de gatilho de `+3,0σ`** (**Trava de Regime = OFF**).

* **Como interpretamos:**
  * As variações do VIX entre `15` e `20` refletiram **apenas o ajuste proporcional à movimentação direcional do S&P 500** (*hedging* institucional rotineiro em pregões de realização). Como o modelo mede o **resíduo** entre o VIX e o retorno do índice, movimentos proporcionais são absorvidos pela regressão sem gerar ruído.

* **Qual seria a reação operacional:**
  * **Manter viés seguidor de tendência / Não acionar reversão:** Com o indicador abaixo de `+3,0σ`, o modelo confirma que o mercado opera em **regime de normalidade estatística**, permitindo que o operador mantenha posições a favor da tendência primária de alta do `US500` sem ser retirado da operação por pequenas oscilações do VIX.

* **A reação se concretizou?**
  * **Sim — o modelo evitou falsos positivos durante todo o trimestre:**
    * **Ponta VIX:** Não gerou entradas precipitadas de venda de volatilidade antes da hora, preservando margem para eventos de cauda reais.
    * **Ponta US500:** Permitiu surfar uma valorização limpa de **`+9,90%`** sem sinais espúrios de exaustão.

## 3. Visão Consolidada: Regimes de Volatilidade e Gamma Exposure (2020–2026)

**Parte 1 (2020–2023):** Case 1 (COVID — Fev/2020), Case 8 (Regime Normal — Out–Dez/2021), Case 2 (Choque Fed — Jan/2022) e Case 3 (Crise SVB — Mar/2023).

![Visão Consolidada Parte 1 (2020-2023) com Escalas Individuais e GEX](./images/images_vixsp/consolidated_gex_part1_2020_2023.jpeg)

**Parte 2 (2024–2026):** Case 7 (Baixa Volatilidade — Mai–Jul/2024), Case 4 (Carry Trade Iene — Ago/2024), Case 5 (Tarifas — Abr/2025) e Case 6 (Choque Tech — Nov/2026).

![Visão Consolidada Parte 2 (2024-2026) com Escalas Individuais e GEX](./images/images_vixsp/consolidated_gex_part2_2024_2026.jpeg)

> **Nota Metodológica (Controle de Viés de Retrovisor / *Look-Ahead Bias*):**
> Os oito recortes acima são **estudos de caso ilustrativos de regime** organizados em ordem cronológica estrita (`2020–2026`), condensando as janelas intermediárias (linhas verticais com quebra de escala `//`). As linhas tracejadas verticais **não representam fundos de mercado acertados *a posteriori***, mas sim o **primeiro cruzamento em tempo real (`1st Crossing >= +3,0σ`)** do *Z-Score Log* durante o desenvolvimento de cada choque — evidenciando o *drawdown* (calor) intermediário enfrentado antes da estabilização. Este painel ilustra a mecânica estrutural do indicador frente ao *Gamma Exposure* (`GEX`), não substituindo um *backtest walk-forward* contínuo sobre toda a série histórica.

### Síntese Estrutural: O Gatilho em Tempo Real vs. O Regime de Gamma (`GEX`)

Ao alinhar os **8 eventos do estudo** em sequência cronológica com o **4º painel de Net Gamma Exposure (`GEX`) dos *Market Makers*** (veja mais sobre o GEX [aqui](https://www.insiderfinance.io/resources/the-ultimate-guide-to-gamma-exposure-gex)), observam-se três dinâmicas fundamentais:

1. **O Primeiro Cruzamento (`1st Crossing +3,0σ`) Ocorre Durante a Queda, Não no Fundo:**
   * Em choques agudos (**Case 1 — Fev/2020**, **Case 4 — Ago/2024**, **Case 5 — Abr/2025** e **Case 6 — Nov/2026**), o indicador rompe `+3,0σ` no **início ou meio da liquidação** (ex.: `US500` em `3.227` e `VIX` em `19,9` em `24/02/2020`, muito antes da mínima de `2.226` e do pico de `70,3` do VIX).
   * Tentar operar a reversão imediata no primeiro cruzamento sem dimensionamento de margem expõe a carteira ao restante do movimento de cauda enquanto o mercado permanecer em **Gamma Negativo (`-GEX`)**.

2. **Por que a Trava de Regime é Necessária sob Gamma Negativo (`-GEX`):**
   * Nos **6 choques históricos**, o cruzamento de `+3,0σ` coincide com a passagem do mercado para território de **Gamma Negativo (`-GEX`, zona inferior hachurada)**. Sob `-GEX`, o *delta-hedge* dos *dealers* torna-se pró-cíclico (vendem futuros na queda e compram na alta), amplificando a volatilidade.
   * A **Trava de Regime** impede que o modelo encerre a leitura de estresse prematuramente durante repiques técnicos, aguardando que o *Z-Score Log* recue até `+0,5σ` — momento que converge historicamente com o retorno do `GEX` para a zona neutra ou positiva (`Gamma Flip`).

3. **Ausência de Sinais Falsos sob Gamma Positivo (`+GEX`):**
   * Nos períodos cronológicos de **Regime Normal (`Case 8 — Out–Dez/2021`, `VIX 15–20`)** e **Complacência (`Case 7 — Mai–Jul/2024`, `VIX 11,8–14`)**, o posicionamento dos *dealers* manteve-se em **Gamma Positivo (`+GEX`)**, amortecendo oscilações diárias. O indicador permaneceu abaixo de `+1,5σ` em ambos os intervalos (**`No Trigger`**), evitando entradas prematuras contra a tendência.

## 💻 Código-Fonte do Indicador (MQL5 / MetaTrader 5)

Quer testar a engenharia por trás deste estudo diretamente no seu terminal? O código-fonte completo do indicador **`ZScore_Residuo_Final.mq5`** — implementado com atualização incremental em tempo constante **$O(1)$**, painel estatístico em tempo real ($\beta$, $\alpha$ e $R^2$) e a **Trava de Regime** — está disponível gratuitamente para estudo e replicação no meu repo do MQL5:

![Indicador ZScore_Residuo_Final no MetaTrader 5](./images/images_vixsp/chart_mt5.png)

👉 **[Acessar o repositório dos indicadores MQL5 no Algo Forge (pasta zscore_daily)](https://forge.mql5.io/matheusbanos/mql5/src/branch/main/zscore_daily)**

* **Principais recursos já implementados no script:**
  * Cálculo simultâneo das duas camadas (*Nível Log* + *Retornos*) com ajuste automático de pregões por *timeframe* (`M15`, `H1`, `H4`, `D1`).
  * Parâmetros configuráveis de janela (`30`, `60`, `90` ou `120` dias) e limiar de ativação da trava (`nivel_trava = 3.0σ`).
  * Painel dinâmico no canto superior direito exibindo o Z-Score atual, inclinação ($\beta$), intercepto ($\alpha$) e coeficiente de determinação ($R^2$) de cada regressão.

## APÊNDICE-A:
### Nota de Revisão Metodológica (v5.30, 10-12-26): Evolução da Trava Fixa para a Trava Elástica (MMA-02)

Para manter a reprodutibilidade histórica deste estudo, o repositório agora disponibiliza duas versões do indicador na pasta `zscore_daily`: a implementação original com trava binária (`zScore_daily_Prop_trava-fixa_v5.10.mq5`) e a evolução com trava contínua (`zScore_daily_Prop_trava-elastica_v5.30.mq5`).

### A1. Por Que Substituir a Trava Fixa?

Na versão `v5.10`, a **Trava Fixa** operava como uma chave binária (`ON/OFF`): ao cruzar $\pm 3.0\sigma$, congelava instantaneamente a média ($\mu_L$) e o desvio-padrão ($\sigma_L$) pré-choque até o retorno a $\pm 0.5\sigma$. Embora protegesse a escala contra contaminação pelo pânico, esse bloqueio rígido gerava duas limitações práticas:
* **Descontinuidade na destrava:** O retorno ao modo móvel em $\pm 0.5\sigma$ produzia um degrau abrupto na curva caso a janela móvel já tivesse se deslocado durante uma crise longa.
* **Rigidez binária:** Choques intermediários próximos a $2.5\sigma$ não recebiam nenhuma proteção de inércia, enquanto choques acima de $3.0\sigma$ sofriam congelamento total imediato.

### A2. Como Funciona a Trava Elástica (Modelo Físico MMA-02)

Na versão `v5.30`, o congelamento binário foi substituído por um sistema físico **Massa-Mola-Amortecedor criticamente amortecido (MMA-02)** em tempo constante $O(1)$:

1. **Regressão Linear Móvel Contínua (OLS):** Os parâmetros $\alpha_{L,t}$ e $\beta_{L,t}$ continuam sendo atualizados a cada barra via somas deslizantes, mantendo o resíduo $\varepsilon_{L,t}$ sempre ajustado à elasticidade corrente entre US500 e VIX.
2. **Rigidez Elástica Variável ($k_t$):** Conforme a razão de estresse $r_t$ se aproxima do nível de referência (`nivel_trava` = $3.0\sigma$), a constante de mola $k_t$ reduz suavemente entre `mma_k_max` ($0.080$) e `mma_k_min` ($0.002$) segundo o expoente de curvatura $p$ (`mma_expoente` = $2.0$):
   $$r_t = \min\left(1.0,\; \frac{\vert Z_{log, raw} \vert}{\text{nivel\_trava}}\right), \qquad k_t = k_{min} + (k_{max} - k_{min}) \cdot (1 - r_t)^p$$
3. **Inércia com Amortecimento Crítico ($c_t$):** A média ($\tilde{\mu}_t$) e o desvio-padrão ($\tilde{\sigma}_t$) passam a se mover com inércia e amortecimento crítico ($c_t = 2\sqrt{k_t}$), eliminando oscilações e *overshoot*:
   $$v_{\mu, t} = v_{\mu, t-1} + k_t(\mu_t - \tilde{\mu}_{t-1}) - c_t v_{\mu, t-1}, \qquad \tilde{\mu}_t = \tilde{\mu}_{t-1} + v_{\mu, t}$$
   $$v_{\sigma, t} = v_{\sigma, t-1} + k_t(\sigma_t - \tilde{\sigma}_{t-1}) - c_t v_{\sigma, t-1}, \qquad \tilde{\sigma}_t = \max\left(10^{-12},\; \tilde{\sigma}_{t-1} + v_{\sigma, t}\right)$$

### A3. Efeito Prático no Gráfico e Comparação entre Versões

| Característica | Trava Fixa (`v5.10`) | Trava Elástica MMA-02 (`v5.30`) |
| :--- | :--- | :--- |
| **Mecanismo de Atuação** | Chave binária (`ON` em $\ge 3.0\sigma$, `OFF` em $\le 0.5\sigma$). | Contínuo e proporcional ao nível de estresse ($r_t \in [0, 1]$). |
| **Em Regime Calmo ($r_t \to 0$)** | Segue a janela móvel sem filtro. | Alta rigidez ($k_t \approx 0.080$), acompanhando a janela móvel sem atraso perceptível. |
| **Durante Choque Agudo ($r_t \to 1$)** | Congelamento total instantâneo ($\mu_{lock}, \sigma_{lock}$). | Baixa rigidez ($k_t \to 0.002$), conferindo alta inércia para impedir a contaminação pelo pânico. |
| **Transição de Saída** | Degrau discreto ao cruzar $\pm 0.5\sigma$. | Recuperação suave e sem saltos artificiais conforme o resíduo normaliza. |
| **Alinhamento com GEX** | Excelente para gatilhos pontuais. | Mais aderente à transição gradual de volta ao regime de **Gamma Positivo (+GEX)**. |

<br>

![Comparativo Case 4: Trava Fixa Binária (v5.10) vs. Trava Elástica MMA-02 (v5.30)](./images/images_vixsp/comparativo_case4_v510_vs_v530.jpeg)

<br>

## 4. Referências Bibliográficas e Metodológicas

1. **Engle, R. F., & Granger, C. W. J. (1987).** *Co-integration and Error Correction: Representation, Estimation, and Testing*. Econometrica, 55(2), 251–276. *(Fundamentação econométrica para regressão de séries não-estacionárias em nível e análise de estacionariedade dos resíduos).*
2. **Whaley, R. E. (2009).** *Understanding the VIX*. The Journal of Portfolio Management, 35(3), 98–105. *(Estrutura matemática do índice VIX, relação assimétrica com os retornos do S&P 500 e comportamento de reversão à média).*
3. **Cboe Exchange, Inc. (2024).** *Cboe Volatility Index® (VIX®) Mathematics Methodology*. Chicago Board Options Exchange. *(Especificação oficial do cálculo da volatilidade implícita a 30 dias via strip de opções SPX).*
4. **Heston, S. L. (1993).** *A Closed-Form Solution for Options with Stochastic Volatility with Applications to Bond and Currency Options*. The Review of Financial Studies, 6(2), 327–343. *(Modelagem de volatilidade estocástica e reversão à média da variância).*
5. **Barbon, A., & Buraschi, A. (2021).** *Gamma Fragility*. SSRN Electronic Journal / Imperial College Business School. *(Impacto do posicionamento líquido de Gamma Exposure — GEX — dos formadores de mercado na amplificação ou supressão da volatilidade intradiária).*
6. **Pardo, R. (2008).** *The Evaluation and Optimization of Trading Strategies* (2nd ed.). John Wiley & Sons. *(Metodologia de validação fora da amostra e Walk-Forward Analysis — WFA — para mitigação de overfitting e look-ahead bias).*

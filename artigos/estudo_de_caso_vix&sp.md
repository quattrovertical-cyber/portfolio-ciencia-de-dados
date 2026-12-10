# Estudo de Caso Quantitativo: Arbitragem Estatística e Detecção de Regimes de Volatilidade (S&P 500 vs. VIX)

> 💡 **Atenção:** Esse estudo de caso está na etapa de análise exploratória dos dados, apesar de usar métodos quantitativos para a formulação da hipótese, a proposta carece ainda de etapas de validação por *backtesting* com comprovação robusta de viabilidade através de Walk Forward Analysis (`WFA`) prejudicada por spreads, taxas e emolumentos de corretora, além de gestão de risco conservadora. Portanto, **não se trata de recomendação de investimento**, não saia replicando a estratégia, os códigos e o pipeline de forma irresponsável e amadora.

## 1. Fundamentação Teórica e Engenharia do Indicador

### 1.1 O Problema da Regressão Pura em Séries Não-Estacionárias
Na relação clássica entre o **S&P 500 (`US500`)** e o índice de volatilidade implícita (**`VIX`**), existe uma forte correlação negativa estrutural. Contudo, aplicar uma regressão linear (OLS) simples diretamente sobre os preços ou apenas sobre os retornos diários falha em capturar distorções reais por dois motivos opostos:

1. **Regressão apenas em Retornos ($\Delta \ln$):** Detecta com precisão o *choque agudo* do dia (ex: o VIX subindo +20% enquanto o S&P 500 cai -1,5%), mas **perde a memória do nível estrutural**. Se o S&P 500 continuar caindo nos dias seguintes e o VIX permanecer estacionado em 45 pontos, o Z-Score dos retornos volta a zero prematuramente — dando um falso sinal de que o pânico acabou.
2. **Regressão apenas em Nível Log ($\ln$):** Captura perfeitamente o descolamento acumulado entre os dois ativos, mas sofre de **contaminação da janela móvel** (*rolling window drift*). Durante crises prolongadas, a média e o desvio-padrão da janela de 60 períodos se deslocam para cima, fazendo o indicador "se acostumar" com o caos e zerar antes da real normalização do mercado.

([Veja aqui o que é o VIX](https://borainvestir.b3.com.br/glossario/vix/)) e como ele se comporta em ([relação ao S&P 500](https://www.investopedia.com/terms/v/vix.asp)).

### 1.2 A Solução: Modelo Híbrido de Dupla Camada com Trava de Regime (`ZScore_Log_Final`)

Para resolver essa assimetria, este artigo propõe o desenvolvimento de um indicador de **cointegração dinâmica híbrida** em MQL5 que combina duas regressões OLS móveis de **60 dias corridos** (**44 pregões**), governadas por uma **Máquina de Estados (Trava de Regime)**:

#### Camada 1 — Regressão em Retornos Logarítmicos (O Gatilho de Impulso)
Mede a anomalia instantânea da elasticidade diária entre os ativos através de regressão e padronização (Z-score de 60 dias corridos/44 pregões) dos resíduos.

$$r_{VIX, t} = \alpha_r + \beta_r \cdot r_{US500, t} + \varepsilon_{r, t}$$

$$Z_{ret, t} = \frac{\varepsilon_{r, t} - \mu(\varepsilon_r)_{44}}{\sigma(\varepsilon_r)_{44}}$$

#### Camada 2 — Regressão em Nível Logarítmico (A Memória Estrutural)

Mede o prêmio de risco acumulado entre VIX e US500 por meio de regressão em nível e cálculo do respectivo Z-score de **44 pregões**:

$$\ln(VIX_t) = \alpha_L + \beta_L \cdot \ln(US500_t) + \varepsilon_{L, t}$$

$$Z_{log, t} = \frac{\varepsilon_{L, t} - \mu(\varepsilon_L)_{44}}{\sigma(\varepsilon_L)_{44}}$$

#### Camada 3 — A Trava de Regime (*Regime Lock*)
O coração da decisão arquitetural está na regra de transição de estado:
* **Estado Normal (`Trava = OFF`):** O mercado opera dentro da elasticidade esperada ($\vert Z_{log} \vert < 2.0\sigma$).
* **Ativação da Trava (`Trava = ON`):** Quando $\vert Z_{log} \vert \ge 2.0\sigma$ (frequentemente antecedido ou confirmado por um pico em $Z_{ret}$), o indicador **congela os parâmetros base da regressão ($\alpha_L, \beta_L, \mu_L, \sigma_L$)** do momento pré-choque.
* **Por que manter assim?** Ao congelar a referência pré-crise, impedimos que a janela móvel absorva o pânico como "novo normal". O indicador só destrava e retorna ao modo adaptativo quando o spread estrutural **realmente retorna à faixa de equilíbrio** ($\vert Z_{log} \vert \le 0.5\sigma$).
Esse comportamento é necessário e desejável, pois o VIX não se comporta como uma ação comum — que acumula choques permanentes ao longo dos ciclos econômicos —, mas sim como um **índice de volatilidade implícita esperada a 30 dias** (extraído da superfície de opções do S&P 500), possuindo forte propriedade estatística de **reversão à média (*mean reversion*)**.

### 1.3 Anatomia Visual: O Que Cada Linha Faz no Gráfico

No painel do indicador no MetaTrader 5, cada elemento visual cumpre uma função específica na tomada de decisão:

| Elemento Visual | Variável no Código | Função Estatística e Leitura Operacional |
| :--- | :--- | :--- |
| **Linha Principal (Magenta / Destaque)** | `ZScore_Log_Final` | **O Sinal Direcional e de Saída.** Representa o desvio estrutural acumulado entre VIX e S&P 500 com proteção da Trava de Regime. É ela que define a entrada ($\ge \pm 2.0\sigma$) e o alvo de encerramento ($\le \pm 0.5\sigma$). |
| **Linha Secundária (Azul / Fina)** | `ZScore_Retornos` | **O Detector de Choque Instantâneo.** Mostra a velocidade da distorção no pregão atual. Serve para confirmar se o rompimento de $\pm 2.0\sigma$ veio acompanhado de fluxo agudo de pânico ou complacência. |
| **Bandas Extremas (`+2.0σ` e `-2.0σ`)** | `InpTriggerZ = 2.0` | **Limiares de Ativação de Regime.** Acima de `+2.0σ`, o VIX está estatisticamente caro demais frente ao S&P 500 (*Pânico*). Abaixo de `-2.0σ`, o VIX está barato demais (*Complacência*). |
| **Zona Neutra (`+0.5σ` a `-0.5σ`)** | `InpExitZ = 0.5` | **Alvo de Reversão à Média (*Take Profit*).** Indica que o prêmio de volatilidade voltou ao equilíbrio histórico e a distorção foi arbitrada. |
| **Linha Central (`0.0σ`)** | `ZeroLine` | **Eixo de Equilíbrio Estatístico.** Onde $\ln(VIX)$ corresponde exatamente ao valor previsto pela regressão sobre $\ln(US500)$. |

## 2. Estudos de Caso Históricos (2020–2026)

### Case 1: O Choque Pré-Eleitoral dos EUA (Outubro de 2020)

<p align="center">
  <img src="./images/images_vixsp/case1.jpeg" alt="Case 1 - Choque Pré-Eleitoral Outubro 2020" width="560" />
</p>

- **Onde estavam os ativos:**
  - **S&P 500 (`US500`):** Vinha em recuperação desde o fim de setembro (~3.250 pontos), atingiu um topo intermediário próximo de 3.540 e marcou **3.487** no dia do gatilho (`Entry`, em 14 de outubro). Na saída (`Exit`, em 27 de outubro), recuou para **3.377**.
  - **Volatilidade (`VIX`):** Recuou de ~32 pontos para **26,1** no dia do gatilho (`Entry`, marcando também a mínima da janela em **26,1**), mas voltou a subir durante a tensão pré-eleitoral, encerrando a operação em **30,9** no `Exit`.
- **Leitura do indicador:**
  - Em 14 de outubro de 2020, a linha principal (**Z-Score Log**) rompeu para baixo a faixa de **-2,0σ**, marcando **-4,31σ** (`Trigger ON`) e ativando a **Trava de Regime**.
  - Mesmo com o *Z-Score Retornos* oscilando de volta para cima nos dias seguintes, a trava segurou o sinal estrutural negativo até 27 de outubro, quando o *Z-Score Log* cruzou acima do alvo de **-0,5σ**, marcando **-0,45σ** (`Unlock / Exit`).
- **Interpretação:**
  - A queda do VIX para **26,1** com o S&P 500 ainda próximo das máximas do período (**3.487**) comprimiu o prêmio de proteção além da elasticidade esperada às vésperas da eleição presidencial americana, caracterizando **complacência** (volatilidade barata frente ao risco do evento).
- **Reação operacional:**
  - **Abertura (`Entry`):** Montar posição **comprada em volatilidade (Long VIX)** em **26,1** e/ou **vendida em S&P 500 (Short US500)** em **3.487**, buscando o retorno ao equilíbrio em **-0,5σ**.
  - **Encerramento (`Exit`):** Zerar ambas as pontas no destravamento acima de **-0,5σ** (**-0,45σ**).
- **Resultado da operação:**
  - **Operação vencedora nas duas pontas:**
    - **Ponta VIX (Long):** O VIX subiu de **26,1** para **30,9** (**+18,4%** de valorização na volatilidade).
    - **Ponta US500 (Short):** O índice recuou de **3.487** para **3.377** (**-3,15%** de queda a favor da venda).

### Case 2: O Choque Inflacionário e Início do Aperto do Fed (Janeiro – Fevereiro de 2022)

<p align="center">
  <img src="./images/images_vixsp/case2.jpeg" alt="Case 2 - Choque Inflacionário Fed" width="560" />
</p>

- **Onde estavam os ativos:**
  - **S&P 500 (`US500`):** Vinha do topo histórico no início de janeiro (~4.796 pontos) e recuou de forma gradual até a faixa de **4.320 pontos** no fim de janeiro, repicando até quase **4.600 pontos** na primeira metade de fevereiro antes de voltar a ceder para a região de **4.350 pontos**.
  - **Volatilidade (`VIX`):** Partiu da faixa de **18–20 pontos** na virada do ano e subiu progressivamente com a precificação do aperto monetário do Fed até atingir a máxima próxima de **29 pontos** no fim de janeiro, recuando para **~21,4 pontos** antes de voltar a subir para **~28 pontos** em meados de fevereiro.
- **Leitura do indicador:**
  - Durante todo o bimestre de janeiro a fevereiro de 2022, a linha principal (**Z-Score Log**) permaneceu **totalmente contida abaixo do gatilho de +2,0σ**, atingindo máxima de apenas **+0,71σ** (`No Trigger`).
  - Mesmo com o toque pontual da linha secundária (*Z-Score Retornos*) em **+2,0σ** durante os dias de maior realização do índice, a **Trava de Regime permaneceu desligada (`Regime Lock = OFF`)** em toda a janela.
- **Interpretação:**
  - A alta do VIX até ~29 pontos acompanhou de forma **proporcional** a tendência de queda ordenada do S&P 500 (`Proportional / Trend`). Como a regressão de **44 pregões** absorveu a inclinação gradual da correção, **não houve distorção estatística no prêmio de risco**, apenas precificação justa de um ciclo de aperto monetário.
- **Reação operacional:**
  - **Nenhuma entrada contrária (`Standby / No Signal`):** Com o *Z-Score Log* abaixo de **+2,0σ**, o modelo bloqueia a abertura de posições vendidas em volatilidade ou compradas contra a tendência de baixa do índice.
- **Resultado da operação:**
  - **O filtro evitou entradas prematuras contra a tendência:**
    - **Ponta VIX:** Não gerou sinal falso de venda durante uma escalada sustentada de volatilidade.
    - **Ponta US500:** Evitou comprar o índice no meio de uma tendência direcional de queda antes da estabilização.

### Case 3: A Crise Bancária Regional dos EUA — SVB e Signature Bank (Março – Abril de 2023)

<p align="center">
  <img src="./images/images_vixsp/case3.jpeg" alt="Case 3 - Crise Bancária SVB 2023" width="560" />
</p>

- **Onde estavam os ativos:**
  - **S&P 500 (`US500`):** Negociava na faixa de ~4.050 pontos no início de março, recuou com o colapso do Silicon Valley Bank (SVB) e marcou **3.862** no dia do gatilho (`Entry`, em 13 de março). Na saída (`Exit`, em 21 de março), recuperou-se para **4.006**.
  - **Volatilidade (`VIX`):** Estava comportado abaixo de 20,0 pontos no início do mês, saltou com o temor de contágio bancário para **25,1** no dia do gatilho (`Entry`), atingiu pico de fechamento em **25,8** (`Peak: 25.8`) logo em seguida e recuou para **21,4** na saída (`Exit`).
- **Leitura do indicador:**
  - Em 13 de março de 2023, a linha secundária (**Z-Score Retornos**) disparou e a linha principal (**Z-Score Log**) rompeu a banda superior de **+2,0σ**, marcando **+2,05σ** (`Trigger ON`) e ativando a **Trava de Regime**.
  - Mesmo com as oscilações do *Z-Score Retornos* nos pregões seguintes durante as réplicas do Credit Suisse na Europa, a trava manteve o sinal estrutural ativo até 21 de março, quando o *Z-Score Log* cruzou abaixo do alvo de **+0,5σ**, marcando **+0,31σ** (`Unlock / Exit`).
- **Interpretação:**
  - O mercado de opções precificou um risco sistêmico generalizado (VIX saltando a **25,1** e pico de **25,8**), enquanto o S&P 500 permaneceu relativamente resiliente em **3.862**, caracterizando **excesso localizado de prêmio de risco** e assimetria favorável à reversão.
- **Reação operacional:**
  - **Abertura (`Entry`):** Entrar **vendido em volatilidade (Short VIX)** em **25,1** e/ou **comprado em S&P 500 (Long US500)** em **3.862**, buscando o destravamento abaixo de **+0,5σ**.
  - **Encerramento (`Exit`):** Zerar ambas as pontas no cruzamento abaixo de **+0,5σ** (**+0,31σ**).
- **Resultado da operação:**
  - **Operação vencedora nas duas pontas:**
    - **Ponta VIX (Short):** Após testar **25,8**, o VIX recuou de **25,1** para **21,4** (**-14,7%** de compressão na volatilidade).
    - **Ponta US500 (Long):** O índice subiu de **3.862** para **4.006** (**+3,73%** de valorização até o encerramento).

### Case 4: O Desmonte do Carry Trade do Iene e o Choque do BoJ (Julho – Agosto de 2024)

<p align="center">
  <img src="./images/images_vixsp/case4.jpeg" alt="Case 4 - Carry Trade Iene 2024" width="560" />
</p>

- **Onde estavam os ativos:**
  - **S&P 500 (`US500`):** Vinha de máximas históricas acima de 5.660 pontos em julho, iniciou a primeira perna de realização na rotação de tecnologia marcando **5.505** no dia do gatilho (`Entry`, em 18 de julho) e aprofundou a queda no início de agosto com a alta de juros do Banco do Japão (BoJ) até testar a mínima próxima de **5.180 pontos**. Na saída (`Exit`, em 9 de agosto), recuperou-se parcialmente para **5.337**.
  - **Volatilidade (`VIX`):** Saía de um regime de extrema calmaria (faixa de 13,5–14,5 pontos na primeira quinzena de julho), saltou para **15,9** no dia do gatilho (`Entry`), disparou até o pico de fechamento de **30,9** (`Peak: 30.9`) no auge do desmonte do *carry trade* do iene e recuou para **19,0** na saída (`Exit`).
- **Leitura do indicador:**
  - Em 18 de julho de 2024, a primeira aceleração do VIX a partir de uma base muito comprimida levou a linha principal (**Z-Score Log**) a romper a banda superior de **+2,0σ**, marcando **+2,35σ** (`Trigger ON`) e ativando a **Trava de Regime**.
  - Com o encadeamento do choque exógeno do BoJ no início de agosto, o *Z-Score Log* escalou até acima de **+12,0σ** enquanto a trava manteve o sinal bloqueado contra encerramentos prematuros, destravando apenas em 9 de agosto ao cruzar abaixo de **+0,5σ**, em **-0,35σ** (`Unlock / Exit`).
- **Interpretação:**
  - Diferente de choques pontuais, este episódio combinou um **gatilho antecipado** (saída abrupta de um regime de volatilidade ultra-comprimida em julho) seguido por um **evento de cauda macroeconômico** (choque do BoJ em agosto), exigindo dimensionamento conservador de margem para atravessar a expansão de volatilidade até a normalização.
- **Reação operacional:**
  - **Abertura (`Entry`):** Entrada **vendida em volatilidade (Short VIX)** em **15,9** e/ou **comprada em S&P 500 (Long US500)** em **5.505** no primeiro rompimento de **+2,0σ**.
  - **Encerramento (`Exit`):** Encerramento apenas quando o *Z-Score Log* retornou abaixo de **+0,5σ** (**-0,35σ**), evitando zerar no pior momento do pânico (VIX em 30,9).
- **Resultado da operação:**
  - **Operação encerrada com perda controlada após atravessar evento de cauda:**
    - **Ponta VIX (Short):** Apesar de capturar a queda forte desde o pico de **30,9** até **19,0**, o encerramento ficou acima da entrada em **15,9** (**+19,5%** de alta na volatilidade).
    - **Ponta US500 (Long):** Após defender a mínima próxima de **5.180 pontos**, o índice fechou a operação em **5.337**, ainda abaixo da entrada em **5.505** (**-3,05%**).

### Case 5: O Choque Tarifário e a Escalada Comercial (Fevereiro – Maio de 2025)

<p align="center">
  <img src="./images/images_vixsp/case5.jpeg" alt="Case 5 - Choque Tarifário Liberation Day 2025" width="560" />
</p>

- **Onde estavam os ativos:**
  - **S&P 500 (`US500`):** Vinha das máximas acima de 6.110 pontos no fim de fevereiro e iniciou o ciclo de realização tarifária marcando **5.864** no primeiro gatilho (`Entry`, em 3 de março) e **5.765** na saída (`Exit`, em 7 de março). Na segunda perna do choque comercial (início de abril), o índice aprofundou a queda até a mínima próxima de **4.970 pontos**, antes de se recuperar totalmente para a região de **5.950 pontos** em maio.
  - **Volatilidade (`VIX`):** Subiu de ~17 pontos no fim de fevereiro para **20,2** no primeiro gatilho (`Entry`), testou **21,8** (`Peak: 21.8`) e encerrou a primeira operação em **21,1** (`Exit`). Durante o auge das tarifas recíprocas em abril, o VIX saltou até o pico de fechamento próximo de **33,5 pontos**, recuando gradualmente de volta para a faixa de **19,0–19,5 pontos** em maio.
- **Leitura do indicador:**
  - No início de março de 2025, a primeira aceleração da volatilidade levou a linha principal (**Z-Score Log**) a romper a banda superior de **+2,0σ**, marcando **+2,18σ** (`Trigger ON`) e ativando a **Trava de Regime**.
  - A trava permaneceu ativa por 4 pregões até 7 de março, quando o *Z-Score Log* recuou abaixo do alvo de **+0,5σ**, fechando em **-0,08σ** (`Unlock / Exit`). Nas semanas seguintes, o indicador ainda registrou uma compressão negativa em meados de março e um novo rompimento acima de **+2,0σ** durante o pânico tarifário de abril, normalizando definitivamente abaixo de **+0,5σ** na segunda metade de abril.
- **Interpretação:**
  - O episódio ilustra uma **onda de choque comercial em múltiplos estágios**: o gatilho inicial de março capturou a primeira reprecificação abrupta do risco tarifário antes da realização direcional mais profunda do S&P 500, enquanto o segundo rompimento acima de **+2,0σ** em abril sinalizou o pico de estresse que antecedeu a recuperação estrutural de maio.
- **Reação operacional:**
  - **Abertura (`Entry`):** No primeiro rompimento de **+2,0σ**, montar posição **vendida em volatilidade (Short VIX)** em **20,2** e/ou **comprada em S&P 500 (Long US500)** em **5.864**.
  - **Encerramento (`Exit`):** Zerar ambas as pontas assim que o *Z-Score Log* cruzou abaixo de **+0,5σ** (**-0,08σ**), antes da aceleração baixista seguinte do índice.
- **Resultado da operação:**
  - **O destravamento rápido limitou o risco direcional antes da queda mais forte de março:**
    - **Ponta VIX (Short):** Encerrada praticamente no empate técnico, com o VIX passando de **20,2** para **21,1** (**+4,5%**).
    - **Ponta US500 (Long):** Encerrada com recuo controlado de **5.864** para **5.765** (**-1,69%**), protegendo a carteira antes da queda até a região de **4.970 pontos** em abril (onde o novo sinal acima de **+2,0σ** capturaria a reversão principal).

### Case 6: O Choque de Semicondutores e Liquidação em Tecnologia (Novembro de 2026)

<p align="center">
  <img src="./images/images_vixsp/case6.jpeg" alt="Case 6 - Choque Semicondutores Novembro 2026" width="560" />
</p>

- **Onde estavam os ativos:**
  - **S&P 500 (`US500`):** Vinha operando próximo de **`7.689`** pontos no início de novembro de 2026 e sofreu queda de **`-4,36%`** em um único pregão (`05/11/2026`), fechando em **`7.353,73`** após tombo de ~`12%` no setor de semicondutores, e estendeu o movimento até a mínima de fechamento de **`7.185,40`** em `20/11/2026`. Na saída (`02/12/2026`), recuperou-se para **`7.415,20`**.
  - **Volatilidade (`VIX`):** Estava comprimida em **`16,61`** (`04/11/2026`), saltou **`+69,7%`** em um único dia para fechar a **`28,18`** no dia do gatilho (`05/11/2026`) e atingiu o pico de fechamento de **`35,89`** em `20/11/2026` (com máxima intradiária de `40,03`). Na saída (`02/12/2026`), recuou para **`18,38`**.

- **O que o indicador mostrou:**
  - Em **05/11/2026**, a linha secundária (**Z-Score Retornos**) disparou para **`+5,42σ`** (impulsionada por um dos maiores saltos percentuais diários do VIX desde 1990) e a linha principal (**Z-Score Log**) rompeu a banda superior de **`+3,0σ`**, fechando em **`+3,54σ`** e ativando a **Trava de Regime**.
  - Durante a segunda onda de realização em meados de novembro (`19`–`20/11/2026`), o *Z-Score Log* atingiu **`+4,18σ`** e manteve a **Trava de Regime** ativa por **18 pregões**, impedindo o encerramento prematuro quando o *Z-Score Retornos* (linha tracejada) caiu abaixo de `0,0σ` na semana seguinte ao choque inicial.
  - Em **02/12/2026**, o *Z-Score Log* cruzou para baixo o alvo de **`+0,5σ`** (fechando em **`+0,43σ`**), encerrando a trava.

- **Como interpretamos:**
  - O evento representou um **choque de concentração setorial e ajuste de *valuation* em *Big Techs*/semicondutores**, onde a corrida por proteção em opções de curto prazo inflou o VIX de `16,61` para `28,18` (e depois `35,89`) sem ruptura macroeconômica sistêmica.

- **Qual seria a reação operacional:**
  - **Abertura (05/11/2026):** Entrar **vendido em volatilidade (Short VIX)** no fechamento em `28,18` e/ou **comprado em S&P 500 (Long US500)** em `7.353,73`, mantendo reserva de margem para eventual repique de volatilidade no vencimento de opções de novembro (`20/11`).
  - **Encerramento (02/12/2026):** Zerar ambas as pontas no destravamento em **`+0,43σ`**.

- **A reação se concretizou?**
  - **Sim, em ambas as pontas (após teste intermediário na terceira semana de novembro):**
    - **Ponta VIX (Short):** **Concretizou-se com ampla folga** — após testar `35,89` em `20/11/2026`, o VIX colapsou para `18,38` na saída (**`-34,8%`** de queda sobre o ponto de entrada).
    - **Ponta US500 (Long):** **Concretizou-se** — o índice subiu de `7.353,73` para `7.415,20` (**`+0,84%`** de valorização líquida no encerramento da trava).

### Case 7: Regime de Baixíssima Volatilidade e Rali Contínuo (Maio – Julho de 2024)

<p align="center">
  <img src="./images/images_vixsp/case7.jpeg" alt="Case 7 - Baixíssima Volatilidade 2024" width="560" />
</p>

- **Onde estavam os ativos:**
  - **S&P 500 (`US500`):** Em tendência de alta consistente e baixa amplitude diária, avançando desde ~5.025 pontos no início de maio até marcar **5.475** no dia do gatilho (`Entry`, em 17 de junho). Na saída (`Exit`, em 1º de julho), fechou praticamente estável em **5.472**, antes de estender o rali até a máxima próxima de **5.665 pontos** em meados de julho.
  - **Volatilidade (`VIX`):** Operou continuamente comprimida na faixa de **13,3–14,5 pontos** durante quase toda a janela, marcando **14,2** no dia do gatilho (`Entry`), atingindo pico de fechamento de **14,8** (`Peak: 14.8`) logo em seguida e recuando para **13,9** na saída (`Exit`).
- **Leitura do indicador:**
  - Com o desvio padrão da regressão muito comprimido pela baixa volatilidade realizada do período, a leve expansão do VIX de ~13,7 para **14,2** em 17 de junho levou a linha principal (**Z-Score Log**) a romper a banda superior de **+2,0σ**, marcando **+2,16σ** (`Trigger ON`) e ativando a **Trava de Regime**.
  - A trava sustentou o sinal por 10 pregões mesmo com a linha secundária (*Z-Score Retornos*) oscilando abaixo de zero, destravando em 1º de julho quando o *Z-Score Log* cruzou abaixo de **+0,5σ**, marcando **-0,06σ** (`Unlock / Exit`).
- **Interpretação:**
  - Este caso demonstra a **sensibilidade adaptativa** do indicador em regimes de calmaria extrema: como a volatilidade de fundo era muito baixa, até mesmo um pequeno prêmio de risco adicional no VIX (**14,2** → **14,8**) com o S&P 500 firme em tendência de alta foi identificado como excesso relativo de prêmio.
- **Reação operacional:**
  - **Abertura (`Entry`):** Entrar **vendido em volatilidade (Short VIX)** em **14,2** e/ou **comprado em S&P 500 (Long US500)** em **5.475** no rompimento de **+2,0σ**.
  - **Encerramento (`Exit`):** Zerar ambas as pontas no destravamento abaixo de **+0,5σ** (**-0,06σ**), em 1º de julho.
- **Resultado da operação:**
  - **Operação positiva na volatilidade e neutra no índice, com baixo risco direcional:**
    - **Ponta VIX (Short):** Após testar **14,8**, o VIX recuou de **14,2** para **13,9** (**-2,11%** de compressão direta, somada ao carrego positivo durante os 10 pregões da trava).
    - **Ponta US500 (Long):** O índice encerrou praticamente no zero a zero, variando de **5.475** para **5.472** (**-0,05%**), mantendo-se alinhado à tendência primária de alta.

### Case 8: Regime Normal e Pullback Ordenado (Agosto – Outubro de 2023)

<p align="center">
  <img src="./images/images_vixsp/case8.jpeg" alt="Case 8 - Regime Normal de Mercado 2023" width="560" />
</p>

- **Onde estavam os ativos:**
  - **S&P 500 (`US500`):** Iniciou agosto próximo de 4.575 pontos, sofreu um *pullback* agudo até marcar **4.365** no dia do gatilho (`Entry`, em 17 de agosto) e repicou rapidamente para **4.463** na saída (`Exit`, em 23 de agosto). Entre setembro e outubro, o índice entrou em correção ordenada até a região de **4.115 pontos** sem novos saltos abruptos.
  - **Volatilidade (`VIX`):** Saiu de ~14,8 pontos para **18,8** no dia do gatilho (`Entry`, marcando também a máxima da operação em **18,8**), recuou para **16,9** no encerramento (`Exit`) e, nos dois meses seguintes, escalou de forma gradual e comportada até a faixa de **20,5–21,0 pontos**.
- **Leitura do indicador:**
  - Em 17 de agosto de 2023, o avanço rápido do VIX frente ao recuo pontual do S&P 500 levou a linha principal (**Z-Score Log**) a romper a banda superior de **+2,0σ**, marcando **+2,27σ** (`Trigger ON`) e ativando a **Trava de Regime**.
  - A trava permaneceu ativa por apenas 4 pregões, destravando em 23 de agosto quando o *Z-Score Log* cruzou abaixo do alvo de **+0,5σ**, fechando em **+0,28σ** (`Unlock / Exit`). Durante toda a queda gradual do S&P 500 entre setembro e outubro, o *Z-Score Log* permaneceu **totalmente contido abaixo de `+2,0σ`** (mesmo com picos isolados do *Z-Score Retornos*), bloqueando novas entradas contrárias.
- **Interpretação:**
  - Este caso reúne os dois comportamentos clássicos de um **regime normal com *pullback***: primeiro, o modelo captura cirurgicamente uma distorção curta de volatilidade em agosto (**+2,27σ**); depois, quando o mercado entra em tendência ordenada de baixa entre setembro e outubro com o VIX oscilando proporcionalmente na faixa de **15–21 pontos**, a regressão absorve o movimento e **não dispara falsos sinais de fundo**.
- **Reação operacional:**
  - **Abertura (`Entry`):** No rompimento de **+2,0σ** em 17 de agosto, montar posição **vendida em volatilidade (Short VIX)** em **18,8** e/ou **comprada em S&P 500 (Long US500)** em **4.365**.
  - **Encerramento (`Exit`) e postura seguinte:** Zerar ambas as pontas em **23 de agosto** no destravamento abaixo de **+0,5σ** (**+0,28σ**) e permanecer em **Standby** durante a correção ordenada de setembro–outubro.
- **Resultado da operação:**
  - **Operação vencedora nas duas pontas no *pullback* de agosto e proteção total na queda seguinte:**
    - **Ponta VIX (Short):** O VIX recuou de **18,8** para **16,9** (**-10,1%** de compressão em 4 pregões).
    - **Ponta US500 (Long):** O índice subiu de **4.365** para **4.463** (**+2,25%** de valorização), encerrando a posição comprada antes da tendência de baixa até **~4.115 pontos** em outubro.

## 3. Visão Consolidada: Regimes de Volatilidade e Gamma Exposure (2020–2026)

**Parte 1 (Cases 1–4):** Case 1 (*Pre-Election Shock* — Out/2020), Case 2 (*Fed Shock* — Jan–Fev/2022), Case 3 (*SVB Crisis* — Mar–Abr/2023) e Case 4 (*Yen Carry* — Jul–Set/2024).

![Visão Consolidada Parte 1 (Cases 1–4) com Escalas Individuais e GEX](./images/images_vixsp/consolidated_part1_cases1_4_v510.jpeg)

**Parte 2 (Cases 5–8):** Case 5 (*Tariffs & Vol Shock* — Fev–Mai/2025), Case 6 (*Tech Shock* — Out–Dez/2026), Case 7 (*Low Vol* — Mai–Jul/2024) e Case 8 (*Normal / Pullback* — Ago–Out/2023).

![Visão Consolidada Parte 2 (Cases 5–8) com Escalas Individuais e GEX](./images/images_vixsp/consolidated_part2_cases5_8_v510.jpeg)

- **Relação Estrutural com o Net Gamma Exposure (`GEX`):**
  - Nos episódios de ruptura abrupta (**Cases 1, 3, 4, 5 e 6**), o rompimento da banda de **±2,0σ** no *Z-Score Log* coincide com a transição do mercado abaixo do *Zero Gamma Flip* (`0B`) para regimes de **Gamma Negativo (`-GEX`, atingindo de `-$8.8B` a `-$12.8B`)**, nos quais o *hedging* pró-cíclico dos formadores de mercado amplifica as oscilações do VIX em relação ao S&P 500.
  - À medida que o fluxo de opções se recompõe e o *GEX* retorna ao território positivo (**`+GEX`**), a volatilidade implícita comprime e o *Z-Score Log* converge de volta para a faixa de destravamento (**±0,5σ**).
  - Já em movimentos direcionais gradualmente absorvidos (**Case 2**) ou em ambientes predominantemente em **`+GEX`** (**Cases 7 e 8**), o indicador filtra ruídos proporcionais e atua apenas em descolamentos pontuais de prêmio de risco.

> **Nota Metodológica (Controle de Viés de Retrovisor / *Look-Ahead Bias*):**
> Os oito recortes acima são **estudos de caso ilustrativos de regime** organizados em duas matrizes comparativas (`Cases 1–4` e `Cases 5–8`) com escalas individuais por coluna. As linhas tracejadas verticais **não representam fundos ou topos acertados *a posteriori***, mas sim o **primeiro cruzamento em tempo real (`1st Crossing` além de `±2,0σ`)** do *Z-Score Log* durante o desenvolvimento de cada janela — evidenciando o calor (*drawdown*) intermediário enfrentado antes da estabilização e do encerramento (`Exit` em `±0,5σ`). Este painel ilustra a mecânica estrutural do indicador frente ao *Gamma Exposure* (`GEX`), não substituindo um *backtest walk-forward* contínuo sobre toda a série histórica.

### Síntese Estrutural: O Gatilho em Tempo Real vs. O Regime de Gamma (`GEX`)

Ao alinhar os **8 eventos do estudo** com o **4º painel de Net Gamma Exposure (`GEX`) dos *Market Makers*** (veja mais sobre o GEX [aqui](https://www.insiderfinance.io/resources/the-ultimate-guide-to-gamma-exposure-gex)), observam-se três dinâmicas fundamentais:

1. **O Primeiro Cruzamento (`1st Crossing ±2,0σ`) Ocorre na Aceleração, Não no Extremo:**
   - Em choques agudos (**Case 1 — Out/2020**, **Case 3 — Mar/2023**, **Case 4 — Jul–Ago/2024** e **Case 5 — Fev–Mai/2025**), o indicador rompe `±2,0σ` no **início ou meio da reprecificação** (ex.: no **Case 4**, o gatilho dispara em `US500 5.505` e `VIX 15,9` em 18 de julho, semanas antes do fundo próximo de `5.180` e do pico de `30,9` do VIX no choque do BoJ em agosto).
   - Operar a reversão imediata no primeiro cruzamento sem dimensionamento adequado de margem expõe a carteira ao calor (*drawdown*) intermediário enquanto o mercado permanecer em **Gamma Negativo (`-GEX`)**.

2. **Por que a Trava de Regime é Necessária sob Gamma Negativo (`-GEX`):**
   - Nos choques agudos (**Cases 1, 3, 4, 5 e 6**), o rompimento de `±2,0σ` coincide com a passagem do mercado abaixo do *Zero Gamma Flip* (`0B`) para território de **Gamma Negativo (`-GEX`, atingindo de `-$8.8B` a `-$12.8B`)**. Sob `-GEX`, o *delta-hedge* dos *dealers* torna-se pró-cíclico (vendem futuros na queda e compram na alta), amplificando a volatilidade.
   - A **Trava de Regime** impede que o modelo encerre a leitura de estresse prematuramente durante repiques técnicos, aguardando que o *Z-Score Log* retorne até a faixa de **`±0,5σ`** — momento que converge estruturalmente com a recomposição do `GEX` de volta para a zona positiva (`+GEX`).

3. **Filtragem de Ruído e Precisão Pontual sob Gamma Positivo (`+GEX`) e Correções Ordenadas:**
   - Quando a inclinação do mercado é gradual e absorvida pela regressão (**Case 2 — Jan–Fev/2022**, `No Trigger` com máxima de `+0,71σ`) ou quando o posicionamento dos *dealers* permanece predominantemente em **Gamma Positivo (`+GEX`)** amortecendo as oscilações diárias (**Cases 7 e 8**), o indicador evita entradas prematuras contra a tendência (como na queda gradual do S&P 500 entre setembro e outubro no **Case 8**).
   - Nesses ambientes calmos, o gatilho de `+2,0σ` atua apenas em descolamentos curtos e pontuais de prêmio de risco (**+2,16σ** no **Case 7** e **+2,27σ** no **Case 8**), encerrando rapidamente ao cruzar abaixo de **`+0,5σ`**.

## 💻 Código-Fonte do Indicador (MQL5 / MetaTrader 5)

Quer testar a engenharia por trás deste estudo diretamente no seu terminal? O código-fonte completo do indicador **`ZScore_Residuo_Final.mq5`** — implementado com atualização incremental em tempo constante **$O(1)$**, painel estatístico em tempo real ($\beta$, $\alpha$ e $R^2$) e a **Trava de Regime** — está disponível gratuitamente para estudo e replicação no meu repo do MQL5:

![Indicador ZScore_Residuo_Final no MetaTrader 5](./images/images_vixsp/chart_mt5.png)

👉 **[Acessar o repositório dos indicadores MQL5 no Algo Forge (pasta zscore_daily)](https://forge.mql5.io/matheusbanos/mql5/src/branch/main/zscore_daily)**

* **Principais recursos já implementados no script:**
  * Cálculo simultâneo das duas camadas (*Nível Log* + *Retornos*) com ajuste automático de pregões por *timeframe* (`M15`, `H1`, `H4`, `D1`).
  * Parâmetros configuráveis de janela (`30`, `60`, `90` ou `120` dias) e limiar de ativação da trava (`nivel_trava = 2.0σ`).
  * Painel dinâmico no canto superior direito exibindo o Z-Score atual, inclinação ($\beta$), intercepto ($\alpha$) e coeficiente de determinação ($R^2$) de cada regressão.

## APÊNDICE-A:
### Nota de Revisão Metodológica (v5.30, 10-12-26): Evolução da Trava Fixa para a Trava Elástica (MMA-02)

Para manter a reprodutibilidade histórica deste estudo, o repositório agora disponibiliza duas versões do indicador na pasta `zscore_daily`: a implementação original com trava binária (`zScore_daily_Prop_trava-fixa_v5.10.mq5`) e a evolução com trava contínua (`zScore_daily_Prop_trava-elastica_v5.30.mq5`).

### A1. Por Que Substituir a Trava Fixa?

Na versão `v5.10`, a **Trava Fixa** operava como uma chave binária (`ON/OFF`): ao cruzar $\pm 2.0\sigma$, congelava instantaneamente a média ($\mu_L$) e o desvio-padrão ($\sigma_L$) pré-choque até o retorno a $\pm 0.5\sigma$. Embora protegesse a escala contra contaminação pelo pânico, esse bloqueio rígido gerava duas limitações práticas:
- **Descontinuidade na destrava:** O retorno ao modo móvel em $\pm 0.5\sigma$ produzia um degrau abrupto na curva caso a janela móvel já tivesse se deslocado durante uma crise longa.
- **Rigidez binária:** Choques intermediários logo abaixo do gatilho (próximos a $1.8\sigma$) não recebiam nenhuma proteção de inércia, enquanto qualquer rompimento acima de $\pm 2.0\sigma$ sofria congelamento total imediato.


### A2. Como Funciona a Trava Elástica (Modelo Físico MMA-02)

Na versão `v5.30`, o congelamento binário foi substituído por um sistema físico **Massa-Mola-Amortecedor criticamente amortecido (MMA-02)** em tempo constante $O(1)$:

1. **Regressão Linear Móvel Contínua (OLS):** Os parâmetros $\alpha_{L,t}$ e $\beta_{L,t}$ continuam sendo atualizados a cada barra via somas deslizantes, mantendo o resíduo $\varepsilon_{L,t}$ sempre ajustado à elasticidade corrente entre US500 e VIX.
2. **Rigidez Elástica Variável ($k_t$):** Conforme a razão de estresse $r_t$ se aproxima do nível de referência (`nivel_trava` = $2.0\sigma$), a constante de mola $k_t$ reduz suavemente entre `mma_k_max` ($0.080$) e `mma_k_min` ($0.002$) segundo o expoente de curvatura $p$ (`mma_expoente` = $2.0$):

   $$r_t = \min\left(1.0,\; \frac{|Z_{\text{log, raw}}|}{Z_{\text{trava}}}\right), \qquad k_t = k_{\min} + (k_{\max} - k_{\min}) \cdot (1 - r_t)^p$$

3. **Inércia com Amortecimento Crítico ($c_t$):** A média ($\tilde{\mu}_t$) e o desvio-padrão ($\tilde{\sigma}_t$) passam a se mover com inércia e amortecimento crítico ($c_t = 2\sqrt{k_t}$), eliminando oscilações e *overshoot*:

<p align="center">$$v_{\mu, t} = v_{\mu, t-1} + k_t(\mu_t - \tilde{\mu}_{t-1}) - c_t v_{\mu, t-1}, \qquad \tilde{\mu}_t = \tilde{\mu}_{t-1} + v_{\mu, t}$$</p>

<p align="center">$$v_{\sigma, t} = v_{\sigma, t-1} + k_t(\sigma_t - \tilde{\sigma}_{t-1}) - c_t v_{\sigma, t-1}, \qquad \tilde{\sigma}_t = \max\left(10^{-12},\; \tilde{\sigma}_{t-1} + v_{\sigma, t}\right)$$</p>

### A3. Efeito Prático no Gráfico e Comparação entre Versões

| Característica | Trava Fixa (`v5.10`) | Trava Elástica MMA-02 (`v5.30`) |
| :--- | :--- | :--- |
| **Mecanismo de Atuação** | Chave binária (`ON` em $\ge 2.0\sigma$, `OFF` em $\le 0.5\sigma$). | Contínuo e proporcional ao nível de estresse ($r_t \in [0, 1]$). |
| **Em Regime Calmo ($r_t \to 0$)** | Segue a janela móvel sem filtro. | Alta rigidez ($k_t \approx 0.080$), acompanhando a janela móvel sem atraso perceptível. |
| **Durante Choque Agudo ($r_t \to 1$)** | Congelamento total instantâneo ($\mu_{lock}, \sigma_{lock}$). | Baixa rigidez ($k_t \to 0.002$), conferindo alta inércia para impedir a contaminação pelo pânico. |
| **Transição de Saída** | Degrau discreto ao cruzar $\pm 0.5\sigma$. | Recuperação suave e sem saltos artificiais conforme o resíduo normaliza. |
| **Alinhamento com GEX** | Excelente para gatilhos pontuais. | Mais aderente à transição gradual de volta ao regime de **Gamma Positivo (+GEX)**. |

<br>

![Comparativo Case 5: Trava Fixa Binária (v5.10) vs. Trava Elástica MMA-02 (v5.30)](./images/images_vixsp/comparativo_case5_v510_vs_v530.jpeg)

- **Leitura comparativa no gráfico (Fevereiro – Maio de 2025):**
  - **Trava Fixa (`v5.10`, esquerda):** Dispara no primeiro rompimento pontual acima de `+2.0σ` em 3 de março (`Entry: 5,864` / `VIX: 20.2` / `+2.18σ`) e encerra 4 pregões depois (`Exit: 5,765` / `VIX: 21.1` / `-0.08σ`).
  - **Trava Elástica MMA-02 (`v5.30`, direita):** O amortecimento contínuo absorve a oscilação inicial de março (mantendo o pico positivo abaixo de `+2.0σ`) e captura a compressão negativa subsequente (`-3.09σ`, `Entry: 5,592` / `VIX: 22.0`), acompanhando a queda do VIX até a mínima de `18.1` antes do destravamento suave (`Target Exit: +0.70σ`) durante a virada de regime no início de abril.

<br>

## 4. Referências Bibliográficas e Metodológicas
1. **Engle, R. F., & Granger, C. W. J. (1987).** *Co-integration and Error Correction: Representation, Estimation, and Testing*. Econometrica, 55(2), 251–276. *(Fundamentação econométrica para regressão de séries não-estacionárias em nível e análise de estacionariedade dos resíduos).*
2. **Whaley, R. E. (2009).** *Understanding the VIX*. The Journal of Portfolio Management, 35(3), 98–105. *(Estrutura matemática do índice VIX, relação assimétrica com os retornos do S&P 500 e comportamento de reversão à média).*
3. **Cboe Exchange, Inc. (2024).** *Cboe Volatility Index® (VIX®) Mathematics Methodology*. Chicago Board Options Exchange. *(Especificação oficial do cálculo da volatilidade implícita a 30 dias via strip de opções SPX).*
4. **Heston, S. L. (1993).** *A Closed-Form Solution for Options with Stochastic Volatility with Applications to Bond and Currency Options*. The Review of Financial Studies, 6(2), 327–343. *(Modelagem de volatilidade estocástica e reversão à média da variância).*
5. **Barbon, A., & Buraschi, A. (2021).** *Gamma Fragility*. SSRN Electronic Journal / Imperial College Business School. *(Impacto acadêmico do posicionamento líquido de Gamma Exposure — GEX — dos formadores de mercado na amplificação ou supressão da volatilidade intradiária).*
6. **SqueezeMetrics. (2017).** *The Implied Order Book: Gamma Exposure (GEX) and Dark Pool Index (DIX) Whitepaper*. *(Metodologia aplicada para estimação do Net Gamma Exposure — GEX — e mapeamento do Zero Gamma Flip nos painéis consolidados).*
7. **Pardo, R. (2008).** *The Evaluation and Optimization of Trading Strategies* (2nd ed.). John Wiley & Sons. *(Metodologia de validação fora da amostra e Walk-Forward Analysis — WFA — para mitigação de overfitting e look-ahead bias).*
8. **Ogata, K. (2010).** *Modern Control Engineering* (5th ed.). Prentice Hall. *(Equacionamento de sistemas dinâmicos de segunda ordem com amortecimento crítico aplicados na Trava Elástica MMA-02 do Apêndice A).*

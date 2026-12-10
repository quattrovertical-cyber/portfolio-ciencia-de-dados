# Ecossistema Quantitativo GEX & DIX para MetaTrader 5

Conjunto integrado de **2 Serviços Coletores** e **2 Indicadores Visuais** nativos em MQL5 para monitoramento do **Regime de Gama (Gamma Exposure — GEX)**, **Níveis Institucionais de Opções (Cboe SPX)** e **Fluxo Oculto de Institucionais (Dark Pool Index — DIX / SqueezeMetrics)** diretamente no terminal MetaTrader 5.

---

## 1. Arquitetura do Sistema

Como o MetaTrader 5 bloqueia requisições externas (`WebRequest`) dentro de indicadores por segurança, o sistema utiliza o padrão **Coletor em Segundo Plano (Service) + Leitor Visual (Indicator)** comunicando-se via pasta compartilhada (`Common\Files`):

| Camada | Arquivo MQL5 | Pasta no MT5 | Função |
| :--- | :--- | :--- | :--- |
| **Coletor Macro Diário** | `SqueezeMetrics_Updater.mq5` | `MQL5\Services\` | Baixa o histórico diário (`2011` até hoje) da SqueezeMetrics e grava `SqueezeMetrics_DIX.csv`. |
| **Indicador Histórico** | `SqueezeMetrics_GEX_DIX.mq5` | `MQL5\Indicators\` | Lê `SqueezeMetrics_DIX.csv` e plota em subjanela o histograma histórico de **GEX** e a curva do **DIX**. |
| **Coletor Intradiário Cboe** | `Cboe_GEX_Updater.mq5` | `MQL5\Services\` | Baixa a cadeia de opções `_SPX.json` da Cboe, filtra vencimentos curtos (`max_dte_dias`), calcula *Gamma Flip* e *Walls*, e grava `Cboe_SPX_Levels.csv`. |
| **Indicador de Gráfico** | `Cboe_GEX_Chart.mq5` | `MQL5\Indicators\` | Lê `Cboe_SPX_Levels.csv` e desenha no gráfico principal as **7 linhas institucionais**, o **painel de regime** e o **perfil lateral de barras por strike**. |

---

## 2. Fundamentos: O que é GEX e DIX?

#### 2.1. Gamma Exposure (GEX)
O **GEX** mede quanto os *Market Makers* (formadores de mercado de opções) precisam comprar ou vender do índice à vista (`SPX` / `US500`) para manter suas carteiras neutras (*Delta Hedging*) a cada variação de `1%` no preço:

$$\text{GEX}_{\text{contrato}} = \Gamma \times \text{Open Interest} \times 100 \times \text{Spot}^2 \times 0,01$$

* **Regime de Gama Positivo (`GEX > 0` — Mercado Amortecido):**
  * Os *dealers* estão comprados em Gama: **vendem quando o mercado sobe** e **compram quando o mercado cai**.
  * **Efeito prático:** Comprime a volatilidade realizada, freia rompimentos e favorece operações de **reversão à média** entre suportes e resistências.
* **Regime de Gama Negativo (`GEX < 0` — Mercado Acelerado):**
  * Os *dealers* estão vendidos em Gama: **compram quando o mercado sobe** e **vendem quando o mercado cai**.
  * **Efeito prático:** Amplifica a volatilidade, gera movimentos direcionais explosivos (*trend days*) e aumenta o risco de *spikes* no VIX.

#### 2.2. Dark Pool Index (DIX)
O **DIX** (calculado pela SqueezeMetrics) mede o percentual do volume institucional executado fora das bolsas públicas (*Dark Pools*) que representa **compra líquida dos formadores de mercado**:
* **Referência central:** **`45,0%`**.
* Valores acima de `45%`–`48%` indicam forte acumulação institucional oculta; valores abaixo de `42%`–`44%` indicam apetite comprador fraco.

#### 2.3. A Mecânica do *Delta Hedging* e o Artigo Fundador

O conceito moderno de **Gamma Exposure (GEX)** aplicado à microestrutura do S&P 500 foi introduzido e formalizado no artigo-mãe da **SqueezeMetrics**, *"Gamma Exposure (GEX)"* (2017, atualizado em 2020), que demonstrou empiricamente como o rebalanceamento obrigatório das carteiras de opções dos *Market Makers* (formadores de mercado) explica a maior parte da variância e da reversão à média do índice à vista — linha de pesquisa consolidada também na literatura acadêmica por **Georgi Dimitrov (2021)** (*"Option Market Makers' Hedging and Stock Market Volatility"*).

#### Como o *Dealer* opera na prática (Compra/Venda de Opções vs. Mercado à Vista)?
O *Market Maker* (*Dealer*) não assume risco direcional: ele fornece liquidez vendendo ou comprando opções para fundos e investidores, e mantém sua carteira **Delta-Neutra ($\Delta_{\text{total}} = 0$)** operando o mercado à vista (`Spot` / contratos futuros `US500`) na direção oposta à variação do seu Delta:

1. **Cenário 1 — O *Dealer* está *Long Gamma* (`+GEX`, ex.: comprou Calls ou Puts dos clientes):**
   * **Quando o mercado SOBE ($\Delta S > 0$):** O Delta positivo do *Dealer* aumenta (ele ganha exposição comprada). Para zerar esse excesso e voltar a ficar neutro, o *Dealer* **VENDE futuros/spot** (`Sell SPOT`).
   * **Quando o mercado CAI ($\Delta S < 0$):** O Delta do *Dealer* cai (ele fica menos comprado / mais vendido). Para neutralizar, o *Dealer* **COMPRA futuros/spot** (`Buy SPOT`).
   * **Resultado:** O *Dealer* **vende na alta e compra na queda**, agindo como um amortecedor que comprime a volatilidade.

2. **Cenário 2 — O *Dealer* está *Short Gamma* (`-GEX`, ex.: vendeu Puts de proteção ou Calls para os clientes):**
   * **Quando o mercado CAI ($\Delta S < 0$):** As *Puts* vendidas pelo *Dealer* ganham Delta negativo rapidamente. Para cobrir essa perda acelerada, o *Dealer* é obrigado a **VENDER futuros/spot** (`Sell SPOT`) enquanto o mercado já está caindo.
   * **Quando o mercado SOBE ($\Delta S > 0$):** As *Calls* vendidas (ou *Puts* que perdem valor) exigem que o *Dealer* **COMPRE futuros/spot** (`Buy SPOT`) enquanto o mercado já está subindo.
   * **Resultado:** O *Dealer* **compra na alta e vende na queda**, alimentando movimentos direcionais explosivos em ambos os sentidos.

<br>
<div align="center">
<b>Figura 1 — Matriz de Posicionamento do <i>Dealer</i> e Gregas (&Delta;, &gamma;, &nu;, &theta;)</b><br>
<img src="images_gex-dix/calls_puts.jpeg" alt="Figura 1"><br>
<small><i><b>Legenda:</b> À esquerda, curvas de variação de Delta e Gama em função do preço à vista (Spot) para posições compradas (Long) e vendidas (Short) em Calls e Puts. À direita, matriz consolidada de sinais das quatro gregas principais e tabela de sensibilidade Vanna (efeito da variação da volatilidade implícita sobre o Delta e a direção obrigatória do hedge no mercado à vista).</i></small>
</div>
<br>

> **Leitura complementar da imagem (Efeito *Vanna*):** Além do preço (*Gamma*), a variação da volatilidade implícita ($\nu$) também força o *Dealer* a ajustar o *hedge*. Quando o mercado sobe e a volatilidade implícita cai ($\nu \searrow$), o Delta de *Puts OTM* vendidas pelo *Dealer* encolhe em direção a zero — obrigando-o a **recomprar futuros/spot (`Buy SPOT`)**, o que reforça ainda mais a sustentação de alta.


## 3. Guia de Instalação Passo a Passo

### Passo 1: Liberar URLs Externas no MetaTrader 5
1. Abra o MetaTrader 5 e pressione **`Ctrl + O`** (ou acesse *Ferramentas → Opções*).
2. Clique na aba **Expert Advisors**.
3. Marque a caixa **"Permitir WebRequest para as URLs listadas"**.
4. Adicione exatamente as duas URLs abaixo (uma por linha):
   * `https://squeezemetrics.com`
   * `https://cdn.cboe.com`
5. Clique em **OK**.

### Passo 2: Salvar e Compilar os Arquivos no MetaEditor
1. No MT5, pressione **`F4`** para abrir o **MetaEditor** (ou **`Ctrl + Shift + D`** para abrir a pasta de dados `MQL5`).
2. Salve os **2 Serviços** na pasta **`MQL5\Services\`**:
   * `SqueezeMetrics_Updater.mq5`
   * `Cboe_GEX_Updater.mq5`
3. Salve os **2 Indicadores** na pasta **`MQL5\Indicators\`**:
   * `SqueezeMetrics_GEX_DIX.mq5`
   * `Cboe_GEX_Chart.mq5`
4. Abra cada um dos 4 arquivos no MetaEditor e pressione **`F7`** para compilar (verifique se o rodapé exibe `0 errors`).

### Passo 3: Iniciar os Serviços Coletores
1. Volte ao MetaTrader 5 e abra a janela **Navegador** (`Ctrl + N`).
2. Expanda o menu **Serviços**.
3. Clique com o botão direito em **`SqueezeMetrics_Updater`** → **Iniciar**.
4. Clique com o botão direito em **`Cboe_GEX_Updater`** → **Iniciar**.
5. Abra a janela **Caixa de Ferramentas** (`Ctrl + T`) → aba **Experts** e confirme as duas mensagens de sucesso:
   * `[SqueezeMetrics] CSV atualizado com sucesso (...) em Common\Files\SqueezeMetrics_DIX.csv`
   * `[CboeGEX] Atualizado! Spot=... | Flip=... | CallWall=... | PutWall=... | NetGEX=...`

> **Importante:** Sempre que você fechar e reabrir o MetaTrader 5, confira no **Navegador → Serviços** se ambos os serviços estão com o ícone verde de execução (`▷`). Caso estejam parados, clique com o botão direito e selecione **Iniciar**.

### Passo 4: Aplicar os Indicadores no Gráfico (`US500`)
1. Abra o gráfico do **`US500`** (preferencialmente em `H1` ou `H4`).
2. Ative o **Deslocamento do Gráfico** na barra superior do MT5 para abrir espaço à direita dos candles.
3. No **Navegador → Indicadores**, arraste **`Cboe_GEX_Chart`** para cima dos candles (gráfico principal).
4. Arraste **`SqueezeMetrics_GEX_DIX`** para o gráfico (ele abrirá automaticamente em uma subjanela inferior).

---

## 4. Dicionário Completo de Parâmetros (`Inputs`)

### 4.1. Serviço `Cboe_GEX_Updater.mq5` (Coletor Intradiário Cboe SPX)

| Parâmetro | Padrão | Descrição Técnica e Efeito Prático |
| :--- | :---: | :--- |
| `arquivo_saida` | `"Cboe_SPX_Levels.csv"` | Nome do arquivo gravado na pasta compartilhada (`Common\Files`). Deve ser idêntico ao configurado no indicador `Cboe_GEX_Chart`. |
| `intervalo_minutos` | `15` | Frequência (em minutos) com que o serviço consulta o servidor da Cboe. Como o feed público da bolsa tem atraso padrão de ~15 min, intervalos menores que `5` min não trazem dados novos. |
| `faixa_strikes_pct` | `0.15` | Filtro de distância de *strikes* em relação ao preço à vista (`Spot ± 15%`). Descarta opções muito fora do dinheiro (*deep OTM*) que têm Gama próximo de zero, acelerando o cálculo. |
| `max_dte_dias` | `7` | **Filtro de maturidade (Days to Expiration):** Considera apenas contratos que vencem nos próximos `N` dias corridos (`0` = soma todos os vencimentos da bolsa). Use **`1` a `2`** para foco *0DTE/intraday*, **`7`** para o mapa semanal (recomendado) ou **`0`** para visão estrutural trimestral. |

---

### 4.2. Indicador `Cboe_GEX_Chart.mq5` (Mapa Institucional no Gráfico Principal)

| Parâmetro | Padrão | Descrição Técnica e Efeito Prático |
| :--- | :---: | :--- |
| `nome_arquivo` | `"Cboe_SPX_Levels.csv"` | Nome do arquivo CSV lido de `Common\Files`. |
| `recarregar_minutos` | `5` | Intervalo de leitura do arquivo local em disco (custo zero de rede). |
| `offset_pontos` | `0.0` | Ajuste de diferença de cotação (*basis*) entre o índice à vista `SPX` da Cboe e o contrato CFD/Futuro `US500` da sua corretora (ex.: se o `US500` estiver `12` pontos acima do `SPX`, defina `12.0`). |
| `raio_tatico_pct` | `0.04` | Raio (`±4%` ao redor do `Spot`) usado para calcular as paredes táticas (**Call Wall 2**, **Put Wall 2**), o **Magneto**, o **HVL** e exibir as barras laterais de strikes. |
| `mostrar_linhas` | `true` | Ativa ou oculta as 7 linhas horizontais de níveis institucionais no gráfico. |
| `mostrar_perfil_lateral` | `true` | Ativa ou oculta o histograma horizontal de GEX por *strike* colado na escala de preços da direita. |
| `largura_max_barra` | `200` | Comprimento máximo (em **pixels**) da maior barra lateral de GEX na borda direita do gráfico. |
| `mostrar_painel` | `true` | Exibe ou oculta o painel textual no canto superior direito com o regime e os valores exatos. |
| `cor_call_1` / `cor_call_2` | `LimeGreen` / `MediumSpringGreen` | Cores das resistências de Gama positivo (Estrutural e Tática). |
| `cor_put_1` / `cor_put_2` | `Crimson` / `Tomato` | Cores dos suportes de Gama negativo (Estrutural e Tática). |
| `cor_gamma_flip` | `Gold` | Cor da linha divisória entre regime positivo e negativo (*Zero-Gamma*). |
| `cor_vol_trigger` | `DarkOrange` | Cor do gatilho de aceleração de volatilidade (*HVL*). |
| `cor_magneto` | `Aqua` | Cor do strike de maior atração absoluta de Gama (*Pinning*). |

---

### 4.3. Serviço `SqueezeMetrics_Updater.mq5` (Coletor Histórico Diário)

| Parâmetro | Padrão | Descrição Técnica e Efeito Prático |
| :--- | :---: | :--- |
| `nome_arquivo` | `"SqueezeMetrics_DIX.csv"` | Nome do arquivo histórico salvo em `Common\Files` contendo as colunas `date`, `price`, `dix` e `gex`. |
| `intervalo_horas` | `6` | Frequência de atualização em horas. Como a SqueezeMetrics publica apenas 1 fechamento diário após o encerramento de Nova York, `6` horas garante captura imediata sem sobrecarga. |

---

### 4.4. Indicador `SqueezeMetrics_GEX_DIX.mq5` (Subjanela Histórica desde 2011)

| Parâmetro | Padrão | Descrição Técnica e Efeito Prático |
| :--- | :---: | :--- |
| `nome_arquivo` | `"SqueezeMetrics_DIX.csv"` | Nome do CSV histórico lido de `Common\Files`. |
| `normalizar_dix` | `true` | Quando `true`, subtrai `45,0%` do `DIX` para centralizá-lo na linha `0,0` do histograma de `GEX`, permitindo ler ambos na mesma escala sem achatar as barras. Quando `false`, plota o percentual bruto (`40%` a `55%`). |
| `escala_dix` | `1.0` | Multiplicador visual da amplitude da linha do `DIX` (aumente para `1.5` ou `2.0` se quiser destacar mais as oscilações do *Dark Pool*). |
| `mostrar_painel` | `true` | Exibe o painel zero-flicker no canto superior direito da subjanela com o regime, GEX líquido, DIX bruto, preço de referência SPX e data do último pregão. |
| `recarregar_minutos` | `15` | Intervalo de verificação de novas atualizações no CSV local. |

---

## 5. Como Ler o Gráfico Principal (`Cboe_GEX_Chart`)

O indicador `Cboe_GEX_Chart` transforma a cadeia de opções do S&P 500 em um **mapa de liquidez e barreiras mecânicas**. Em vez de suporte e resistência subjetivos, essas linhas mostram onde os *Market Makers* são matematicamente obrigados a comprar ou vender contratos futuros para proteger suas posições.

<br>
<div align="center">
<b>Figura 2 — Ecossistema Visual GEX e DIX em Operação no MetaTrader 5 (US500, H4)</b><br>
<img src="images_gex-dix/US500H4.png" alt="Figura 2"><br>
<small><i><b>Legenda:</b> Captura de tela do terminal MetaTrader 5 exibindo os dois indicadores em execução simultânea sobre o ativo <code>US500</code> (gráfico de 4 horas). Na janela principal (<code>Cboe_GEX_Chart</code>), observam-se as linhas horizontais de níveis institucionais, o histograma horizontal de GEX por strike colado à escala de preços à direita e o painel de status no canto superior direito. Na subjanela inferior (<code>SqueezeMetrics_GEX_DIX</code>), apresentam-se o histograma diário histórico de GEX (barras verticais em azul e vermelho) e a curva normalizada do DIX (linha contínua em magenta)</i></small>
</div>
<br>

> **Nota Visual sobre Sobreposição de Níveis:** Na **Figura 2**, observa-se no painel superior direito que tanto a **Call Wall 2 (Tática)** quanto a **Put Wall 2 (Tática)** convergiram para o mesmo strike (`7250.00`), assim como o **Magneto** e o **Vol Trigger (HVL)** coincidiram em `7100.00`. Nessas situações de confluência, as linhas tracejadas ficam visualmente sobrepostas no gráfico, prevalecendo a cor do último objeto renderizado naquela coordenada.

### 5.1. O Divisor de Águas: Gamma Flip (Linha Dourada Sólida) e os 4 Cenários de Fluxo

O **Gamma Flip** (ou *Zero-Gamma*) é o nível de preço onde o saldo líquido de Gama dos *Dealers* cruza zero. Um erro comum é achar que **Gama Negativo (`-GEX`) significa apenas queda** — na realidade, estar em Gama Negativo significa que **o *Dealer* passa a empurrar o mercado a favor do movimento, tanto na compra quanto na venda**, porque seu Delta varia na direção errada para a proteção da carteira:

| Regime Espacial | Direção do Mercado | Reação do Delta do *Dealer* | Ação Obrigatória no `Spot` | Efeito Prático no Gráfico (`US500`) |
| :--- | :--- | :--- | :--- | :--- |
| **Acima do `Gamma Flip`**<br>*(Regime `+GEX`)* | **Alta ($\uparrow$)** | Fica comprado demais ($\Delta +$) | **Vende `Spot`** | Freia a subida; ralis travam nas *Call Walls* (reversão à média). |
| **Acima do `Gamma Flip`**<br>*(Regime `+GEX`)* | **Queda ($\downarrow$)** | Fica vendido demais ($\Delta -$) | **Compra `Spot`** | Absorve a queda; recuos até o *Gamma Flip* geram repiques compradores. |
| **Abaixo do `Gamma Flip`**<br>*(Regime `-GEX`)* | **Queda ($\downarrow$)** | Perde Delta rapidamente ($\Delta -$) | **Vende `Spot`** | **Liquidação acelerada:** Cada queda força mais vendas do *Dealer*, ampliando candles de baixa. |
| **Abaixo do `Gamma Flip`**<br>*(Regime `-GEX`)* | **Alta ($\uparrow$)** | Fica descoberto na alta ($\Delta -$) | **Compra `Spot`** | **Impulso comprador (*Short Squeeze*):** Mesmo em regime `-GEX`, se o preço sobe (ex.: após defesa na *Put Wall*), o *Dealer* é forçado a **comprar `Spot`** para cobrir o Delta das *Calls* vendidas, acelerando a alta de volta rumo ao *Gamma Flip*. |

---

### 5.2. As Barreiras de Alta e Baixa (`Call Walls` e `Put Walls`)

| Nível | Visual no Gráfico | O que representa na prática | Como utilizar na operação |
| :--- | :--- | :--- | :--- |
| **Call Wall 1 (Est)** | Verde Sólida | Strike com a **maior concentração de Gama de Calls** dentro da janela filtrada (`max_dte_dias`). | **Teto máximo do ciclo.** Funciona como barreira institucional pesada onde ralis perdem força. |
| **Call Wall 2 (Tat)** | Verde Tracejada | **2º maior foco de Calls** ou barreira intermediária mais próxima ao preço atual (dentro de `raio_tatico_pct`). | **Primeiro alvo de alta** e ponto de realização parcial ou defesa vendida no *intraday*. |
| **Put Wall 2 (Tat)** | Vermelha Tracejada | **2º maior foco de Puts** ou primeiro suporte relevante abaixo do preço atual. | **Primeira zona de defesa compradora** em recuos curtos. |
| **Put Wall 1 (Est)** | Vermelha Sólida | Strike com a **maior concentração de Gama de Puts** abaixo do preço. | **Piso estrutural do mercado.** É onde os *dealers* encerram grande parte de seus *hedges* vendidos, gerando repiques fortes. |

---

### 5.3. Níveis Táticos Especiais (`Magneto` e `Vol Trigger / HVL`)

* **Magneto / Rei do Gama (Linha Ciano Tracejada):**
  * É o strike próximo ao preço atual que possui o **maior volume absoluto de Gama (`|Net GEX|`)**, somando Calls e Puts.
  * **Efeito *Pinning* (Ímã):** Durante a sessão americana (especialmente nas últimas horas do pregão ou em dias de vencimento), o preço tende a gravitar ao redor dessa linha, pois o fluxo de *hedging* dos dois lados neutraliza movimentos bruscos.
* **Vol Trigger / HVL — *High Volatility Level* (Linha Laranja Pontilhada):**
  * Indica o ponto abaixo do preço onde a **inclinação (derivada) do Gama** cai mais bruscamente.
  * **Função:** Funciona como um "alarme de incêndio" antecipado. Se o preço perder o *Gamma Flip* e cruzar o *Vol Trigger*, a velocidade das barras de queda tende a acelerar antes mesmo de testar a *Put Wall 1*.

---

### 5.4. Como Ler o Perfil Lateral de Barras (Escala Direita)

As barras horizontais coladas na escala de preços da direita mostram o **saldo líquido de Gama (`Net GEX`) em cada strike individual** (de 5 em 5 ou 25 em 25 pontos). Passe o mouse sobre qualquer barra para ver o valor exato em Bilhões de Dólares (*Tooltip*):

1. **Barras Verdes Longas (`+GEX`):** Funcionam como **almofadas de liquidez**. O preço encontra atrito para atravessá-las e costuma lateralizar ou reverter ao tocá-las.
2. **Barras Vermelhas Longas (`-GEX`):** Funcionam como **aceleradores**. Se o preço entrar numa faixa dominada por barras vermelhas longas abaixo do *Gamma Flip*, o movimento ganha velocidade e amplitude.
3. **Vazios entre Barras (*Gaps* de Strike):** Quando há uma faixa de preço sem barras relevantes entre dois strikes grandes, o mercado tende a atravessar esse "vácuo" rapidamente até encontrar a próxima parede.

---

## 6. Como Ler o Indicador Histórico (`SqueezeMetrics_GEX_DIX`)

Enquanto o `Cboe_GEX_Chart` mostra a fotografia detalhada dos *strikes* de curto prazo sobre os candles, o `SqueezeMetrics_GEX_DIX` mostra o **filme histórico diário desde 2011**, permitindo validar como o S&P 500 se comportou em cada regime passado.

### 6.1. Histograma do GEX (Barras Azuis e Vermelhas)
* **Barras Azuis (`GEX > 0`):** Regime estrutural de baixa volatilidade realizada. Quedas costumam ser rasas e absorvidas rapidamente.
* **Barras Vermelhas (`GEX < 0`):** Regime de estresse e expansão de amplitude. Crises, correções agudas e fortes ralis de *short squeeze* ocorrem majoritariamente dentro de sequências de barras vermelhas.
* **Transição de Cor (Virada de Regime):** Quando uma sequência longa de barras azuis vira para vermelha (ou vice-versa), sinaliza mudança estrutural no posicionamento dos fundos e *dealers*.

### 6.2. Linha Magenta do `DIX` (Dark Pool Index)
Com o parâmetro `normalizar_dix = true` (padrão), a linha magenta é centralizada no patamar institucional de **`45,0%`** (que corresponde ao nível `0,0` da subjanela):

| Leitura Visual da Linha Magenta (`DIX`) | Significado Institucional | Combinação com o GEX |
| :--- | :--- | :--- |
| **Acima de `0,0` (`DIX > 45%`)** | Institucionais estão **comprando ativamente** ações nos *Dark Pools* (acumulação silenciosa). | **Preço caindo + GEX negativo + DIX subindo acima de `46%–48%`:** Forte sinal de absorção institucional preparando um fundo de reversão. |
| **Abaixo de `0,0` (`DIX < 45%`)** | Fluxo comprador institucional fraco ou distribuição. | **Preço subindo + DIX caindo abaixo de `43%`:** Alta frágil com pouca sustentação institucional por trás. |

### 6.3. Por que o `Net GEX` da Cboe e o `GEX` da SqueezeMetrics podem ter sinais diferentes?
* **Cboe (`Cboe_GEX_Chart`):** Reflete os contratos ativos na janela configurada (`max_dte_dias = 7`, foco semanal/intradiário) com atualização a cada 15 minutos.
* **SqueezeMetrics (`SqueezeMetrics_GEX_DIX`):** Reflete o fechamento diário consolidado ponderado pelo mercado à vista (*spot*).
* **Como conciliar:** Use a **SqueezeMetrics** para ler o **clima macro da semana** (e o apetite institucional via `DIX`) e use o **Cboe Chart** (`Gamma Flip`, `Call/Put Walls` e barras laterais) para executar a **precisão de entrada, alvo e stop no intradiário**.

---

## 7. Checklist Operacional Rápido (Antes de Abrir Posição)

1. **Verifique o Regime Macro (`SqueezeMetrics`):**
   * O `GEX` diário está **Positivo (Azul)** ou **Negativo (Vermelho)**?
   * O `DIX` está acima de **`45%`** (acumulação) ou abaixo (distribuição)?
2. **Localize o Preço frente ao `Gamma Flip` (`Cboe Chart`):**
   * **Acima do `Gamma Flip`:** Priorize operações de retorno à média (compras perto da `Put Wall 2` / `HVL` e vendas perto da `Call Wall 2`).
   * **Abaixo do `Gamma Flip`:** Priorize operações a favor do rompimento e proteja o risco, pois a volatilidade está destravada.
3. **Mapeie o Corredor Tático e os Vazios de Liquidez:**
   * Confira nas barras laterais da direita onde estão os próximos muros verdes (`+GEX`, freios) e vermelhos (`-GEX`, aceleradores).
   * Identifique o **`Magneto`** (linha ciano) como ponto natural de atração de preço ao longo da sessão.
4. **Confirme o Gatilho de Timing:**
   * Alinhe o toque nas paredes de Gama (`Put Wall 2` / `Call Wall 2` / `Gamma Flip`) com seus sinais de fluxo/volatilidade (como extremos de Z-Score ou exaustão de candle) para definir entrada, alvo na parede oposta e *stop* técnico fora da estrutura.

---

## 8. Manutenção e Boas Práticas no MetaTrader 5

* **Reinício do Terminal:** Sempre que abrir o MT5, pressione `Ctrl + N`, abra **Serviços** e verifique se `SqueezeMetrics_Updater` e `Cboe_GEX_Updater` estão ativos (`▷`).
* **Ajuste de Horário de Mercado:** Os dados da Cboe e SqueezeMetrics refletem o pregão norte-americano (NYSE / Cboe, horário de Nova York). As maiores mudanças de *Open Interest* ocorrem após a consolidação matinal da bolsa americana (por volta das `10:30`–`11:30` no horário de Brasília).
* **Ajuste de Spread (`offset_pontos`):** Caso o contrato `US500` da sua corretora apresente diferença constante de pontos em relação ao índice `SPX` exibido no painel da Cboe, ajuste o parâmetro `offset_pontos` no `Cboe_GEX_Chart` para alinhar perfeitamente as linhas aos candles.

### 8.1. Sincronização de Horários (Brasília vs. Servidor MT5 vs. Nova York)

Para não errar o momento em que os dados da Cboe e da SqueezeMetrics são renovados, você precisa alinhar **três relógios diferentes** que rodam simultaneamente no seu ambiente:

1. **Seu Relógio Local (Brasília / São Paulo):** **`GMT-3`** (fixo o ano inteiro).
2. **Relógio do Servidor MetaTrader 5** *(no meu caso a corretora é a Tickmill, cheque o GMT de sua corretora)*: **`GMT+2`** no inverno europeu/americano (novembro a março) e **`GMT+3`** no verão (março a novembro) — ou seja, **5 horas à frente de Brasília** (visível na janela *Observação do Mercado*, `Ctrl + M`).
3. **Relógio do Mercado Americano (NYSE / Cboe — Nova York):** **`EST (GMT-5)`** no inverno (novembro a março) e **`EDT (GMT-4)`** no horário de verão dos EUA (março a novembro).

### Tabela de Conversão dos Eventos Críticos de Opções

| Evento de Mercado (Cboe / SqueezeMetrics) | Horário Nova York (EST — Inverno) | Horário Brasília (`GMT-3`) | Relógio do MT5 (`GMT+2`) | Impacto nos Seus Indicadores |
| :--- | :---: | :---: | :---: | :--- |
| **Consolidação Oficial do Open Interest (OCC)** | `08:30` | **`10:30`** | `15:30` | A Cboe atualiza o estoque oficial de contratos abertos do dia anterior. |
| **Abertura do Pregão à Vista (NYSE / SPX)** | `09:30` | **`11:30`** | `16:30` | Começa o fluxo real de *Delta Hedging* e a atualização intradiária do `Cboe_GEX_Chart`. *(Nota: no horário de verão dos EUA, de março a novembro, ocorre às **10:30** de Brasília).* |
| **First-Hour Rebalance / Consolidação Matinal** | `10:30` | **`12:30`** | `17:30` | Melhor horário para ler o mapa da Cboe do dia com liquidez real estabilizada. |
| **Fechamento do Pregão à Vista (NYSE / SPX)** | `16:00` | **`18:00`** | `23:00` | Encerramento oficial do candle diário americano (horário de verão EUA: **17:00** Brasília). |
| **Publicação do Fechamento SqueezeMetrics** | `~18:00–20:00` | **`20:00–22:00`** | `01:00–03:00` | O `SqueezeMetrics_Updater` baixa a nova barra diária de `GEX` e `DIX` para o histórico. |

### Como Conferir na Prática no Seu Terminal

* **No Painel do `Cboe_GEX_Chart` (`Cboe Sync: ...`):** O horário exibido ali usa `TimeLocal()` — ou seja, está exatamente no **seu horário de Brasília (`GMT-3`)**.
* **No Indicador Histórico (`SqueezeMetrics_GEX_DIX`):** Como os candles do servidor MT5 (`GMT+2`) viram o dia às `19:00` de Brasília (`00:00` no servidor), uma barra diária da SqueezeMetrics publicada à noite aparece alinhada com a data correspondente do pregão americano.
* **No Filtro de Vencimento (`max_dte_dias` do `Cboe_GEX_Updater`):** O código usa internamente `TimeGMT()` (horário universal UTC), o que torna o filtro de vencimento **100% imune** ao fuso horário da corretora ou do seu computador.

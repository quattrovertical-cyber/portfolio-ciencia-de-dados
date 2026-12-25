# Volume Profile e Market Profile do US500 no MetaTrader 5

**Proposta de implementação v0.1 · Tickmill · 25/12/2026**

Medir **atividade, direção e tempo por faixa de preço** para investigar rejeições e rompimentos em possíveis topos, fundos e *order blocks*.

| Medida | Pergunta | Unidade |
|---|---|---|
| Volume Profile de ticks | Onde houve mais atividade de cotação? | Atualizações |
| Delta por preço | Em quais faixas predominaram altas ou baixas do Bid? | Saldo de atualizações direcionais |
| Market Profile por TPO | Em quantos blocos distintos a faixa foi visitada? | Blocos |
| Permanência | Por quanto tempo o Bid esteve na faixa? | Milissegundos, exibidos em segundos |

Usar exclusivamente o **US500 da Tickmill no MT5**. O Bid é o preço de compra cotado pela corretora. As atualizações desse preço permitem medir atividade e direção. Não identificam contratos negociados, agressão real ou ordens institucionais.

## 1. Parâmetros da primeira versão

| Perfil | Período de acumulação | Bloco do TPO | Máximo de TPOs por faixa |
|---|---|---|---:|
| M5 | Cada candle de 5 minutos | 1 minuto | 5 |
| M15 | Cada candle de 15 minutos | 1 minuto | 15 |
| H1 | Cada candle de 1 hora | 5 minutos | 12 |
| D1 | Dia do servidor da Tickmill | 30 minutos | Blocos da sessão com ticks |

O D1 dá contexto aos perfis de cada candle. A divisão em 30 minutos é tradicional no diário. Os blocos menores, a faixa de 0,25 e o limite de 60 segundos para permanência são **parâmetros iniciais propostos**, sem otimização preditiva.

### Fonte e ordem dos dados

- Ler todos os ticks desde a abertura do D1, inclusive para reconstruir um candle isolado. Usar data, hora com milissegundos, sequência original e Bid. Preservar Ask e flags para conferência.
- Manter o horário e o rótulo de abertura do MT5. Ancorar o dia em 00h00 do servidor. Respeitar as sessões de cotação, pausas e exceções da Tickmill. Conservar essas fronteiras ao converter para UTC.
- Incluir o início e excluir o fim de cada intervalo. O M5 das 16h35 recebe ticks de 16h35 inclusive até antes das 16h40. A consulta histórica do MT5 inclui as duas pontas. Encerrar cada lote um milissegundo antes do início do seguinte. [1]
- Preservar a ordem de chegada nos empates de horário. Contar cotações repetidas. Se a exportação omitir um Bid inalterado, repetir o último Bid da mesma sessão contínua. Não criar ticks a partir de candles.
- Bid inicial ausente, preço não finito ou não positivo, inversão temporal ou falha de leitura tornam o perfil incompleto. Excluí-lo e recuperar os dados antes de retomar o acumulado. Um candle previsto sem ticks fica sem perfil e requer conferência.

### Grade de preços

Adotar **0,25 ponto de índice por faixa**, com origem fixa em zero. Um ponto de índice é uma variação de 1,00 na cotação. A escala de exibição do MT5 e o passo mínimo do símbolo são propriedades distintas. [2]

Usar preços em unidades decimais inteiras, com precisão suficiente para representar tanto a cotação quanto 0,25. No arquivo auditado, cada faixa ocupa 25 centésimos. O limite inferior é o maior múltiplo de 0,25 menor ou igual ao Bid. O superior é o inferior mais 0,25, exclusivo. Uma cotação de 6.870,75 entra na faixa de **6.870,75 até antes de 6.871,00**, mesmo que tenha saltado várias faixas.

Manter todas as faixas entre a mínima e a máxima do perfil, inclusive as vazias. Nunca repartir um tick entre as faixas atravessadas. Em janeiro, a mediana da extensão mínima–máxima dos 5.748 candles M5 foi de **12 faixas** com essa grade. A mesma grade permite comparar os quatro períodos.

## 2. Volume Profile, delta e CVD

Construir o histograma horizontal pelo Bid de chegada. [3]

Cada tick vale uma unidade. Comparar o Bid com o anterior **antes de agrupar os preços** e atribuir a direção à faixa de chegada. De 6.870,76 a 6.870,78 conta-se uma alta dentro da mesma faixa. [4]

| Grandeza por faixa | Cálculo |
|---|---|
| Altas, baixas e neutros | Contar respectivamente aumentos, reduções e repetições do Bid. O primeiro tick do D1 ou após uma pausa é neutro. |
| Volume de ticks | Altas + baixas + neutros |
| Participação no perfil | Volume da faixa dividido pelo volume total |
| Delta | Altas − baixas |
| Delta relativo | Delta dividido pelo volume da faixa, incluindo neutros. Varia de −1 a +1. |
| Delta do candle | Soma dos deltas de todas as suas faixas |

O **CVD** (*Cumulative Volume Delta*) acumula o delta de ticks a partir de zero em cada D1. Pausas preservam o acumulado e reiniciam a comparação entre Bids. Na troca de candle intradiário, manter o Bid anterior. CVD final menos CVD inicial deve igualar o delta do candle. [5]

Classificar cada tick uma vez e reutilizar sua direção nos quatro perfis. Acumular o CVD uma única vez por tick.

## 3. Market Profile e permanência

### TPO · Time Price Opportunity

Numerar os blocos a partir de zero na abertura de cada perfil. No D1, usar as meias horas do relógio do servidor. Cada faixa recebe **um TPO por bloco em que ao menos um tick chegou a ela**. Cem retornos dentro do mesmo bloco continuam valendo um. Guardar os identificadores dos blocos para distinguir visitas consecutivas de retornos separados. [6]

- **TPO da faixa** é a contagem de blocos distintos com visita. Uma faixa saltada, sem tick, recebe zero.
- **Frequência de presença** é o TPO da faixa dividido pelo número de blocos do perfil com algum tick. Pode atingir 100% em várias faixas.
- **Participação no perfil TPO** é o TPO da faixa dividido pela soma dos TPOs de todas as faixas. Essas participações somam 100%.

Recalcular os blocos de cada frequência. Por exemplo, cinco visitas em minutos distintos dentro do mesmo bloco de cinco minutos do H1 geram apenas um TPO nesse bloco.

### Tempo de permanência da cotação

O tempo da faixa é a soma das durações dos seus ticks. Cada duração começa na chegada e termina no primeiro limite atingido entre a próxima atualização, o fim da sessão contínua, o corte de avaliação e 60 segundos após a chegada. O excedente fica sem cobertura.

Dividir a duração nas fronteiras dos candles. Se o último Bid antes do candle ainda estiver válido, sua duração entra desde o início do candle até o limite aplicável. Essa continuidade, sozinha, não cria tick nem TPO. Em horários empatados, os ticks anteriores ao último têm duração zero. Conservar os milissegundos inteiros até a apresentação.

A **participação temporal** é o tempo da faixa dividido pelo tempo total atribuído. A **cobertura temporal** é o tempo atribuído dividido pelo tempo previsto de cotação dentro da janela, descontadas as pausas. Preservar faixas com duração herdada e volume local zero.

## 4. Níveis e regiões

### Ponto de controle e área de valor

Aplicar o cálculo separadamente aos dois histogramas, usando **ticks** no Volume Profile e **TPOs** no Market Profile. A expansão parte do ponto de controle. [7]

1. **POC** é a faixa de maior peso, chamada **VPOC** por volume e **TPOC** por TPO. Em empate, escolher o centro mais próximo da média dos centros das duas faixas extremas visitadas. Persistindo empate, escolher a inferior. Contar as faixas empatadas.
2. **Área de valor de 70%** começa no POC. Enquanto a soma incluída for inferior a 70% do peso total, comparar as duas faixas imediatamente externas à área. Incluir a mais pesada. Se forem iguais, incluir ambas, ainda que ultrapassem a meta. Se restar só um lado, avançar por ele. A área permanece contígua, inclusive sobre faixas vazias.
3. **VAL** é a borda inferior da faixa mais baixa incluída. **VAH** é a borda superior exclusiva da mais alta. Registrar a fração efetivamente coberta. Os 70% são uma convenção descritiva. Não representam probabilidade de o preço retornar.
4. Guardar ambos os limites do POC. A distância assinada é o último Bid menos o centro da faixa. Toque exige Bid dentro dela. Calcular à parte a faixa de maior permanência com o mesmo desempate, usando os extremos de duração positiva.

### Estruturas complementares

| Conceito | Regra operacional desta proposta |
|---|---|
| Nós de alto e baixo volume, HVN e LVN [8] | No histograma bruto, juntar faixas consecutivas de mesmo volume positivo em um patamar. Com vizinhos imediatos positivos nos dois lados, marcar HVN quando ambos forem menores e LVN quando ambos forem maiores. Excluir extremos e lacunas. |
| Impressão única e caudas | Marcar faixas com um TPO. Uma sequência contígua dessas faixas entre vizinhos com dois ou mais TPOs forma uma zona interna de *single prints*. Quando toca uma extremidade, forma uma cauda. Se todo o perfil tiver apenas um TPO por faixa visitada, registrar ausência de diferenciação. |
| Balanço inicial, IB | No D1, guardar mínimo e máximo do Bid nos primeiros 60 minutos de relógio a partir da abertura programada da primeira sessão de cotação. Publicar apenas após essa hora. Extensão superior ou inferior é a distância positiva além da respectiva borda atingida depois, ou zero. |
| Migração de valor | Calcular, para cada tipo de POC, o centro atual menos o centro anterior do mesmo tipo e frequência. Manter séries distintas para períodos completos consecutivos e para cortes sucessivos do mesmo D1 em formação. |

## 5. Entrega no MT5 e uso no SMC

**No gráfico**, alinhar os perfis pela grade de preços. À esquerda, usar barras proporcionais ao volume, verdes para delta positivo, vermelhas para negativo e cinza para zero. À direita, uma marca por bloco visitado em ordem cronológica. Destacar os POCs e as áreas de valor. Exibir segundos e delta relativo ao inspecionar a faixa.

**A cada fechamento M5**, guardar o M5, os perfis M15 e H1 encerrados no corte e o D1 acumulado, incluindo as visitas já observadas no bloco em curso. No fim da sessão, encerrar também os últimos candles encurtados pelo provedor. Congelar o D1 final e conservá-lo como referência para o dia seguinte.

| Registro | Informação mínima |
|---|---|
| Por perfil | Símbolo, frequência, início e corte exclusivo formam a chave. Guardar estado (parcial, final ou incompleto), parâmetros, OHLC do Bid, totais, delta, CVD inicial e final, blocos observados, cobertura, POCs, empates, distâncias, migração, áreas e frações cobertas, faixa de maior permanência e IB com extensões no D1. |
| Por faixa | Chave do perfil, limites, altas, baixas, neutros, volume, delta, delta relativo, blocos visitados, TPOs, milissegundos, participações e marcações estruturais |

Divisões com denominador zero e medidas sem referência anterior ficam indisponíveis. Guardar os volumes e saldos nulos como zero quando efetivamente observados.

Fixar a região candidata e registrar o instante em que se tornou conhecida. Muitas altas do Bid com pouco avanço podem sugerir resistência. A confirmação depende do preço futuro. No treinamento, usar apenas perfis disponíveis no corte, sem substituir o D1 parcial pelo final.

## 6. Teste de reprodução com dados da Tickmill

Amostra **US500_2026-01.parquet**. Em **02/01/2026, M5 das 16h35**, no horário do servidor, o Bid abriu em 6.870,20 e fechou em 6.867,35. Houve 3.477 ticks em 39 faixas, com 1.775 altas, 1.697 baixas e 5 neutros. O delta foi **+78** e o CVD passou de **+1.000 para +1.078**.

| Faixa, com limite superior exclusivo | Ticks | Altas | Baixas | Delta | TPOs | Permanência |
|---|---:|---:|---:|---:|---:|---:|
| 6.873,25 a 6.873,50 · VPOC | 224 | 120 | 104 | +16 | 3 | 19,059 s |
| 6.870,75 a 6.871,00 · TPOC | 53 | 28 | 25 | +3 | 5 | 4,007 s |

**A segunda faixa apareceu em todos os cinco minutos. A primeira acumulou quase cinco vezes mais tempo.**

| Perfil | VAL | VAH | Peso incluído / total |
|---|---:|---:|---:|
| Volume do M5 | 6.867,75 | 6.874,50 | 2.539 / 3.477 |
| TPO do M5 | 6.867,50 | 6.873,75 | 83 / 113 |
| Volume do D1 completo | 6.824,75 | 6.871,75 | 231.855 / 330.323 |
| TPO do D1 completo | 6.824,50 | 6.874,25 | 1.258 / 1.787 |

### Critérios de aceitação

- Reproduzir as duas tabelas e os 300.000 ms do M5. Na mesma data, o M15 das 16h30 deve ter 10.083 ticks e delta +166. O H1 das 16h00 deve ter 26.723 ticks e delta +571.
- No D1, nove faixas empatam com 11 TPOs. O TPOC deve começar em 6.854,75 e o VPOC em 6.854,25.
- Conferir que as três classes somam o volume, que o saldo das faixas coincide com o delta e que a duração atribuída não excede o tempo disponível.
- Obter resultados idênticos por corte ao processar em lotes ou em sequência contínua. Acrescentar ticks posteriores deve preservar os resultados dos cortes anteriores.

## 7. Referências da comunidade e documentação

1. MetaQuotes · [CopyTicksRange](https://www.mql5.com/en/docs/series/copyticksrange), [MqlTick](https://www.mql5.com/en/docs/constants/structures/mqltick) e [sessões de cotação](https://www.mql5.com/en/docs/marketinformation/symbolinfosessionquote). Ordem, limites, campos e horários.
2. MetaQuotes · [Precisão e passos de preço](https://www.mql5.com/en/book/automation/symbols/symbols_point_tick). Escala de cotação do símbolo.
3. MQL5 · [Implementing Session Volume Profile in MQL5](https://www.mql5.com/en/articles/24307) e [Volume Profile, de baset84](https://www.mql5.com/en/code/47784). Agrupamento do Bid por faixa no primeiro e referência gráfica no segundo.
4. MQL5 · [Tick Volume Has No Direction](https://www.mql5.com/en/articles/25541). Delta pela variação do Bid entre ticks.
5. MQL5 Code Base · [CVD, de SalmanSoltaniyan](https://www.mql5.com/en/code/65527). Referência de acumulação e reinício. A versão publicada utiliza M1, enquanto esta proposta classifica cada tick.
6. EarnForex · [Market Profile para MT5](https://www.earnforex.com/indicators/MarketProfile/) e [projeto no GitHub](https://github.com/EarnForex/MarketProfile). Sessões, TPO, níveis em formação e impressões únicas.
7. Sierra Chart · [TPO Profile Charts](https://www.sierrachart.com/index.php?l=doc/StudiesReference/TimePriceOpportunityCharts.html). Seções de cálculo do POC, áreas de valor e balanço inicial.
8. MQL5 Market · [Volume Profile with Low Volume Nodes](https://www.mql5.com/en/market/product/206755). Referência visual para HVN e LVN. A regra de patamares acima é uma escolha desta proposta.

# Statistical Candles — contrato de features

**Projeto:** `projeto_ml_regimes` | **Estado:** proposta para revisão da Spec A1

## 1. Evidência disponível e escopo

Arquivo examinado: `US500_2026-01.parquet`, com 8.001.054 registros, sete colunas e 11 row groups. As estatísticas do rodapé Parquet indicam datas de 02 a 30/01/2026. A amostra não comprova a cobertura do restante de 2026.

| Coluna | Tipo físico/lógico | Nulos |
|---|---|---:|
| `<DATE>` | string | 0 |
| `<TIME>` | string (formato observado HH:mm:ss.SSS) | 0 |
| `<BID>` | decimal(30,15) | 0 |
| `<ASK>` | decimal(30,15) | 25.340 (0,3167%) |
| `<LAST>` | decimal(30,15) | 8.001.054 |
| `<VOLUME>` | int64 | 8.001.054 |
| `<FLAGS>` | int32 | 0 |

Extremos registrados: Bid 6775,55–7010,67; Ask 6775,85–7010,97; flags 2–6. Esses valores foram extraídos dos metadados, não de uma leitura linha a linha. O ambiente não dispõe de leitor Parquet completo (PyArrow não instalado e instalação indisponível). Ordem temporal, duplicatas, gaps, distribuição de ticks por M5, flags individuais e spreads não foram verificados. O fuso do exportador não está comprovado. A precisão decimal declarada não implica quinze casas de precisão econômica.

## 2. Decisões propostas

- Fonte única: ticks US500 de 2026. Preço de referência **Bid**, presente em todos os registros da amostra; não inferir preço de negócio de Last nem volume negociado de Volume.
- Motor único gera candles estatísticos M1, M5, M15, M30, H1, H4 e D1, com arquivos Parquet separados e mesmo esquema. A investigação usa exclusivamente M5; as outras escalas não são entradas nem caminhos alternativos.
- Intervalos fixos, fechados à esquerda e abertos à direita, alinhados em UTC depois de confirmar o fuso da origem. D1 segue data civil UTC. Apenas intervalos encerrados podem ser usados. Não confundir falta de ticks com fechamento normal do mercado.
- Quantis exatos sobre os ticks de cada intervalo, não sobre quartis dos candles inferiores. Para execução eficiente, processar lotes/partições cronológicas, preservando as observações de intervalos abertos entre lotes; alternativamente usar distribuições exatas que preservem multiplicidades. Não é obrigatório materializar todos os ticks na memória.
- Preservar sequência original em empates de timestamp; não deduplicar por timestamp. Validar ordem, preços e flags; não preencher Bid com dados futuros. Ask nulo não invalida automaticamente o Bid. Spread usa apenas pares Bid/Ask observados e válidos; não preencher Ask sem confirmar a semântica do exportador.

## 3. Notação e normalização

Em cada intervalo de duração nominal T segundos, p_i é o Bid observado na ordem original (i=1,...,N); O=p_1, H=max(p), L=min(p), C=p_N. Usar retornos em pontos-base relativos à abertura do próprio intervalo, que é conhecida ao seu encerramento:

- x_i = 10.000 (p_i/O − 1).
- d_i = x_i − x_{i−1}, i=2,...,N; não incluir delta entre intervalos nem atravessar gaps identificados.
- h=max(x), l=min(x), c=x_N (a abertura normalizada é zero).
- Q_k(z) é o quantil empírico de ordem k/100, com interpolação linear (índice (n−1)k/100).
- IQR(z)=Q75(z)−Q25(z); σ(z) é desvio padrão populacional (ddof=0).
- P=Σ|d_i|; n=N−1; n+, n− são contagens de deltas positivos e negativos. Para alternâncias, remover zeros da sequência de sinais e chamar m o comprimento restante.

Os arquivos podem armazenar preços e quantis em unidades originais para visualização e auditoria, mas as entradas de preço do modelo usam pontos-base. Transformações adicionais (escalonamento, seleção) são ajustadas somente na IS do fold; na validação cronológica interna, ajustadas somente no subconjunto de treino correspondente.

## 4. Catálogo de 28 features por candle

| Nº | Nome | Definição | Interpretação |
|---:|---|---|---|
| 1 | price_q05 | Q05(x) | Cauda inferior |
| 2 | price_q25 | Q25(x) | Primeiro quartil |
| 3 | price_q50 | Q50(x) | Mediana |
| 4 | price_q75 | Q75(x) | Terceiro quartil |
| 5 | price_q95 | Q95(x) | Cauda superior |
| 6 | price_iqr | IQR(x) | Dispersão central |
| 7 | price_bowley | (Q75(x)+Q25(x)−2Q50(x))/IQR(x) | Assimetria quartílica |
| 8 | delta_q05 | Q05(d) | Cauda negativa |
| 9 | delta_q25 | Q25(d) | Primeiro quartil dos movimentos |
| 10 | delta_q50 | Q50(d) | Mediana dos movimentos |
| 11 | delta_q75 | Q75(d) | Terceiro quartil dos movimentos |
| 12 | delta_q95 | Q95(d) | Cauda positiva |
| 13 | delta_iqr | IQR(d) | Dispersão central dos movimentos |
| 14 | delta_std | σ(d) | Dispersão total dos movimentos |
| 15 | amplitude | h−l | Extensão total |
| 16 | body_signed | c | Deslocamento assinado |
| 17 | close_position | (c−l)/(h−l) | Posição relativa do fechamento |
| 18 | upper_wick | h−max(0,c) | Pavio superior |
| 19 | lower_wick | min(0,c)−l | Pavio inferior |
| 20 | path_length | P | Trajetória acumulada |
| 21 | directional_efficiency | abs(c)/P | Eficiência do deslocamento |
| 22 | positive_fraction | n+/n | Frequência relativa de altas |
| 23 | negative_fraction | n−/n | Frequência relativa de baixas |
| 24 | alternation_rate | número de mudanças de sinal/(m−1) | Alternância direcional |
| 25 | intensity_change | média de abs(d) na segunda metade temporal − média na primeira | Mudança da intensidade |
| 26 | abs_delta_std | σ(abs(d)) | Variabilidade da intensidade |
| 27 | tick_intensity | ln(1+N/T) | Frequência de registros de cotação |
| 28 | spread_median | mediana de 10.000(Ask−Bid)/O em pares observados válidos | Custo de cotação relativo |

As metades da feature 25 são definidas pelo ponto médio do intervalo no relógio; atribuir delta pelo timestamp do segundo tick. A intensidade de ticks conta registros, inclusive atualizações somente de Ask; não representa negócios ou volume financeiro.

### Boxplot propriamente dito

Guardar adicionalmente no artefato os extremos, Q25/Q50/Q75, limites de Tukey (Q25−1,5 IQR e Q75+1,5 IQR), whiskers observados (extremos dentro dos limites) e contagem de outliers, para preços e deltas. Q05/Q95 não são whiskers. Não remover outliers automaticamente. Esses campos extras são metadados estatísticos, não novas entradas do modelo nesta proposta.

### Casos degenerados

- N<3, ausência de ticks em alguma metade necessária, gap interno não permitido ou ausência de pares válidos para spread: rejeitar observação com motivo explícito. N≥3 é mínimo matemático provisório, não garantia de robustez; avaliar distribuição real de suporte M5 antes de aprovar um limiar definitivo.
- IQR=0: Bowley=0 como convenção operacional, com flag de degeneração. H=L: close_position=0,5. P=0: eficiência=0, com flag zero_path. m<2: alternation_rate=0. Não introduzir epsilon arbitrário.
- Não tratar Ask nulo como zero, nem spread negativo como spread válido. Registrar quantidade de pares válidos, cobertura e rejeições; validar se a cobertura de spread é suficiente antes de fixar eventual limiar.
- Todo vetor aceito deve ser finito. Não imputar valores futuros, não fabricar candles vazios e não eliminar ticks extremos apenas por serem extremos.

## 5. Seis features temporais (uma vez por amostra M5)

No instante de encerramento UTC t, calcular os pares seno/cosseno de 2πu/P:

| Nomes | u | P |
|---|---|---:|
| minute_sin, minute_cos | minuto do dia (0–1439) | 1440 |
| weekday_sin, weekday_cos | dia da semana (segunda=0) | 7 |
| month_sin, month_cos | mês menos 1 | 12 |

Total: 34 entradas candidatas (28+6). Usar um contrato inicial único de 34 entradas, sem variantes 50/51/56/57. Se houver seleção automatizada posteriormente, deve ser definida previamente e executada somente na IS, sem escolher com base no OOS. Arquitetura inicial FanMLP: 34 → 16 → 132. Não confundir features candidatas com evidência de ganho preditivo. IQR e Bowley são derivados dos quartis; outras relações algébricas entre geometria e trajetória também existem. Mantê-los inicialmente como descritores explícitos, não como informação independente; revisar redundância somente com dados IS.

## 6. Migração do legado

Referência técnica: commit `0c62731b358f4165498cfef664b9d0cc8259342c`, arquivos `compute_distribution.py`, `compute_trajectory.py`, `compute_amplitude.py`, `compute_dynamics.py` do antigo Statistical Candles. Nenhum resultado/artefato antigo será reutilizado.

- Distribuições de close e delta (24): substituir por 14 descritores de ticks; retirar duplicata mediana/Q50, média, curtose e momentos de assimetria dos preços. Manter extremos como metadados/OHLC, não entradas separadas.
- Amplitude (9): reduzir a cinco descritores; retirar corpo absoluto, amplitudes positiva/negativa e razão corpo/amplitude como entradas separadas.
- Trajetória (11): preservar trajetória e eficiência, substituir contagens por proporções, normalizar alternâncias, retirar máximos de movimento e sequências máximas. Deslocamento já está em body_signed.
- Dinâmica (6): preservar mudança de intensidade e dispersão de movimentos absolutos; retirar quatro medidas de aceleração em índice de tick, pois os intervalos entre ticks são irregulares.
- Acrescentar intensidade de ticks e spread; retirar feature antiga de volume relativo. Manter seis features temporais.

## 7. Integração causal e artefatos

Ticks → motor multiescala → M5.parquet → dataset causal → referências e FanMLP → WFA → métricas.

Um arquivo lógico por escala, opcionalmente particionado por mês sob o mesmo dataset Parquet para processamento incremental. Esquema comum: início/fim UTC, OHLC, contagens, quantis/whiskers, flags de qualidade, versão do contrato e 28 features. Manter identidade/hash do input e configuração; dados brutos e gerados permanecem locais e fora do Git.

Cada amostra usa exclusivamente o candle M5 encerrado no instante de origem; no corte WFA, usar o último candle encerrado elegível, sem utilizar qualquer tick posterior. A política de origem/corte e de alinhamento dos targets deve ser explicitamente reconciliada com a Spec A1 para não mudar o horizonte efetivo. Não carregar outras escalas nos modelos. Preservar rolling 21/5, anchored 21/42/63, treino com targets inteiramente realizados na IS e previsão congelada antes da associação OOS. Preservar os seis horizontes (15m, 30m, H1, H4, D1, W1), os seis tipos de target, 132 componentes e as métricas. Redefinir a fonte dos targets com Bid e OHLC M5, explicitando inclusive se a trajetória da eficiência futura é medida em M5 (proposta: manter trajetória de fechamentos, agora M5, sem misturá-la com eficiência intracandle de ticks). D1 e W1 continuam contados por datas observadas segundo a spec. Não confundir horizonte preditivo com granularidade de entrada.

## 8. Validação mínima antes de aprovar a mudança

Executar localmente com leitor Parquet completo: confirmar fuso/documentação de exportação e flags; monotonicidade e empates; datas e gaps; distribuição de N por M5 (mínimo, Q01, Q25, mediana, Q75, Q99, máximo); quantidade de candles sem suporte em cada metade; fração de Ask nulo, pares inválidos e cobertura de spread por candle; incidência de IQR/trajectória zero; cobertura de todo 2026. Validar em fixture determinística quantis exatos em todas as escalas, invariância a particionamento e invariância das features/forecast perante alterações após o corte. Não é necessária nova bateria de relatórios redundantes.

A amostra de janeiro sustenta a escolha preliminar de Bid e a exclusão de Last/Volume, mas não permite confirmar a robustez das 34 entradas, os gaps, o suporte M5 ou os resultados WFA. A aprovação deste contrato deverá substituir a formulação antiga na Spec A1 e ajustar a Issue #7 e seus critérios de aceite, sem manter dois pipelines. Este documento não altera código nem registros GitHub.

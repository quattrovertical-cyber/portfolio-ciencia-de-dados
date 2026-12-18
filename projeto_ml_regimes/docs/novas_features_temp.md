# Statistical Candles M5 — contrato técnico

**Estado:** vigente pela Spec A2. Este documento substitui a proposta
preliminar e é a fonte matemática das 34 entradas do modelo.

## Fontes e chave temporal

A grade temporal é formada exclusivamente pelos candles brutos M5. Para cada
candle da grade há exatamente um Statistical Candle com a mesma chave
temporal, mesmo sem tick no intervalo. Ticks alimentam somente features; a
base bruta M5 alimenta somente targets. Fechamentos naturais observados não
são gaps de captura e não são imputados.

Em cada intervalo, sejam `p_i` os Bids válidos em ordem cronológica,
`N` todos os registros de tick, `O=p_1`, `x_i=10_000(p_i/O-1)` e
`d_i=x_i-x_(i-1)`. Quantis são empíricos exatos, por interpolação linear no
índice `(n-1)k/100`; não há aproximação nem agregação de quantis. `P=Σ|d_i|`.
As metades temporais de `intensity_change` são separadas pelo ponto médio do
intervalo e cada delta pertence ao timestamp de seu segundo tick.

## Vetor fixo de 34 entradas

As 28 entradas Statistical Candle são, nesta ordem:

1. `price_q05`, `price_q25`, `price_q50`, `price_q75`, `price_q95`,
   `price_iqr`, `price_bowley`;
2. `delta_q05`, `delta_q25`, `delta_q50`, `delta_q75`, `delta_q95`,
   `delta_iqr`, `delta_std`;
3. `amplitude=h-l`, `body_signed=c`, `close_position=(c-l)/(h-l)`,
   `upper_wick=h-max(0,c)`, `lower_wick=min(0,c)-l`, `path_length=P`,
   `directional_efficiency=abs(c)/P`;
4. `positive_fraction`, `negative_fraction`, `alternation_rate`,
   `intensity_change`, `abs_delta_std`, `tick_intensity=ln(1+N/300)`,
   `spread_median`.

`h`, `l` e `c` são máximo, mínimo e último `x_i`. `price_iqr` e
`delta_iqr` são `Q75-Q25`; `price_bowley=(Q75+Q25-2Q50)/IQR`;
`delta_std` e `abs_delta_std` usam desvio populacional. Frações contam os
deltas positivos e negativos. Alternância remove sinais nulos antes de contar
trocas. `spread_median` é a mediana de `10_000(Ask-Bid)/O`, calculada somente
em pares Bid/Ask simultaneamente válidos.

As seis entradas temporais são `minute_sin`, `minute_cos`, `weekday_sin`,
`weekday_cos`, `month_sin` e `month_cos`, com pares seno/cosseno dos períodos
1440, 7 e 12 em UTC.

Não há variantes 50/51/56/57, seleção de features, PCA ou remoção por
correlação. Escalonamento numérico de modelos é ajustado exclusivamente na IS.

## Convenções determinísticas

Não se usa epsilon na engenharia de features. Se `IQR=0`, Bowley é `0`; se a
amplitude é zero, `close_position=0.5`; se `P=0`, eficiência é `0`; se há
menos de dois sinais não nulos, alternância é `0`.

Para `N=0`, todas as estatísticas de tick são `0`, inclusive spread, e as
features temporais permanecem normais. Para `N=1`, estatísticas de preço e
geometria seguem `x=[0]`; estatísticas de delta, trajetória e intensidade sem
suporte são `0`, e `close_position=0.5`. Para `N=2`, usam-se os dois preços e
o único delta observados; quantis desse delta o repetem, seus IQR e desvio são
zero, alternância é zero e `intensity_change` é zero quando faltar suporte em
uma metade. Em qualquer caso, spread é observado quando houver par válido e é
zero convencional quando não houver.

Zero convencional significa “estatística sem suporte matemático”, não
necessariamente um zero observado. O artefato registra `tick_count`,
`valid_bid_count`, `valid_spread_pair_count`, flags de validade e razões de
inelegibilidade; esses campos são auditoria, não entradas do modelo.

## Alinhamento e persistência

O artefato Statistical Candle é particionado localmente por mês em Parquet.
Cada origem usa somente seu candle encerrado. A base de ticks e a de candles
brutos preservam identidades independentes: divergências Bid/close são
informações de auditoria e não provocam exclusão automática.

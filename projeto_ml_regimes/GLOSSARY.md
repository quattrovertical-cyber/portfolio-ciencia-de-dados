# Predictive Market Modeling

## Language

**US500**: identificador canônico do instrumento sob investigação, um CFD
referenciado ao S&P 500. O símbolo do provedor pertence à configuração.
_Avoid_: símbolo do broker

**Tick**: registro cronológico de cotação. Todo registro conta para
**tick intensity**; somente Bid válido participa das estatísticas de preço;
somente um par Bid/Ask simultaneamente válido participa de **spread median**.
_Avoid_: negócio executado

**Raw M5 candle**: candle bruto de cinco minutos exportado pelo provedor. É a
autoridade da grade temporal e dos targets observados, sem reconstrução a
partir dos ticks.
_Avoid_: Statistical Candle

**Statistical Candle M5**: registro derivado dos ticks pertencentes a um
intervalo da grade M5 do **raw M5 candle**. Existe para toda chave temporal
bruta, inclusive quando não houver tick; nesse caso suas convenções de baixa
atividade se aplicam.
_Avoid_: candle de fluxo

**Feature-valid observation**: Statistical Candle M5 cujo vetor obrigatório
de 34 entradas é finito e semanticamente calculável. A validade e seu motivo
são registrados na geração; somente origens feature-inválidas são excluídas do
dataset preditivo.
_Avoid_: row filter

**Target-valid observation**: origem cujo intervalo futuro necessário para um
target está integralmente observado na base bruta M5. Sua validade é
independente da validade das features da mesma origem.
_Avoid_: feature-valid observation

**Forecast horizon**: intervalo futuro contado da origem M5: 15m, 30m, 1h,
4h, D1 ou W1. Os intradiários preservam duração temporal efetiva; D1 e W1
usam, respectivamente, a próxima e a quinta data de negociação observada.
_Avoid_: feature lookback

**Predictive target**: comportamento futuro em um **forecast horizon**:
direção, deslocamento assinado, amplitude, excursão superior, excursão
inferior ou eficiência direcional.
_Avoid_: sinal de trading

**WFA fold cutoff**: limite temporal entre o histórico IS e a avaliação OOS.
Toda amostra de treino possui targets completamente realizados até o corte; a
previsão do corte é emitida uma vez e congelada antes de seu target OOS.
_Avoid_: static test split

**Training-target eligibility**: condição pela qual a realização completa do
target de uma origem histórica ocorre até o **WFA fold cutoff**.
_Avoid_: target leakage

**Walk-forward analysis (WFA)**: validação cronológica que re-treina cada
modelo apenas em IS e avalia posteriormente em OOS, contando datas de
negociação observadas, não dias de calendário.
_Avoid_: random split

**Reference model**: modelo empírico incondicional, GLM ou Histogram Gradient
Boosting ajustado nas mesmas origens, informações e folds da FanMLP.
_Avoid_: resultado histórico de benchmark

**Investigation Engine**: única orquestração CLI/TOML que valida entradas,
gera Statistical Candles e dataset, executa WFA e registra evidências.
_Avoid_: scripts independentes

**Input identity**: origem, esquema, intervalo, contagem de linhas e hash que
identificam cada base local usada em uma investigation run.
_Avoid_: dado não versionado

**Investigation run**: execução configurada que produz artefatos e métricas
observáveis para a pergunta preditiva declarada.
_Avoid_: campanha científica formal

**Temporal context block**: seis codificações cíclicas M5 de minuto do dia,
dia da semana e mês.
_Avoid_: data absoluta

# Modelos de referência para previsão probabilística multi-horizonte

Esta nota recomenda referências para a FanMLP no contrato atual: probabilidades de direção por horizonte e quantis de alvos contínuos. Não infere desempenho financeiro nem afirma que exista um modelo universalmente usado pelo mercado. Competições amplas de previsão comparam métodos estatísticos, ML e combinações, em vez de eleger uma família como vencedora em todos os contextos ([M4](https://doi.org/10.1016/j.ijforecast.2019.04.014)).

## Princípio: igualar o objeto previsto

Uma comparação é defensável somente se cada método produz o mesmo objeto, nas mesmas origens OOS e horizontes, com informação disponível na origem:

- **Direção categórica:** vetor de probabilidades que soma um; avaliar por log loss/Brier e diagnósticos de calibração.
- **Alvo contínuo:** os quantis requisitados do alvo; avaliar por pinball. Uma previsão pontual não substitui quantis.
- **Intervalo:** derivado dos quantis do mesmo modelo, ou camada de incerteza explicitamente separada. Cobertura sozinha não basta.

Cada horizonte deve ser tratado como previsão direta (um modelo/saída por horizonte), salvo se o contrato declarar outra estrutura. Não comparar a distribuição de retornos de um passo com o alvo acumulado de 60 ou 240 barras.

## As três referências existentes

Elas são uma base inicial boa e pouco redundante, desde que implementadas por fold.

| Referência | Objeto e papel | Limite importante |
|---|---|---|
| Frequência/quantis empíricos em janela de treino | Probabilidade incondicional por classe; ou quantis da distribuição histórica do próprio alvo. É o piso probabilístico sem `X`. | A janela deve terminar antes da origem OOS; a escolha do tamanho é hiperparâmetro WFA. Não usa condicionais nem implica estacionariedade. |
| Logística multinomial L2 | Probabilidades condicionais lineares em `X`; é o contraste linear, regularizado e calibrável para a classificação. Para 3+ classes, a formulação multinomial usa softmax ([documentação](https://scikit-learn.org/stable/modules/linear_model.html#logistic-regression)). | Ajustar escala, regularização e pesos somente no treino; selecionar `C` sem olhar o bloco de teste. |
| Ridge + quantis de resíduos | Mediana/média linear regularizada mais uma distribuição residual calibrada no passado; é uma referência condicional para quantis. Ridge controla magnitude dos coeficientes por penalidade L2 ([documentação](https://scikit-learn.org/stable/modules/linear_model.html#ridge-regression-and-classification)). | Quantis de resíduos **in-sample** são otimistas. Usar resíduos de uma subdivisão cronológica de calibração ou previsões OOF cronológicas; considerar heteroscedasticidade. |

Portanto, não é necessário trocá-las agora. Falta somente tornar explícitos dois controles simples: persistência/random walk e uma referência não linear tabular.

## Suite mínima recomendada

1. **Persistência/random walk sem drift**, por horizonte: para deslocamento/preço, repetir o último nível; para retorno/deslocamento, ponto central zero. Para quantis, usar inovações/resíduos históricos do treino, acumulados ou definidos diretamente no alvo daquele horizonte. É o teste de que há informação além do último estado. O método naïve e o random walk with drift são referências básicas de previsão ([Forecasting: Principles and Practice](https://otexts.com/fpp3/simple-methods.html)).
2. **Empírico rolante**, mantendo a referência atual: frequência de classes ou quantis do alvo por horizonte no treino expansivo/rolante. Reportar tamanho da janela e nunca misturar observações futuras.
3. **Linear regularizado**, mantendo logística multinomial L2 para classes e Ridge + calibração residual cronológica para quantis. É a principal comparação de ganho não linear versus efeito linear das features.
4. **Boosting de árvores quantílico**, uma única família, por exemplo gradient boosting com perda quantílica para cada `q` e horizonte. Há suporte explícito a `loss="quantile"` no `GradientBoostingRegressor` ([documentação](https://scikit-learn.org/stable/modules/generated/sklearn.ensemble.GradientBoostingRegressor.html)); impor ordenação/rearranjo dos quantis se necessário. Para classes, usar a variante classificadora probabilística da mesma família, se a pergunta exigir comparar também não linearidade nas probabilidades.
5. **FanMLP**, com as mesmas features, targets, folds e orçamento de ajuste. Comparar contra todos os itens acima, não apenas contra um baseline fraco.

Essa suite adiciona uma referência sem features, uma linear e uma não linear de árvores, sem duplicar famílias. Random forest pode entrar como diagnóstico posterior, mas não deve acompanhar boosting na primeira bateria: ambos competem pelo mesmo papel de baseline tabular não linear e ampliam multiplicidade de decisões.

## Séries clássicas: quando cabem

**AR/ARIMA** é uma referência opcional para o alvo contínuo univariado, útil somente se a pergunta for “as features superam dinâmica do próprio alvo?”. Ajustar uma especificação pequena por horizonte/origem e obter quantis de sua distribuição preditiva; não é um classificador multinomial. Não o promover à suite mínima se as observações são intradiárias, com quebras/sessões, e o alvo já é uma transformação de retorno para a qual a dinâmica linear é fraca: o resultado ainda é informativo, mas o custo e a seleção de ordem por fold devem ser justificados.

**GARCH** prevê variância/volatilidade condicional, não direção nem, por si só, quantis condicionais do retorno sem também especificar a equação da média e a inovação. É um candidato opcional quando o alvo é amplitude, volatilidade ou intervalo. A documentação `arch` descreve GARCH como processo de volatilidade e distingue previsões analíticas, por simulação e bootstrap ([volatility processes](https://arch.readthedocs.io/en/stable/univariate/volatility.html), [forecasting](https://arch.readthedocs.io/en/stable/univariate/univariate_volatility_forecasting.html)). Não o usar como baseline obrigatório para classes de direção.

## Conformal prediction não é um sexto modelo de sinal

Conformal é preferencialmente uma **camada de calibração de incerteza** aplicada ao preditor base (Ridge, boosting ou NN), não um concorrente independente de qualidade preditiva. Conformalized Quantile Regression combina regressão quantílica e calibração para intervalos adaptativos ([Romano, Patterson & Candès, 2019](https://proceedings.neurips.cc/paper_files/paper/2019/file/5103c3584b063c431bd1268e9b5e76fb-Paper.pdf)).

Sua garantia usual requer exchangeability; séries financeiras temporais podem violá-la. Logo, calibrar apenas no passado, separar bloco de calibração em cada fold, avaliar cobertura/largura OOS e descrever o resultado como empírico — não como garantia marginal automática. Para este projeto, adiar conformal para uma segunda etapa evita confundir “melhor previsão” com “melhor pós-calibração”.

## Disciplina WFA obrigatória

- Usar exatamente as mesmas origens, horizontes, `gap`/embargo e filtragem de observações válidas para todos os modelos. `TimeSeriesSplit` existe precisamente para não treinar no futuro e permite `gap` entre treino e teste ([documentação](https://scikit-learn.org/stable/modules/generated/sklearn.model_selection.TimeSeriesSplit.html)). Para targets sobrepostos, o embargo deve cobrir a informação futura ainda contida nos rótulos de treino, não somente uma linha.
- Reajustar transformações, limites de classe, frequência empírica, hiperparâmetros e calibradores dentro de cada treino; para a calibração, reservar passado do fold ou produzir previsões cronológicas internas.
- Registrar previsão por origem/horizonte/modelo e comparar perdas pareadas nas mesmas linhas OOS. Agregar depois por horizonte e por janela; não escolher o método pelo melhor agregado global.
- Manter os modelos opcionais (ARIMA/GARCH, conformal e floresta aleatória) fora da seleção primária até que a suite mínima esteja estável. Eles respondem perguntas adicionais, não tornam a evidência principal automaticamente mais forte.

Em suma: as três referências existentes são defensáveis, mas a suite mínima deve incluir persistência/random walk e **um** boosting quantílico. Isso cria comparações contra ausência de sinal, linearidade e não linearidade tabular antes de atribuir qualquer ganho à rede neural.

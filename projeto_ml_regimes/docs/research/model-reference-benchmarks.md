# Modelos de referência para a investigação A2

A comparação usa exatamente as mesmas origens elegíveis, 34 features Statistical
Candle M5, targets, folds WFA e informação temporal para todos os modelos. Não
há seleção diferenciada de features, correção posterior ou uso de OOS para
ajuste.

## Suite fixa

| Modelo | Papel |
|---|---|
| Empírico incondicional | Frequências de direção e quantis históricos dos próprios targets na IS; piso sem features. |
| GLM | Logística multinomial L2 para direção e Ridge com calibração cronológica de resíduos para quantis contínuos; contraste linear regularizado. |
| Histogram Gradient Boosting | Referência tabular não linear, probabilística para direção e quantílica para targets contínuos. |
| FanMLP | Modelo multitarefa 34→16→132 sob o mesmo contrato de entradas e WFA. |

Transformações que cada família exige são ajustadas exclusivamente na IS. A
calibração cronológica também pertence à IS. A referência empírica permanece
incondicional; não se adicionam persistência, ARIMA, GARCH, conformal, florestas
ou ensembles nesta investigação.

## Comparabilidade

A avaliação OOS agrega somente depois de alinhar previsão e target por origem,
horizonte e modelo. Resultados incluem perdas probabilísticas, calibração,
cobertura, coerência, estabilidade e diferenciais pareados. Cruzamentos de
quantis e violações de domínio são medidos, nunca reparados.

Fontes de contexto: [scikit-learn — modelos lineares](https://scikit-learn.org/stable/modules/linear_model.html) e [Histogram Gradient Boosting](https://scikit-learn.org/stable/modules/ensemble.html).


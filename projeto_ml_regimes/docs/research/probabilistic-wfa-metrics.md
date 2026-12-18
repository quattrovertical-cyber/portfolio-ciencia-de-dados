# Métricas para WFA probabilístico

As métricas são calculadas exclusivamente em previsões OOS alinhadas por
origem, horizonte e modelo. Elas descrevem evidência preditiva; não inferem
rentabilidade nem autorizam correções posteriores.

## Direção

- Log loss e Brier para probabilidades Softmax.
- Diagnósticos de calibração e Brier por classe quando houver suporte.
- Acurácia, recall, balanced accuracy e matriz de confusão apenas como
  diagnósticos da classe modal.

## Targets contínuos

- Pinball loss por quantil e horizonte.
- MAE para mediana, RMSE, viés, cobertura e interval score.
- Cruzamentos de quantis, violações dos domínios dos targets e incoerências são
  contados e reportados, sem ordenação, truncamento ou reparo.
- Calibração probabilística, estabilidade temporal e diferenciais de perda
  pareados contra referências usam as mesmas linhas OOS.

Pesos aprendidos por Uncertainty Weighting não ponderam qualquer métrica OOS.
Resultados sobre targets integralmente observados e, se surgirem no futuro,
parcialmente imputados são reportados separadamente, sem pipelines paralelos.

Fonte de contexto: [scikit-learn — avaliação](https://scikit-learn.org/stable/modules/model_evaluation.html) e [Gneiting & Raftery (2007)](https://sites.stat.washington.edu/raftery/Research/PDF/Gneiting2007jasa.pdf).


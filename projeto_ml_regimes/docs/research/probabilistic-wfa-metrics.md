# Métricas para WFA probabilístico

Esta nota apoia uma decisão de métricas; não altera o contrato do projeto. As métricas devem ser calculadas exclusivamente sobre previsões OOS alinhadas por origem e horizonte, preservando modelo e baseline para a mesma linha.

## O contrato já cobre

- Probabilidades de direção: log loss e Brier avaliam a distribuição; acurácia, recall, balanced accuracy e matriz de confusão são diagnósticos da decisão modal. A calibração deve expor contagem dos bins.
- Quantis: pinball é o escore consistente para cada quantil; MAE avalia a mediana e RMSE o valor médio, portanto não substituem pinball.
- Intervalos: cobertura e largura explicam o comportamento, mas isoladamente premiam intervalos excessivamente largos ou estreitos.
- Coerência e skill contra baseline continuam diagnósticos/contrastes necessários, não uma medida única de qualidade.

Fonte: [scikit-learn — model evaluation](https://scikit-learn.org/stable/modules/model_evaluation.html) e [probability calibration](https://scikit-learn.org/stable/modules/calibration.html).

## Acréscimos não redundantes candidatos

1. **Interval score** para cada intervalo central: penaliza conjuntamente largura e distância das falhas de cobertura. Cobertura e largura permanecem como diagnóstico.
2. **Decomposição do Brier** (reliability, resolution, uncertainty), quando o suporte por classe/horizonte for suficiente. Ela evita chamar uma melhora de Brier de melhora de calibração sem evidência.
3. **Estabilidade temporal e por horizonte**: médias/medianas, dispersão e trajetórias por bloco/origem dos escores primários. Não é outro escore; revela degradação que o agregado oculta.
4. **Diferencial de perda pareado contra baseline**, por horizonte e nas mesmas linhas OOS. Se houver inferência formal, a incerteza deve respeitar dependência serial; inferência iid é inadequada.
5. **CRPS**, somente se o modelo fornecer uma distribuição univariada coerente (CDF, amostras, ensemble ou quantis suficientemente densos). Quantis esparsos devem continuar avaliados por pinball; CRPS não deve ser alegado como distribuição conjunta multihorizonte.

O interval score e CRPS são escores próprios discutidos na fonte original: [Gneiting & Raftery (2007)](https://sites.stat.washington.edu/raftery/Research/PDF/Gneiting2007jasa.pdf). A comparação de previsão com erros dependentes é tratada por [Diebold & Mariano (1995)](https://users.ssc.wisc.edu/~behansen/718/DieboldMariano1995.pdf).

## Limites

Não adotar F1, precisão ou ROC-AUC como substitutos de escores de probabilidade. Não selecionar por cobertura isolada ou promover ECE como métrica primária. Não afirmar significância por intervalos/testes iid sobre linhas WFA sobrepostas. Nenhuma destas métricas implica qualidade financeira ou uma distribuição conjunta válida entre horizontes.

# Statistical Candles

Pipeline de ciência de dados para previsão probabilística da direção e amplitude do movimento futuro do US500 em 5, 15, 30, 60 e 240 barras M1, incluindo redes neurais com backpropagation.

## Estado atual

Base integrada: 483.575 janelas, 50 features de distribuição, amplitude, trajetória e dinâmica, e 8 metadados. [Dataset de features](statistical_candles/data/analysis/multiscale_features.parquet). A etapa exploratória foi encerrada e arquivada.

O primeiro experimento escalar (deslocamento h=5) foi concluído: 98.613 amostras supervisionadas; treinamento neural e baselines executados, com diagnóstico interno desfavorável à rede. Evidências preservadas em [contrato histórico, §8.4](PREDICTIVE_PIPELINE.md). Não é resultado dos novos alvos.

O [contrato vigente, §0](PREDICTIVE_PIPELINE.md) estabelece direção com probabilidades de alta/baixa/neutro e amplitude futura com incerteza preditiva. Especificação operacional PRED-01R concluída (§0.5); PRED-02R concluída: 98.978 candidatos, 84 colunas, 10 alvos com máscaras individuais. PRED-03R concluída com aceite funcional sintético; próxima etapa PRED-04R: aprendizagem neural multihorizonte, depois validação principal WFA/WFO integral rolling, anchored e cluster, conforme Korotky. Refinamento de sinal separado, sem estratégia de trading no escopo atual. Nenhum treinamento multihorizonte executado.

## Organização

- [statistical_candles/](statistical_candles/): dados, features, engenharia e código preditivo.
- [METHODOLOGY.md](METHODOLOGY.md): metodologia e features.
- [testes_e_validacoes/](testes_e_validacoes/README.md): arquivo histórico da exploração e reprodução.
- [GOVERNANCE/](GOVERNANCE/): decisões e continuidade.
- [AGENTS.md](AGENTS.md): protocolo de trabalho.

Consulte o [cursor vigente](GOVERNANCE/PROJECT_STATE.md) antes de executar qualquer etapa. Ambiente Python/uv na raiz do repositório. Não repetir experimentos arquivados.

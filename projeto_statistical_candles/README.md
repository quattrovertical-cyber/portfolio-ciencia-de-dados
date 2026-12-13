# Statistical Candles

Pipeline de ciência de dados para construir features, treinar e avaliar modelos preditivos de preços a partir de dados M1 do US500, incluindo redes neurais com backpropagation.

## Estado atual

Base integrada: 483.575 janelas, 50 features de distribuição, amplitude, trajetória e dinâmica, e 8 metadados. O dataset de features está disponível em [multiscale_features.parquet](statistical_candles/data/analysis/multiscale_features.parquet). A etapa exploratória foi encerrada e arquivada; não é pré-requisito adicional para treinamento.

O roteiro aprovado inclui especificação do problema preditivo, dataset supervisionado, baselines, treinamento neural e validação principal por Walk-Forward Analysis / Optimization (WFA/WFO) integral, nos modos rolling, anchored e cluster, com relatório estatístico IS/OOS. Treinamento ainda não iniciado. [Contrato supervisionado PRED-01](PREDICTIVE_PIPELINE.md) aprovado, com WFA obrigatório.

## Organização

- [statistical_candles/](statistical_candles/): dados de origem, features, engenharia reutilizável e pipeline preditivo.
- [METHODOLOGY.md](METHODOLOGY.md): metodologia e features.
- [testes_e_validacoes/](testes_e_validacoes/README.md): arquivo histórico separado da exploração, testes, validações e reprodução científica.
- [GOVERNANCE/](GOVERNANCE/): planejamento, decisões e continuidade.
- [AGENTS.md](AGENTS.md): protocolo de trabalho.

Consulte o [cursor vigente](GOVERNANCE/PROJECT_STATE.md) e o [roteiro aprovado](GOVERNANCE/STRATEGIC_REDIRECTION.md). Ambiente Python/uv na raiz do repositório. Não executar os experimentos arquivados como parte do pipeline corrente.

PRED-02: [executor do dataset supervisionado](statistical_candles/src/predictive/build_supervised_dataset.py) concluído e aceito: 98.613 amostras supervisionadas, 50 features e 62 colunas totais; PRED-03: modelos zero/Ridge com aceite funcional. PRED-04: rede neural com backpropagation explícita, verificação funcional aprovada; configuração aprovada; primeiro treinamento real concluído; diagnóstico interno desfavorável à rede frente aos baselines. Próxima etapa: validação WFA/WFO. Consulte [contrato e instruções](PREDICTIVE_PIPELINE.md#6-pred-02--implementação-publicada-execução-local-pendente).

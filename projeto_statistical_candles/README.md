# Statistical Candles

Investigação estatística multiescala do comportamento de preços, baseada nas observações M1 originais do US500. O objetivo é testar regularidades entre escalas sem presumir fractalidade ou capacidade preditiva.

## Documentação científica
- [Metodologia, dados, características e ambiente](METHODOLOGY.md).
- [Fundação, integração, descritiva e escalonamento](EXPERIMENTS/FOUNDATION.md).
- [Modelos nulos global, A/B e C](EXPERIMENTS/NULL_MODELS.md).
- [Auditoria de fronteiras artificiais](EXPERIMENTS/BOUNDARY_AUDIT.md).
- [Protocolo de reprodução independente](EXPERIMENTS/INDEPENDENT_REPRODUCTION.md).
- [Código e dados](statistical_candles/).

## Reprodução e continuidade
O ambiente utiliza Python e uv; comandos e dependências estão em METHODOLOGY.md. Consultar o protocolo específico antes de executar experimentos; não repetir etapas concluídas sem justificativa. Janelas sobrepostas são dependentes e percentis empíricos não são p-valores.

Para continuidade do trabalho: [GOVERNANCE/](GOVERNANCE/) reúne a infraestrutura de condução: [protocolo](GOVERNANCE/AGENTS.md), [estado vigente](GOVERNANCE/PROJECT_STATE.md), [síntese científica](GOVERNANCE/SCIENTIFIC_CONTEXT.md) e [índice seletivo](GOVERNANCE/PROJECT_INDEX.md). Os arquivos AGENTS.md e PROJECT_STATE.md na raiz são apenas localizadores de compatibilidade.

O [README anterior integral](https://github.com/quattrovertical-cyber/portfolio-ciencia-de-dados/blob/c7df9020b2c0e4225cf81d89d7b48a79df5d7e70/projeto_statistical_candles/README.md) permanece no Git; suas indicações de retomada são históricas.

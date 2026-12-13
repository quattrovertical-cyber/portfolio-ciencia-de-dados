# Statistical Candles

O objetivo principal é construir um dataset de features para treinamento e avaliação de modelos preditivos de preços, inclusive redes neurais com backpropagation. A estatística multiescala sobre M1 do US500 é exploratória e instrumental; a hipótese de similaridade entre escalas motiva testes futuros de transferência, por exemplo M1→D1, sem pressupor fractalidade. [Revisão estratégica e proposta de redirecionamento](GOVERNANCE/STRATEGIC_REDIRECTION.md), 2026-12-13.

## Avanços científicos e computacionais

A base contém 100.000 observações M1 e 483.575 janelas móveis em cinco escalas. Os experimentos descritivos, de escalonamento e com modelos nulos foram documentados; a auditoria de fronteiras artificiais foi recuperada e especificada para reprodução independente.

O gate preparatório SC-013.G0 registrou preflight PASS, testes sintéticos 10/10, benchmark de seis configurações (24 execuções PASS), auditoria de 588 artefatos (528 hashes originais coincidentes) e teste de interrupção/retomada paralela PASS em sandbox. A configuração de quatro workers e batch 2048 obteve speedup mediano de 2,03× frente ao baseline serial no benchmark local. A validação operacional posterior do ledger e do driver integrado também foi aprovada em escopos delimitados. A decisão de proporcionalidade (§14.12.17) prioriza a revisão de suficiência de G0 sobre refinamentos adicionais da infraestrutura. G0 foi posteriormente aceito e SC-013 concluída em 2026-12-13: 100 lotes, 1.000 réplicas, 6.000 linhas de cobertura, 80.000 de métricas e 80.000 contagens pareadas, consolidação PASS segundo verificador local. O aceite da reprodução não implica prova de fractalidade, causalidade ou previsão. SC-014 permanece suspensa; a proposta de redirecionamento preditivo aguarda aceite. Nenhum treinamento iniciado. Consultar [estado vigente](GOVERNANCE/PROJECT_STATE.md) e [evidências e ressalvas](EXPERIMENTS/INDEPENDENT_REPRODUCTION.md), §§14.12.16–21, antes de executar qualquer etapa.

## Documentação científica
- [Metodologia, dados, características e ambiente](METHODOLOGY.md).
- [Fundação, integração, descritiva e escalonamento](EXPERIMENTS/FOUNDATION.md).
- [Modelos nulos global, A/B e C](EXPERIMENTS/NULL_MODELS.md).
- [Auditoria de fronteiras artificiais](EXPERIMENTS/BOUNDARY_AUDIT.md).
- [Protocolo de reprodução independente](EXPERIMENTS/INDEPENDENT_REPRODUCTION.md).
- [Código e dados](statistical_candles/).

## Reprodução e continuidade
O ambiente principal utiliza Python e uv a partir da raiz do repositório; consultar o ambiente congelado e os comandos vigentes em [METHODOLOGY.md](METHODOLOGY.md), §8. Executores novos ou revisados seguem o padrão de barras de progresso do AGENTS.md. Consultar o protocolo específico antes de executar experimentos; não repetir etapas concluídas sem justificativa. Janelas sobrepostas são dependentes e percentis empíricos não são p-valores.

Para continuidade do trabalho: [AGENTS.md](AGENTS.md) é o protocolo completo e ponto de entrada. [GOVERNANCE/](GOVERNANCE/) reúne a infraestrutura de continuidade: [estado vigente](GOVERNANCE/PROJECT_STATE.md), [síntese científica](GOVERNANCE/SCIENTIFIC_CONTEXT.md) e [índice seletivo](GOVERNANCE/PROJECT_INDEX.md).

O [README anterior integral](https://github.com/quattrovertical-cyber/portfolio-ciencia-de-dados/blob/c7df9020b2c0e4225cf81d89d7b48a79df5d7e70/projeto_statistical_candles/README.md) permanece no Git; suas indicações de retomada são históricas.

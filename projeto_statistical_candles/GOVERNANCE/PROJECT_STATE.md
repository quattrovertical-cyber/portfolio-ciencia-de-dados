# Statistical Candles — estado operacional

## CURSOR CANÔNICO — leitura inicial obrigatória
- Objetivo principal: dataset de features para treinamento e avaliação de modelos preditivos, inclusive redes neurais com backpropagation. Desenvolvimento e validação em M1; aplicação posterior no terminal de trading está fora do escopo. Roteiro PRED-01–05 aprovado pelo pesquisador em 2026-12-13; PRED-06 retirado. Estatística exploratória encerrada, sem prova fractal como pré-requisito. SC-014–017 fora do caminho crítico, histórico preservado; não iniciar automaticamente.
- Arquivamento concluído: testes_e_validacoes/ reúne relatórios, scripts de exploração/validação, resultados, testes e reprodução SC-013. Commit a8de174bd8216aedab8d6f794478681354296175: 2729 arquivos movidos, todos com blobs idênticos; inventários não truncados, 2785 arquivos antes/depois, sem perda. Snapshot anterior b897204801d259d3d16cac4473513c81dd5d4b9a para reprodução histórica, não executar arquivos arquivados diretamente. README do arquivo explica caminhos antigos. Dados de origem, features e engenharia reutilizável permanecem em statistical_candles/; nenhuma alteração computacional nem reexecução realizada.
- Dataset integrado statistical_candles/data/analysis/multiscale_features.parquet, blob 95eb4ec3d7d1bdfeb81f7b06839d56a063713b52, 483575 linhas/58 colunas conforme auditoria anterior, 50 features (24 distribuição, 9 amplitude, 11 trajetória, 6 dinâmica), 8 metadados, janelas M5–M120 construídas de M1. Preservar originais; não confundir resolução, janela e horizonte. Alvo, horizonte, instante, splits e treinamento não implementados conforme fontes recuperadas. Não tratar janelas sobrepostas como independentes; alinhar por disponibilidade, não início comum.
- SC-013 concluída e aceita no escopo CP-034, 100/100 lotes, 1000 réplicas, consolidação PASS. Evidência histórica em testes_e_validacoes/EXPERIMENTS/INDEPENDENT_REPRODUCTION.md §14.12.21 blob 49dfb739e5427bfb9b68cbd44f18199e4ee2c81e; resultado global d93c565e0b162229e97f20f3c6868a275d2c5bd7. Não repetir produção histórica nem inferir capacidade preditiva. Checkpoints congelados preservados.
- Unidade PRED-01 iniciada — DOCUMENTAÇÃO PENDENTE: especificar contrato supervisionado em M1 (alvo, horizonte, instante de disponibilidade, unidade de amostra, métrica primária, regras de gaps e validação temporal). A unidade não executa treinamento; PRED-02–05 dependem dos critérios aprovados. A intervenção atual é exclusivamente administrativa; nenhum cálculo/modelagem iniciado. Não abrir novos estudos auxiliares sem risco material para decisão preditiva.
- TCC único | PRED-01 | N1/N2: fontes GOVERNANCE/STRATEGIC_REDIRECTION.md blob 6997f1083eda71d7a3a0016eff390004f8b19f41, METHODOLOGY.md blob 6848b9dbeeb585d80b2fb98eecb56405462f45fe, GOVERNANCE/SCIENTIFIC_CONTEXT.md blob 371ab35c7bba257a0a78c38ddf176ebc61b4d27d, GOVERNANCE/PROJECT_INDEX.md blob b2ea3d9a7e30df250af50f5157fbc2d71600c066. Condição de avanço: contrato aprovado, sem vazamento temporal e critério objetivo de avaliação; treinamento somente após dataset supervisionado adequado. Revisão documental direcionada; arquivos históricos congelados, links internos antigos podem exigir snapshot anterior; não alegar teste de execução pós-movimentação.
## FIM DO CURSOR CANÔNICO

## Backlog vigente
- PRED-01 — contrato supervisionado.
- PRED-02 — dataset supervisionado e separação temporal.
- PRED-03 — baselines.
- PRED-04 — treinamento neural com backpropagation.
- PRED-05 — avaliação final fora da amostra.

Histórico SC-001–013 preservado; SC-014 suspensa, SC-015/016 condicionais a risco material, SC-017 consistência documental incorporada à rotina. PRED-06 retirado. [Arquivo histórico](../testes_e_validacoes/README.md). [Roteiro aprovado](STRATEGIC_REDIRECTION.md).

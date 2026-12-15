# O que a exploração do US500 estabeleceu

Síntese de encerramento da etapa exploratória · MIG-01.6 · 15/12/2026

**Decisão científica.** A estrutura dos movimentos justificou testar se informações passadas melhoram estimativas futuras fora da amostra. O estudo exploratório comparou propriedades de janelas já observadas. Não mediu o ganho preditivo futuro. A reprodução SC-013 encerrou a verificação histórica no escopo CP-034. A exploração de similaridade entre escalas está encerrada.

## Da hipótese à decisão

1. **Representação.** Partimos de 100.000 barras M1 do US500 e construímos janelas móveis M5, M15, M30, M60 e M120. A integração produziu 483.575 janelas com 50 descritores (24 de distribuição, 9 de amplitude, 11 de trajetória e 6 de dinâmica) e 8 metadados. Houve 91.313 inícios comuns. Janelas sobrepostas são dependentes. Um mesmo início não torna simultaneamente disponíveis os fechamentos de todas as escalas. [Fundação, §§11–13](documentation/FOUNDATION.md).
2. **Escala.** Amplitude e dispersão dos níveis cresceram com expoentes próximos de 0,5. Distância percorrida e contagem de movimentos cresceram aproximadamente de forma linear. Eficiência direcional e proporções de sequências máximas diminuíram. O tamanho da janela e a construção matemática das medidas também podem produzir esses padrões. Não se demonstrou fractalidade.
3. **Ordem temporal.** Os nulos global, condicionais A/B e em blocos C alteraram diferentes componentes da sequência. A eficiência original ficou relativamente baixa frente aos nulos. Em C o contraste persistiu em M15–M120 mesmo com blocos de 120 incrementos. A distância por incremento variou com a escala, relativamente baixa em M5–M30, próxima ao nulo em M60 e elevada em M120. Preservar o resultado negativo da validação inicial da alternância. Zeros iniciais podiam gerar alternância fictícia. Usar somente as séries corrigidas identificadas em [Modelos nulos, §§14.2–10](documentation/NULL_MODELS.md).
4. **Fronteiras.** A auditoria separou janelas limpas e contaminadas por junções artificiais. A cobertura varia com escala e bloco. Grupos vazios ou esparsos e seleção pela posição das fronteiras impedem atribuição causal direta. Percentis empíricos não são p-valores. [Cobertura e oito métricas, §14.12](documentation/BOUNDARY_AUDIT.md).
5. **Reprodução.** SC013_PROD_001 foi aceita com 100 lotes, 1.000 réplicas, 6.000 linhas de cobertura, 80.000 de métricas e 80.000 contagens pareadas adicionais. O verificador histórico registrou zero discrepâncias inexplicadas nos critérios implementados. A evidência preserva falhas, retomada e restrições de recursos. [Resultado e identificadores, §14.12.21](documentation/INDEPENDENT_REPRODUCTION.md).

## Limites históricos que permanecem

| Registro | Evidência recuperada | O que permanece sem comprovação |
|---|---|---|
| SC-009 / CP-004 | Relato de conferências agregadas, CSVs e verificações posteriores de cobertura | Comando, log integral e versão exata da auditoria inicial, inclusive a verificação histórica das junções com block_shuffle_replicates.csv |
| SC-010 / CP-006 | Parte das médias de cobertura relatadas e sínteses verificadas posteriormente em SC-011 | Diferenças pareadas, conclusões e ressalvas completas da interpretação original |
| SC-011 / SC-013 | Reconciliação de oito métricas e reprodução delimitada | Os resumos não recuperam todas as posições de fronteira. As contagens pareadas adicionais não restituem a contagem histórica ausente da alternância |

Fontes [CP-004 a CP-006](../../GOVERNANCE/CHECKPOINTS/LEGACY_CP000_CP038.md#L157-L175) e [§14.12.11](documentation/BOUNDARY_AUDIT.md). A inspeção dos arquivos atuais não localizou registros primários que preencham essas lacunas. Os quatro logs .log encontrados no acervo exploratório pertencem à validação de driver de SC-013. Manter SC-009 e SC-010 como registradas. Não reconstruir retrospectivamente o que o pesquisador teria concluído.

## O que passou ao pipeline

Aproveitaram-se a engenharia M1, os descritores, o controle de lacunas, os cuidados com sobreposição e a necessidade de alinhar por disponibilidade. A hipótese aberta é se a organização passada informa direção, localização, deslocamento, amplitude, excursões e eficiência futuras, mesmo sob equilíbrio marginal entre altas e baixas. Eficiência não mede duração da persistência. Amplitude não equivale a volatilidade. A influência algorítmica permanece conjectural.

A [revisão estratégica](../../GOVERNANCE/STRATEGIC_REDIRECTION.md) explica por que as auditorias auxiliares deixaram de condicionar a modelagem. O [contrato preditivo, §§0.15–0.16 e 3](../../PREDICTIVE_PIPELINE.md) exige validação temporal própria. Esta síntese não avalia PRED-05. Instruções históricas de continuidade são substituídas pelo [cursor vigente](../../GOVERNANCE/PROJECT_STATE.md).

Para inspecionar código, entradas e evidências, consultar o [guia de reprodução](REPRODUCTION.md) e a [matriz dos 37 arquivos](../../GOVERNANCE/MIG_01_LEGACY.md).

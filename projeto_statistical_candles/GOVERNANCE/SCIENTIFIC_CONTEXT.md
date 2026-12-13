# Statistical Candles — contexto científico

Síntese de navegação, não evidência primária nem cursor operacional. Base: documentos científicos no [índice](PROJECT_INDEX.md), migrados do README histórico (blob bd2943380b74746d20f84208987e599f4a9bc392), e [índice de checkpoints](CHECKPOINTS/INDEX.md), até CP-038. Estado vigente exclusivamente em [PROJECT_STATE.md](PROJECT_STATE.md). Consultar as seções indicadas antes de aprofundar ou revisar conclusões.

## Identidade e hipóteses
Investigar estatisticamente semelhanças e diferenças do comportamento de preços entre escalas, sem presumir fractalidade. Hipótese central: estruturas observadas em escalas menores podem apresentar características semelhantes em maiores. Investigar relações amplitude/trajetória/dinâmica, recorrência, regimes e propriedades de escala. Uma aplicação futura é estudar capacidade preditiva com aprendizado de máquina; coerência estatística não demonstra previsão. A etapa atual não autoriza ML. [seções científicas §§1,10,14.11; CP-038.]

## Desenho e base
US500, MetaTrader 5, 100.000 registros M1 de 02/09/2026 a 11/12/2026, tick volume; janelas móveis M5/M15/M30/M60/M120 diretamente da base original, avanço de uma observação, sem cruzar gaps. Quatro famílias: Distribution, Amplitude, Trajectory, Dynamics. Integração documentada: 483.575 janelas, 58 colunas, 50 métricas; 91.313 inícios comuns para comparações pareadas. Janelas sobrepostas dependentes; não tratar como amostras independentes. [seções científicas §§2–6,11,13,14.1; backlog SC-001–005.]

## Evidências descritivas e interpretação
- Geometria: proporção média do corpo ~45,6–46,8% e posição média do fechamento ~49,6–50,8% nas cinco escalas. Estabilidade de médias não demonstra invariância de distribuições.
- Escalonamento: beta da mediana de close_std ~0,50047 (dispersão dos níveis de preço, não retornos), amplitudes absolutas ~0,5, path_length ~1,097, directional_efficiency ~−0,561. Cinco pontos agregados e R² elevado não provam lei de potência; construção matemática das métricas e cancelamento podem explicar parte dos padrões.
- Distância média por incremento aproximadamente estável na descritiva; eficiência direcional diminui com escala. Assimetria/curtose elevadas em várias métricas; estimadores em janelas curtas instáveis, extremos não devem ser removidos automaticamente.
[seções científicas §§12.3–4,13.3–5.]

## Experimentos nulos e razão das escolhas
Comparar trajetória observada com randomizações que preservam propriedades selecionadas e alteram organização temporal. O global embaralha incrementos válidos (30 réplicas, seed 20261213); A embaralha sinais não nulos preservando magnitudes/zeros, B embaralha magnitudes preservando sinais/zeros (200 réplicas por modelo, seed 20261214). A preserva distância por incremento; B preserva taxas de sinais, alternância e corridas máximas. Alternância corrigida: zeros iniciais não geram transição fictícia; menos de dois sinais não nulos implica NaN, não zero. Resultados anteriores à correção descartados.
- Eficiência direcional original menor que as distribuições global/B em todas as escalas (abaixo de q05); A abaixo de q05 em M5–M60, M120 percentil 6,5%. A/B modificam pareamento sinal–magnitude, não isolam mecanismos puros; efeitos não são aditivos.
- Distância por incremento original relativamente baixa em M5–M30 e elevada em M120 frente a global/B; M60 intermediária. Alternância corrigida próxima de 0,5 e dentro da faixa global; sequências positivas e negativas não exibem padrão simétrico uniforme.
- Modelo C preserva pareamento sinal–magnitude e ordem dentro de blocos de 5/15/30/60/120 incrementos, com permutação dentro de segmentos, incluindo bloco final curto; 200 réplicas por bloco, seed 20261215. Eficiência original permanece inferior à distribuição nula em M15–M120 mesmo com blocos 120 segundo interpretação registrada; distância mantém contraste por escala. Fronteiras e mudança de posição de blocos impedem atribuir a diferença a um mecanismo único.
[seções científicas §§13.6,14.2–10.] Percentis empíricos não são p-valores; zero não significa probabilidade zero. Resultados específicos a ativo, período, resolução e amostra.

## Auditoria de fronteiras: evidências recuperadas, não reprodução
A auditoria reconstrói modelo C e classifica janelas limpas (zero fronteiras artificiais) ou contaminadas; compara original/sintético nos mesmos inícios, por réplica, bloco, escala e grupo. Oito métricas: eficiência direcional, distância por incremento, taxas +/−/0, alternância, razões das maiores corridas +/−. CSVs versionados de cobertura e métricas; SC-011 concluiu recuperação/agregação documental.
- Cobertura: 6.000 registros; diminui com escala e aumenta com bloco. Mesmo bloco 120, apenas ~10,05% de inícios limpos nas cinco escalas; bloco 5/M15 somente 44 réplicas não vazias, bloco 30/M120 somente 11.
- Eficiência: diferença sintético−original média positiva em 25/25 células contaminadas; 4.996/5.000 registros contaminados positivos. Nas 18 células limpas com 200 réplicas válidas, módulo da média ≤0,00112. Associação diagnóstica, não efeito causal isolado.
- Distância: médias contaminadas positivas em M5–M30 e negativas em M120 em todos os blocos; M60 muda de sinal no bloco 120. Seleção, posição dos módulos e cobertura desigual podem explicar contrastes.
- Demais métricas: resultados agregados específicos por bloco/escala nas §§14.12.5–10; não generalizar sinal ou invariância. median_difference é mediana das diferenças pareadas, não diferença de medianas. Alternância possui populações marginais potencialmente distintas e contagem pareada histórica ausente.
- Limitações: grupo vazio não implica diferença zero; limpas não representam necessariamente população completa. SC-009/010 permanecem REGISTRADAS: log/comando integral e verificação histórica de junções não recuperados (CP-004); interpretação histórica integral ausente (CP-006). Recuperação SC-011 não equivale à reprodução.
[seções científicas §§14.12.1–11; CP-008/010/012/014/016/018/020/022/024/026/028.]

## Decisões vigentes e próxima investigação
SC-012 especificada, concluída como especificação; SC-013.G0 em execução. SC-013.G0 deve validar ambiente, entradas, implementação independente, casos sintéticos e eficiência antes da produção. O manifesto CP-030 fixa oito entradas e referências; ambiente alvo CP-032 revisado: Windows 11 AMD64, CPython 3.13.18, NumPy 2.5.5, pandas 3.1.2, PyArrow 26.0.1, ambiente principal uv; versões e lock confirmados no artefato de preflight local; PCG64 relatado anteriormente, ambiente histórico não identificado. RNG único PCG64, seed 20261215, ordem de consumo preservada. Código separado, sem importar funções do original; comparação integral por chaves, inteiros/máscaras/metadados exatos, reais dentro de 1e-9 + 1e-12 × |referência|, fechamento interno de taxas 1e-12 absoluto. 50 lotes consecutivos de dez réplicas, 6.000 linhas de cobertura e 80.000 de métricas esperadas; nenhum lote confirmado. Workers candidatos determinísticos, coordenador RNG único; benchmark e equivalência antes de adoção; serial validado como alternativa. [seções científicas §§14.12.12–16; CP-030/032/034/035a/036/038.]

G0: preflight local persistido PASS, integridade canônica 11/11 (sete exatos, quatro textos normalizados CRLF→LF), 99.927 incrementos válidos e 91.313 inícios comuns. Módulos independentes de permutação/fronteiras e métricas/agregação publicados, ainda sem testes funcionais. Comparação integral, coordenador, sintéticos e benchmark pendentes; nenhuma réplica. A evidência de preparação não confirma os contrastes históricos nem o gate completo. Detalhes e limites em §14.12.16.

## Questões abertas e critérios de revisão
1. Reprodução independente satisfaz invariantes, chaves, máscaras e tolerâncias sem discrepâncias inexplicadas? Igualdade de resumos não prova identidade histórica de todas as fronteiras.
2. Quais contrastes resistem à análise de sensibilidade de cobertura, seleção e posição dos blocos (SC-014)?
3. É necessário nulo alternativo (SC-015)? Block bootstrap ou permutação circular são possibilidades registradas, não decisões aprovadas; SC-016 condicional. SC-017 revisa consistência documental.
4. A fundamentação estatística justificará investigação futura de capacidade preditiva? Nenhuma validação preditiva realizada.

Não inferir causalidade, fractalidade, lei de potência, horizonte de memória ou previsão a partir dos resultados atuais. Preservar evidências discordantes; contestar hipóteses mediante justificativa e revisão versionada, sem alterar critérios retrospectivamente. A síntese deve ser atualizada quando fatos/decisões relevantes mudarem, não a cada lote; detalhes ficam nas fontes.

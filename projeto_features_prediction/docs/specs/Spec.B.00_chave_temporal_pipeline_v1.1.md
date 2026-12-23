# Spec.B.00 — Chave Temporal do Pipeline

**Versão:** v1.1  
**Data:** 2026-12-23  
**Estado:** aprovada  
**Substitui:** Spec.B.00 v1.0  
**Motivo da revisão:** integrar a regra aprovada de imputação auditável para lacunas M1 intrassessão do US500 Tickmill, preservando a proibição de candles artificiais em períodos sem negociação prevista.  
**Normativos de origem:** `SDD.md` v1.0, `pipeline.md` v1.1 e Spec.C.00 v1.0

## 1. Objetivo

Definir contratos temporais únicos, determinísticos e independentes para:

1. composição de features;
2. segmentação temporal do Walk-Forward Analysis (WFA);
3. definição do horizonte nominal e da observação efetiva dos alvos.

A Spec não define fórmulas de features ou alvos, fonte dos dados, frequência, fuso horário, purging, embargo, maturação ou critérios mínimos de amostra.

## 2. Princípios obrigatórios

- Toda duração é expressa em dias corridos.
- O calendário operacional de cada ativo é o contrato versionado da fonte de dados.
- Não criar candles artificiais em períodos sem negociação prevista.
- Para o `US500` M1 da Tickmill, lacunas intrassessão previstas são imputadas exclusivamente conforme a Spec.C.00.
- Fins de semana, feriados, pausas, fechamentos e exceções de calendário permanecem sem candle artificial.
- Cada ativo usa seu próprio calendário observado.
- Não há alinhamento sintético entre ativos nesta Spec.
- As chaves de features, WFA e alvos são independentes.
- Uma decisão de elegibilidade não pode alterar silenciosamente os limites temporais de uma janela ou ciclo.

## 3. Contrato temporal de entrada

Cada ativo deve fornecer observações temporalmente ordenadas, contendo ao menos:

| Campo | Tipo | Semântica |
|---|---|---|
| `asset_id` | texto | Identificador do ativo. |
| `timestamp` | datetime | Instante normalizado da observação. |
| `calendar_date` | data | Data de calendário associada ao timestamp, conforme a convenção do contrato de dados. |
| `observation_id` | texto ou inteiro | Identificador único da observação. |
| `is_imputed` | booleano | Indica observação reconstruída pelo contrato de dados. |

Para cada `asset_id`, `timestamp` deve ser estritamente crescente. A camada temporal preserva `is_imputed` e não exclui observações imputadas. Duplicidades, timezone, sessões, fechamento, mudanças de horário e imputação pertencem à Spec de dados; para `US500` M1 Tickmill, são definidos pela Spec.C.00.

Se essa condição não for atendida, a observação não pode ser usada pela camada temporal.

## 4. Convenções gerais

Para uma observação de referência em `t`, seja `d(t)` sua `calendar_date`.

- `d(t) - D`: subtração de `D` dias corridos.
- `d(t) + H`: soma de `H` dias corridos.
- Intervalos de WFA usam convenção semiaberta: `[início, fim)`.
- Uma feature calculada em `t` pode usar informação disponível até `t`, inclusive; jamais informação posterior.
- Observações imputadas preservam seu timestamp esperado e sua marca de auditoria.
- Uma data sem negociação prevista não recebe observação artificial.

## 5. Chave temporal de features

### 5.1 Chaves confirmadas

| Chave | Duração |
|---|---:|
| W7 | 7 dias corridos |
| W15 | 15 dias corridos |
| W30 | 30 dias corridos |
| W90 | 90 dias corridos |
| W180 | 180 dias corridos |
| W365 | 365 dias corridos |

### 5.2 Janela de seleção

Para uma observação em `t` e duração `D`, a janela temporal da feature é:

\[
F(t,D)=\{s \mid d(t)-D \le d(s)\le d(t)\}
\]

Logo, a janela inclui a observação de referência, quando ela existir, e todas as observações canônicas disponíveis desde a data inicial inclusiva, inclusive as imputadas pelo contrato de dados.

A quantidade de observações dentro da janela não é fixa e não deve ser inferida a partir de `D`.

### 5.3 Elegibilidade

A chave temporal não encurta uma janela por falta de histórico.

Cada Spec de feature deverá definir:

- quantidade ou condição mínima de observações;
- tratamento de valores inválidos;
- elegibilidade da observação;
- valor de saída quando a condição mínima não for atendida.

Até isso ser definido, a camada temporal deve fornecer a janela canônica integral, preservando marcas de auditoria e sem presumir que ela é suficiente.

## 6. Chave temporal de WFA

### 6.1 Configuração inicial

| Segmento | Duração |
|---|---:|
| Treinamento (`L`) | 90 dias corridos |
| Validação | 30 dias corridos |
| Teste OOS | 30 dias corridos |
| Deslocamento | 30 dias corridos |

O treinamento é móvel (*rolling*), não expansivo.

`L` é parametrizável para experimentos futuros. Valores candidatos já discutidos: 180, 365, 730 e 1095 dias. A lista de valores autorizados será definida pela Spec de WFA.

### 6.2 Definição dos segmentos

Para uma data de encerramento exclusiva `T`:

\[
\begin{aligned}
Train(T,L) &= [T-(L+60),T-60)\\
Validation(T) &= [T-60,T-30)\\
Test(T) &= [T-30,T)
\end{aligned}
\]

O ciclo subsequente é:

\[
T_{i+1}=T_i+30\text{ dias corridos}
\]

Uma observação pertence ao segmento cujo intervalo contém sua `calendar_date`.

### 6.3 Escopo da chave de WFA

Esta Spec define somente os limites calendáricos candidatos dos segmentos. Ela não autoriza:

- alterar os limites devido a baixa contagem de observações;
- expandir ou encurtar treino, validação ou teste;
- executar purging, embargo ou maturação;
- decidir se um ciclo possui amostra suficiente;
- treinar modelo algum.

A futura Spec de WFA definirá critérios quantitativos de elegibilidade, falha, auditoria e execução. Se tais critérios não forem cumpridos, o ciclo deverá ser explicitamente marcado inelegível; suas fronteiras temporais permanecem inalteradas.

## 7. Chave temporal de alvos

### 7.1 Horizontes confirmados

| Chave | Horizonte |
|---|---:|
| H1 | 1 dia corrido |
| H5 | 5 dias corridos |
| H30 | 30 dias corridos |

### 7.2 Data nominal e observação efetiva

Para uma observação de origem em `t` e horizonte `H`:

\[
d_{nominal}(t,H)=d(t)+H
\]

A observação efetiva é a primeira observação do mesmo ativo cuja data seja igual ou posterior à data nominal:

\[
\tau(t,H)=\min\{s \mid d(s)\ge d_{nominal}(t,H)\}
\]

Devem ser preservados, por alvo:

| Campo | Semântica |
|---|---|
| `origin_timestamp` | Timestamp da observação em `t`. |
| `origin_date` | `d(t)`. |
| `horizon_key` | H1, H5 ou H30. |
| `nominal_target_date` | `d(t) + H`. |
| `effective_target_timestamp` | Timestamp de `τ(t,H)`. |
| `effective_target_date` | `d(τ(t,H))`. |
| `calendar_delay_days` | `effective_target_date - nominal_target_date`. |

Se não existir observação em ou após a data nominal dentro do histórico disponível, o alvo é inelegível. Não é permitido imputar uma observação futura.

A semântica do valor-alvo — endpoint para direção e retorno à média, ou evento dentro do horizonte para fadiga — permanece fora desta Spec e deverá ser definida pela Spec de alvos.

## 8. Ordem operacional

Para cada ativo:

1. validar a entrada temporal normalizada;
2. ordenar por `timestamp`;
3. calcular as janelas de feature para cada `t` e cada chave `W`;
4. calcular segmentos calendáricos de WFA para cada `T` e `L`;
5. localizar `τ(t,H)` para cada origem `t` e horizonte `H`;
6. registrar explicitamente observações ou alvos inelegíveis, preservando `is_imputed`, sem mover fronteiras.

## 9. Critérios de validação

A implementação desta Spec deve demonstrar, no mínimo:

- W7, W15, W30, W90, W180 e W365 usam dias corridos, não número de candles;
- ausência em período sem negociação prevista não gera observação nova;
- candles imputados conforme a Spec.C.00 são preservados e aceitos;
- a primeira sessão posterior à data nominal é usada no alvo;
- `calendar_delay_days` é preservado;
- segmentos de WFA não se sobrepõem no mesmo ciclo;
- o ciclo seguinte avança exatamente 30 dias corridos;
- o tamanho de `Train` é móvel e igual a `L`;
- nenhuma observação posterior a `t` participa de feature calculada em `t`;
- calendários de ativos distintos não são combinados artificialmente;
- falta de histórico não desloca nem reduz silenciosamente uma janela.

## 10. Dependências e limites

| Tema | Situação |
|---|---|
| Entrada M1 US500 Tickmill, timezone, sessões, qualidade e imputação | Spec.C.00 v1.0 |
| Fórmulas e mínimos por feature | Dependência das Specs de features. |
| Valor e semântica dos alvos | Dependência das Specs de alvos. |
| Purging, embargo e maturação | Dependência da futura Spec de WFA. |
| PCA | Fora de escopo; reservado à Spec.A.00. |
| Modelos, calibração e métricas finais | Fora de escopo. |

## 11. Pendências

Nenhuma pendência essencial permanece dentro do escopo da Spec.B.00.

## 12. Histórico de versões

| Versão | Data | Alteração | Estado |
|---|---|---|---|
| v1.0 | 2026-12-23 | Primeira versão formal aprovada. | Substituída por v1.1. |
| v1.1 | 2026-12-23 | Integra a regra de imputação intrassessão da Spec.C.00 e preserva a proibição de candles artificiais fora de sessões previstas. | Aprovada |

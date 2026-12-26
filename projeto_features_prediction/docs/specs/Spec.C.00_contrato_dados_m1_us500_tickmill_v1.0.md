# Spec.C.00 — Contrato de Dados M1 US500 Tickmill

**Versão:** v1.0  
**Data:** 2026-12-23  
**Estado:** aprovada  
**Dependências:** `SDD.md` v1.0; `pipeline.md` v1.0; Spec.B.00 v1.0

## 1. Objetivo

Definir a ingestão, normalização, validação, reconstrução auditável de lacunas intrassessão e saída canônica dos candles M1 do CFD `US500`, exportados do MetaTrader 5 da Tickmill.

## 2. Escopo

Inclui:

- arquivos CSV/TXT nativos do MT5;
- candles M1 já fechados;
- formato de colunas MQL5;
- horário de servidor Tickmill e conversão para UTC;
- calendário de negociação específico do CFD;
- validação de dados brutos;
- imputação de lacunas ocorridas em períodos com negociação prevista;
- logs e metadados de auditoria.

Não inclui:

- ticks, candles M5 ou outras frequências;
- fórmulas de features;
- alvos, WFA, PCA, modelos ou métricas;
- alinhamento com outros ativos;
- calendário da bolsa ou do índice subjacente.

## 3. Fonte e formato de entrada

Cada arquivo deve representar exclusivamente:

| Atributo | Regra |
|---|---|
| Corretora | Tickmill |
| Terminal | MetaTrader 5 |
| Símbolo | `US500` |
| Frequência | M1 |
| Estado do candle | Fechado |
| Tipo | CSV ou TXT textual, no layout nativo MQL5 |

O cabeçalho obrigatório é:

```text
<DATE> <TIME> <OPEN> <HIGH> <LOW> <CLOSE> <TICKVOL> <VOL> <SPREAD>
```

O arquivo é tabulado, conforme a exportação nativa de barras do MT5. A extensão `.csv` ou `.txt` não altera o contrato.

## 4. Semântica temporal

### 4.1 Timestamp de origem

`<DATE>` e `<TIME>` representam o horário de servidor Tickmill, ainda que o arquivo ou ferramentas externas os apresentem como UTC.

O timestamp original deve ser preservado como:

```text
server_timestamp
```

### 4.2 Conversão canônica para UTC

Cada observação deve ter:

```text
utc_timestamp = server_timestamp - utc_offset
```

O `utc_offset` não é fixo:

- GMT+2 fora do período DST do servidor;
- GMT+3 no período DST do servidor.

A conversão deve usar exclusivamente o calendário versionado da Tickmill aplicável ao CFD `US500`. A implementação não pode inferir DST a partir do sistema operacional, da bolsa, do ativo subjacente ou de regras genéricas de timezone.

### 4.3 Calendário de negociação

O calendário normativo é o da corretora para o CFD `US500`, obtido da especificação vigente no terminal Tickmill e preservado como artefato versionado.

O calendário deve fornecer, no mínimo:

| Campo | Semântica |
|---|---|
| `calendar_id` | Identificador estável do calendário. |
| `calendar_version` | Versão ou data de captura. |
| `source` | Origem da especificação do terminal/corretora. |
| `utc_offset_intervals` | Intervalos de vigência GMT+2/GMT+3. |
| `trading_sessions` | Aberturas, fechamentos e pausas regulares. |
| `exception_dates` | Feriados, horários especiais e exceções conhecidas. |

Somente timestamps M1 previstos por esse calendário são elegíveis para imputação.

Ausência de candle fora de sessão, em fim de semana, feriado, pausa regular, intervalo entre sessões ou exceção do calendário não é lacuna imputável.

## 5. Estrutura canônica de saída

Cada candle bruto ou imputado deve produzir uma linha com:

| Campo | Tipo | Semântica |
|---|---|---|
| `asset_id` | texto | Sempre `US500`. |
| `server_timestamp` | datetime | Timestamp original Tickmill. |
| `utc_timestamp` | datetime UTC | Timestamp canônico convertido. |
| `open` | decimal | Abertura. |
| `high` | decimal | Máxima. |
| `low` | decimal | Mínima. |
| `close` | decimal | Fechamento. |
| `tick_volume` | inteiro | Volume de ticks. |
| `real_volume` | inteiro | Volume real. |
| `spread` | decimal | Spread. |
| `is_imputed` | booleano | `false` para linha original; `true` para reconstruída. |
| `imputation_reason` | texto ou nulo | Motivo auditável quando imputada. |
| `imputation_window_size` | inteiro ou nulo | Quantidade de candles usados, de 1 a 5. |
| `calendar_id` | texto | Calendário utilizado. |
| `calendar_version` | texto | Versão do calendário utilizado. |
| `source_file_sha256` | texto | Hash SHA-256 do arquivo de origem. |

Para uma linha original, `imputation_reason` e `imputation_window_size` são nulos.

## 6. Rejeição obrigatória de arquivos

O arquivo inteiro deve ser rejeitado, sem saída canônica parcial, se ocorrer qualquer um dos seguintes casos:

1. cabeçalho ou colunas fora do contrato MQL5;
2. data/hora impossível, campo obrigatório ausente ou número não interpretável;
3. timestamp duplicado;
4. timestamps fora de ordem estritamente crescente;
5. preço não positivo;
6. violação de geometria OHLC:

\[
low \le open,\ close \le high
\quad\text{e}\quad
low \le high
\]

7. `tick_volume`, `real_volume` ou `spread` negativo.

A rejeição deve gerar log explícito contendo:

- identificador e hash do arquivo;
- regra violada;
- linha, coluna e valor observados, quando aplicável;
- timestamp afetado, quando aplicável;
- decisão final: `rejected`.

## 7. Detecção de lacunas

Após validação do arquivo, a ingestão deve comparar os timestamps observados com os timestamps M1 esperados pelo calendário versionado.

Uma lacuna é imputável somente quando:

1. o timestamp ausente pertence a uma sessão prevista do CFD `US500`; e
2. não é coberto por pausa, fechamento, fim de semana, feriado ou exceção registrada no calendário.

Lacunas não imputáveis não recebem candle sintético. Devem ser registradas como falha de qualidade.

## 8. Imputação de lacunas intrassessão

### 8.1 Regra geral

Para cada timestamp M1 imputável ausente, criar exatamente um candle sintético com `is_imputed=true`.

Para cada campo \(x\) de:

\[
\{open, high, low, close, tick\_volume, real\_volume, spread\}
\]

usar:

\[
x_t = \operatorname{mediana}(x_{t-k},\ldots,x_{t-1}),
\quad k=\min(5,n)
\]

onde:

- \(n\) é o número de candles anteriores disponíveis;
- candles anteriores originais e imputados são elegíveis;
- a janela é móvel e sempre usa os últimos até cinco candles disponíveis;
- se houver apenas um candle anterior, seus valores são copiados;
- a mediana é calculada separadamente para cada parâmetro.

`tick_volume` e `real_volume` devem ser arredondados ao inteiro mais próximo após o cálculo. Os demais campos permanecem decimais.

### 8.2 Propriedades OHLC

Como a mediana de cada parâmetro é calculada sobre a mesma sequência temporal de candles válidos, as relações OHLC são preservadas:

\[
low_t \le open_t,\ close_t \le high_t
\]

Não deve haver pós-processamento adicional de `high` ou `low`.

### 8.3 Ausência de histórico anterior

Quando não houver candle anterior disponível:

- não criar candle imputado;
- registrar a lacuna como falha de qualidade;
- manter o timestamp ausente na auditoria;
- não rejeitar o arquivo por esse motivo isoladamente.

### 8.4 Auditoria de imputação

Cada candle imputado deve registrar:

```text
is_imputed = true
imputation_reason = expected_m1_missing_during_tickmill_session
imputation_window_size = 1..5
```

Candles imputados permanecem elegíveis para todas as etapas posteriores. Não há exclusão seletiva em features, alvos, WFA ou modelagem por serem imputados.

## 9. Logs obrigatórios

A ingestão deve emitir logs estruturados, no mínimo, para:

| Evento | Resultado |
|---|---|
| Arquivo aceito | Nome, hash, linhas lidas, intervalo temporal, calendário usado. |
| Arquivo rejeitado | Regra, linha, coluna, valor e motivo. |
| Lacuna não imputável | Timestamp, classificação de não negociação e fonte do calendário. |
| Lacuna sem histórico anterior | Timestamp, motivo e ausência de imputação. |
| Candle imputado | Timestamp, campos, janela usada e número de observações. |
| Conclusão | Linhas originais, imputadas, lacunas não preenchidas e estado final. |

## 10. Sequência operacional

1. registrar identidade e SHA-256 do arquivo;
2. validar cabeçalho, campos, tipos, ordenação, unicidade e geometria OHLC;
3. rejeitar integralmente se ocorrer qualquer regra do capítulo 6;
4. carregar o calendário Tickmill versionado aplicável;
5. converter cada `server_timestamp` em `utc_timestamp`;
6. gerar a grade M1 esperada somente nos intervalos de negociação;
7. identificar timestamps ausentes;
8. classificar cada ausência como não imputável, imputável com histórico ou imputável sem histórico;
9. imputar exclusivamente lacunas intrassessão com pelo menos um candle anterior;
10. emitir dataset canônico e logs de auditoria.

## 11. Critérios de aceitação

A implementação será aceita somente se demonstrar que:

- rejeita integralmente arquivos com cada uma das sete violações obrigatórias;
- preserva candles originais sem alteração;
- converte corretamente GMT+2 e GMT+3 conforme o calendário versionado;
- não cria candle fora de período de negociação do CFD;
- usa mediana por parâmetro dos últimos até cinco candles disponíveis;
- usa candles imputados como parte da janela móvel em lacunas consecutivas;
- copia o único candle anterior quando ele for a única referência disponível;
- não imputa quando não houver candle anterior;
- preserva `is_imputed`, razão, tamanho de janela e logs;
- não exclui candles imputados nas interfaces posteriores.

## 12. Dependências e revisões necessárias

Esta Spec introduz imputação intrassessão aprovada pelo usuário. Portanto, após sua aprovação, devem ser apresentadas para aprovação as revisões:

| Documento | Revisão necessária |
|---|---|
| `pipeline.md` | Substituir a proibição absoluta de preenchimento pela regra de imputação desta Spec. |
| Spec.B.00 | Atualizar os princípios temporais para permitir candles imputados em sessão prevista, preservando a auditoria. |

Nenhuma implementação pode começar antes de essas revisões serem aprovadas e materializadas, pois os documentos normativos atuais ainda contêm regra contraditória.

## 13. Pendências

Nenhuma pendência essencial permanece dentro do escopo da Spec.C.00.

## 14. Histórico de versões

| Versão | Data | Alteração | Estado |
|---|---|---|---|
| v1.0 | 2026-12-23 | Primeira versão formal aprovada. | Aprovada |

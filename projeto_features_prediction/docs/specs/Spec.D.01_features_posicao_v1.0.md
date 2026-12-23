# Spec.D.01 — Features de Posição

**Versão:** v1.0  
**Estado:** aguardando aprovação  
**Dependências:** Spec.B.00 v1.1, Spec.C.00 v1.0 e Spec.D.00 v1.0.

## 1. Objetivo

Definir features que descrevem a posição do fechamento atual em relação a uma referência de preço ponderada por volume de ticks.

A referência é calculada separadamente para W7, W15, W30, W90, W180 e W365.

## 2. Entrada e janela

A entrada é a base canônica M1 do US500 Tickmill definida pela Spec.C.00.

Para cada candle de referência \(t\) e janela \(W\):

- Usar os candles pertencentes à janela conforme a Spec.B.00 e disponíveis até \(t\), inclusive.
- Incluir candles imputados conforme a Spec.C.00.
- Preservar o timestamp fornecido na entrada normalizada.

## 3. Cobertura histórica

Seja \(D\) a duração da janela em dias corridos e \(d(t)\) a data do candle de referência. A janela tem cobertura completa quando:

\[
d_{\text{primeiro candle}}\leq d(t)-D
\]

O primeiro candle é o primeiro candle canônico disponível para o ativo. Além da cobertura, exige-se pelo menos um candle na janela.

Se a janela não atender a essas condições, suas quatro features serão nulas. Cada janela é avaliada independentemente das demais.

## 4. Referência ponderada por volume

Para cada candle \(i\), o preço típico é:

\[
P_i=\frac{H_i+L_i+C_i}{3}
\]

Onde \(H_i\), \(L_i\) e \(C_i\) são, respectivamente, máxima, mínima e fechamento; \(V_i\) é o `tick_volume`.

A referência regularizada da janela é:

\[
VWAP_W=
\frac{\sum_{i\in W}P_iV_i+C_t\varepsilon}
{\sum_{i\in W}V_i+\varepsilon},
\qquad \varepsilon=10^{-8}
\]

\(C_t\) é o fechamento do candle de referência. Se o volume total da janela for zero, a referência retorna \(C_t\).

Essa referência é uma **aproximação ponderada por volume de ticks**, não a VWAP exata de negociações individuais.

## 5. Dispersão

Para \(n_W\) candles na janela:

\[
\bar P_W=\frac{1}{n_W}\sum_{i\in W}P_i
\]

\[
\sigma_W=
\sqrt{\frac{1}{n_W}\sum_{i\in W}(P_i-\bar P_W)^2}
\]

O desvio-padrão é populacional e calculado em torno da média simples dos preços típicos.

## 6. Features

Para cada janela \(W\), calcular, nesta ordem:

| Nome | Fórmula | Unidade |
|---|---|---|
| `pos_dist_pontos_{W}` | \(C_t-VWAP_W\) | Pontos de preço |
| `pos_dist_relativa_{W}` | \((C_t-VWAP_W)/VWAP_W\) | Adimensional |
| `pos_dist_absoluta_{W}` | \(\lvert C_t-VWAP_W\rvert\) | Pontos de preço |
| `pos_z_dispersao_{W}` | \(\dfrac{C_t-VWAP_W}{\sigma_W+VWAP_W\cdot10^{-8}}\) | Adimensional |

As distâncias assinadas são positivas acima da VWAP e negativas abaixo dela.

No cálculo de `pos_z_dispersao`, o desvio mede a dispersão em torno da **média simples**, enquanto o afastamento é medido em relação à **VWAP regularizada**.

## 7. Casos-limite

- Com um candle na janela, \(\sigma_W=0\).
- Com preços típicos constantes, \(\sigma_W=0\). O epsilon mantém a fórmula definida; o resultado não recebe limite artificial.
- Sem cobertura histórica completa ou sem candle na janela, as quatro features são nulas.
- Resultados não finitos são tratados conforme a Spec.D.00.
- As regras de precisão, armazenamento e arredondamento seguem a Spec.D.00.

## 8. Saída

São **24 features de posição**: quatro para cada uma das seis janelas.

A saída preserva os campos de identificação definidos na Spec.D.00. As features são ordenadas por janela crescente e, dentro de cada janela, pela ordem da tabela da seção 6.

## 9. Critérios de validação

A implementação deverá demonstrar que:

1. Os sinais das distâncias estão corretos para fechamento acima, abaixo e igual à VWAP.
2. A distância absoluta é o módulo da distância assinada.
3. Com volume total zero, a VWAP regularizada retorna o fechamento atual.
4. O cálculo da posição normalizada permanece definido quando a dispersão é zero.
5. Uma janela sem cobertura completa produz quatro valores nulos.
6. Nenhuma observação posterior ao candle de referência participa dos cálculos.
7. Candles imputados conforme a Spec.C.00 permanecem elegíveis.
8. As seis janelas são avaliadas independentemente.
9. Os nomes e a ordem das 24 features correspondem à seção 6 e à Spec.D.00.

## 10. Limites

Esta Spec define apenas as features de posição. Não define alvos, treinamento, seleção de modelos, PCA ou tratamento de nulos pelo modelo.

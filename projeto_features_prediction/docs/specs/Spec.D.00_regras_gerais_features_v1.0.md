# Spec.D.00 — Regras Gerais de Features

**Versão:** v1.0  
**Estado:** aguardando aprovação  
**Dependências:** Spec.B.00 v1.1 e Spec.C.00 v1.0

## 1. Objetivo e escopo

Definir as regras comuns para cálculo e organização das features. As fórmulas e os requisitos específicos de cada classe pertencem às Specs D.01 a D.08.

## 2. Entrada e referência temporal

A entrada inicial é a base canônica M1 do US500 Tickmill definida pela Spec.C.00. A base já contém candles fechados; não é necessária uma validação adicional de fechamento.

O timestamp de cada candle é preservado conforme a entrada normalizada. O cálculo de uma feature no candle de referência utiliza somente informações até esse candle, inclusive. Candles imputados conforme a Spec.C.00 permanecem elegíveis.

As janelas W7, W15, W30, W90, W180 e W365 seguem a Spec.B.00. Cada Spec de classe define os requisitos de histórico e a aplicabilidade de suas features às janelas.

## 3. Precisão e resultados indisponíveis

- As features são calculadas e armazenadas em `float64`.
- Os valores destinados ao modelo não são arredondados.
- A precisão de apresentação será definida nas especificações dos relatórios.
- Uma feature indisponível terá valor nulo, sem substituição por zero.
- Resultados não finitos (`NaN`, `+∞` e `−∞`) serão representados como nulos.
- A indisponibilidade de uma feature não torna automaticamente as demais indisponíveis.
- Não serão criadas colunas ou logs de motivos por feature.

## 4. Parâmetros específicos

Cada Spec de classe define suas fórmulas, parâmetros, requisitos mínimos de histórico e observações, casos-limite e critérios de disponibilidade.

Quando uma fórmula utilizar epsilon, a respectiva Spec define seu valor e sua aplicação.

## 5. Identificação e ordem das saídas

Cada linha preserva:

1. Identificador do ativo.
2. Timestamp UTC da observação.
3. Identificador da observação.

As colunas de features seguem esta ordem:

1. Classes pela ordem de suas Specs: D.01 a D.08.
2. Dentro de cada classe, janelas em ordem crescente.
3. Dentro de cada janela, features na ordem definida pela Spec da classe.

## 6. Critérios de validação

A implementação deverá demonstrar que:

- Usa somente informação disponível até o candle de referência.
- Calcula e armazena as features em `float64`, sem arredondamento para o modelo.
- Representa valores indisponíveis e resultados não finitos como nulos.
- Preserva os três campos de identificação.
- Mantém a ordem de colunas definida nesta Spec e nas Specs de classe.

## 7. Limites

Esta Spec não define fórmulas das classes, regras de modelagem, tratamento de nulos pelo modelo, métricas ou apresentação de relatórios.

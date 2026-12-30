# Projeto ML Regimes — Statistical Candles

![Status](https://img.shields.io/badge/Status-Pausado%20%2F%20Em%20Espera-orange?style=for-the-badge)
![Python](https://img.shields.io/badge/Python-3.12%2B-3776AB?style=for-the-badge&logo=python&logoColor=white)
![uv](https://img.shields.io/badge/uv-Package%20Manager-DE5FE9?style=for-the-badge)
![Spec](https://img.shields.io/badge/Arquitetura-Spec%20A2-8A2BE2?style=for-the-badge)

> [!IMPORTANT]
> **Status do Projeto:** Pausado / Em Espera. A fundação técnica da **Spec A2** (*Statistical Candles M5* determinísticos, contrato dual Parquet, 28 descritores de ticks e testes automatizados) está concluída (**Issues #10 e #11**), mas o desenvolvimento do dataset causal, WFA e modelagem preditiva encontra-se congelado.

| Etapa | Escopo | Status |
| :--- | :--- | :--- |
| **1. Fundação & Spec A2** | Contrato dual Parquet, fixtures, validação TOML e suíte em `tests/` (**Issue #10**) | ✅ Concluído |
| **2. Statistical Candles M5** | Extração determinística das 28 *features* de ticks US500 e auditoria (**Issue #11**) | ✅ Concluído |
| **3. Dataset Causal & WFA** | Alinhamento temporal de 34 entradas com 6 horizontes (15m a W1) e cortes IS/OOS | ⏸️ Pausado |
| **4. Modelagem & Evidência OOS** | Comparação causal entre Referência Empírica, GLM, HistGradientBoosting e FanMLP | ⏸️ Pausado |

Investigação reproduzível sobre a capacidade de estruturas estatísticas de *ticks* (condensadas em *Statistical Candles* de 5 minutos) explicarem comportamentos futuros do **US500** em múltiplos horizontes, mantida no portfólio como referência de engenharia de *features* de microestrutura e testes determinísticos.


> Investigação reproduzível sobre a capacidade de estruturas estatísticas de
> ticks explicarem comportamentos futuros do US500 em candles M5.

## Objetivo

Este projeto investiga uma pergunta simples, sem pressupor conhecimento de
mercado financeiro: **as informações disponíveis agora ajudam a descrever o
que acontecerá depois com o preço do US500?**

O US500 é um CFD referenciado ao índice S&P 500. A pesquisa transforma as
atualizações de preço (*ticks*) observadas em cada intervalo de cinco minutos
em um Statistical Candle: um retrato da distribuição, geometria e trajetória
do preço naquele intervalo. Esses 34 descritores são usados para estimar, em
seis horizontes futuros (15m, 30m, 1h, 4h, D1 e W1), direção, deslocamento,
amplitude, excursões e eficiência direcional do candle bruto M5.

O resultado não é uma recomendação de compra ou venda. É evidência mensurável
sobre capacidade preditiva — inclusive quando ela for inexistente — obtida por
comparação causal entre uma referência empírica, GLM, Histogram Gradient
Boosting e FanMLP.

## Desenho vigente

Há uma única arquitetura operacional, definida na
[Spec A2](specs/A2-statistical-candles-m5.md):

- ticks US500 de 2026 são a fonte exclusiva das 28 features Statistical
  Candle;
- candles brutos M5 são a autoridade temporal e a fonte exclusiva dos
  targets observados;
- seis features temporais completam o vetor fixo de 34 entradas;
- a WFA mantém janelas por pregões observados, treino causal e previsões
  congeladas no corte IS/OOS;
- os quatro modelos recebem as mesmas origens elegíveis, features, folds,
  targets e avaliação OOS.

Dados, Parquets derivados, pesos, previsões e logs integrais permanecem
locais e fora do Git. O repositório versiona código, configuração, contratos,
testes e evidências compactas.

## Estado

A fundação A2 e os Statistical Candles M5 determinísticos — contrato dual
Parquet, fixture, validação TOML, 28 features exatas e auditoria de baixa
atividade — estão concluídos pelas Issues #10 e #11. Dataset causal, WFA,
modelos e evidência OOS ainda não foram implementados. As entregas A1 e issues
anteriores permanecem como histórico rastreável; não são componentes
operacionais da arquitetura vigente. O commit congelado `b515cc4` também é
histórico e não define a implementação atual.

## Documentação

- [Spec A2 — Statistical Candles M5](specs/A2-statistical-candles-m5.md)
- [Contrato técnico das 34 features](docs/novas_features_temp.md)
- [Glossário](GLOSSARY.md)
- [ADRs](docs/adr/)
- [Métricas probabilísticas WFA](docs/research/probabilistic-wfa-metrics.md)
- [Modelos de referência](docs/research/model-reference-benchmarks.md)

## Ambiente

O projeto requer Python `>=3.12.13` e usa [uv](https://docs.astral.sh/uv/).
Todo código novo ou alterado segue [PEP 8](https://peps.python.org/pep-0008/).
Os comandos executáveis usarão `uv run` após a implementação da A2.

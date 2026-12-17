# Projeto ML Regimes

> Investigação reproduzível da capacidade preditiva multihorizonte do US500, com validação cronológica e comparação probabilística entre modelos de referência e uma FanMLP.

## Objetivo do projeto

Este projeto investiga se o comportamento passado do **US500** contém informações úteis para estimar seu comportamento futuro. O US500 utilizado no projeto é um *CFD* referenciado no índice **S&P 500** de ações americanas, tratado aqui como uma série temporal de preços.

A pergunta central é simples: **dado todo o histórico in-sample (IS) disponível no corte de um fold WFA, o que é possível estimar sobre o comportamento futuro do mercado?**

Em vez de responder apenas se o preço vai subir ou cair, o projeto investiga seis características do comportamento do mercado em horizontes de 15m, 30m, 1h, 4h, D1 e W1:

- A direção do movimento;
- O deslocamento do preço;
- A amplitude da oscilação;
- A maior excursão superior do preço;
- A maior excursão inferior do preço;
- A eficiência direcional do movimento — se ele foi predominantemente direcional ou oscilatório.

Para responder a essa pergunta, o projeto utiliza informações de preço, contexto temporal e *tick volume*, comparando modelos de referência empíricos e estatísticos, um modelo de gradient boosting e uma rede neural FanMLP.

A avaliação é realizada em períodos posteriores aos utilizados no treinamento, por meio da [**Walk-Forward Analysis (WFA)**](https://medium.com/devtrader/o-guia-definitivo-do-walk-forward-analysis-wfa-e755c2c33542), respeitando a ordem cronológica dos dados.

O objetivo é determinar **quais características do mercado apresentam capacidade preditiva, em quais horizontes, com qual grau de incerteza e se modelos mais complexos oferecem ganhos sobre referências mais simples**.

Resultados negativos ou inconclusivos são igualmente válidos.

O projeto não produz recomendações de compra e venda, não executa operações e não mede rentabilidade. Seu produto é evidência observável, mensurável e reproduzível sobre a qualidade preditiva dos modelos avaliados.

## Estado do projeto

**Fundação, ingestão, targets e WFA causal com referências iniciais concluídos; features, boosting, FanMLP e relatório ainda não foram implementados.**

A primeira entrega é a [Spec A1](specs/A1-vertical-slice.md), publicada como [GitHub Issue #1](https://github.com/quattrovertical-cyber/portfolio-ciencia-de-dados/issues/1). O bootstrap, a ingestão MT5, os targets multihorizonte no corte do fold e a WFA causal com referências empírica e linear já são executáveis sobre a fixture sintética. A geração das features, boosting, FanMLP e o relatório ainda não foram implementados. Resultados de mercado, previsões, pesos e conclusões preditivas não existem neste repositório.

## O problema

O projeto treina cada modelo com todo o histórico IS do fold WFA e, no corte temporal desse fold, estima comportamentos futuros do **US500** para 15m, 30m, 1h, 4h, D1 e W1, cobrindo:

- direção;
- deslocamento assinado;
- amplitude total;
- excursões superior e inferior;
- eficiência direcional.

O objetivo é medir a qualidade preditiva fora da amostra de forma causal e observável. Não é uma estratégia de trading, não produz recomendações financeiras e não avalia rentabilidade.

## Desenho da investigação

O fluxo planejado parte de uma exportação local compatível com MT5, normalizada para UTC por um contrato de dados independente de provedor. A geração do dataset é determinística: gaps e vetores de features inválidos são explicitados na origem, sem filtragem corretiva tardia no treino.

As quatro variantes de entrada são comparadas nas mesmas linhas e folds OOS:

| Variante | Conteúdo |
|---|---|
| 50 | Features base preservadas |
| 51 | Base + volume relativo por tick |
| 56 | Base + contexto temporal UTC |
| 57 | Base + volume relativo + contexto temporal UTC |

O contexto temporal codifica minuto do dia, dia da semana e mês como pares seno/cosseno. O volume é `log1p` da soma do tick volume disponível na origem da amostra; sua escala é aprendida somente dentro da amostra de treino.

## Validação e comparação

O projeto usa **walk-forward analysis (WFA)** após o treino funcional. Os folds contam apenas *trading dates*: datas civis UTC que contêm ao menos uma barra. Portanto, fins de semana, datas sem dados e variações de cobertura intradiária não fecham uma janela artificialmente.

- Rolling: 21 datas IS e 5 datas OOS.
- Anchored cíclico: 21, 42 e 63 datas IS, com reinício após 63.
- Todo scaler, modelo e calibração é ajustado exclusivamente no IS.
- Uma amostra histórica de treino só é elegível se o seu target estiver integralmente realizado antes do corte IS/OOS.
- Uma previsão por horizon é emitida e congelada no corte IS/OOS antes da associação aos targets futuros.

A referência será composta por distribuição empírica incondicional, GLM regularizado com calibração cronológica e Histogram Gradient Boosting com calibração cronológica de resíduos. A FanMLP será re-treinada em cada fold e variante. Sua arquitetura possui seis cabeças de 22 saídas — 132 no total — correspondentes aos seis horizons e seus targets. A avaliação prevista inclui log loss, Brier, pinball loss, MAE, RMSE, viés, cobertura, interval score, coerência, estabilidade temporal e diferenciais pareados contra as referências.

## Reprodutibilidade sem excesso de artefatos

O repositório versiona especificações, código, configurações, testes e relatórios compactos. Dados brutos, datasets gerados, pesos, previsões e logs integrais permanecem locais e ignorados pelo Git. Cada execução registrará a identidade do input — origem, adaptador, intervalo, schema, contagem de linhas e hash — sem publicar o dado bruto.

O projeto preserva definições técnicas úteis de um legado local, mas não reutiliza seu código, datasets, artefatos, previsões, métricas ou resultados. A execução e a reprodução do novo projeto são independentes desse legado.

## Estrutura atual

```text
projeto_ml_regimes/
├── docs/
│   ├── adr/                 # Decisões arquiteturais
│   ├── agents/              # Convenções de colaboração
│   └── research/            # Notas de investigação dos modelos e métricas
├── specs/                   # Specs numeradas e rastreáveis
├── GLOSSARY.md              # Vocabulário normativo do domínio
├── AGENTS.md                # Instruções de trabalho para agentes
└── pyproject.toml           # Projeto Python gerenciado por uv
```

## Leitura recomendada

- [Spec A1 — Vertical slice preditivo verificável](specs/A1-vertical-slice.md)
- [Glossário do domínio](GLOSSARY.md)
- [ADRs](docs/adr/)
- [Métricas probabilísticas para WFA](docs/research/probabilistic-wfa-metrics.md)
- [Modelos de referência](docs/research/model-reference-benchmarks.md)

## Próximo marco

Após o aceite da Spec A1, o próximo trabalho será implementar somente sua vertical mínima. Ao final da primeira WFA, qualquer expansão metodológica — novas features, modelos, métricas, períodos ou hipóteses — exigirá uma nova spec numerada com critério explícito de encerramento.

## Ambiente

O projeto requer Python `>=3.12.13` e usa [uv](https://docs.astral.sh/uv/) para gerenciamento do ambiente e do lockfile. Os comandos executáveis usam `uv run`.

### Bootstrap disponível

O bootstrap da investigation run já pode ser verificado com a fixture sintética versionada:

```powershell
uv run projeto-ml-regimes run --config configurations/bootstrap.toml
```

O comando imprime um JSON com a identidade da execução e persiste o mesmo registro em `artifacts/`, diretório exclusivamente local e ignorado pelo Git.

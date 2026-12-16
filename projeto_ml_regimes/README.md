# Projeto ML Regimes

> Reconstrução objetiva e reproduzível de um problema preditivo multihorizonte para US500, com validação cronológica e comparação probabilística entre modelos de referência e uma FanMLP.

## Objetivo do projeto

Este projeto investiga se o comportamento recente do **US500** contém sinais que permitam antecipar, com alguma confiabilidade, o seu comportamento nos minutos ou horas seguintes. US500 é a denominação usada para a cotação que acompanha o mercado americano de grandes empresas; aqui ele é tratado somente como uma série de preços ao longo do tempo.

A pergunta central é simples: **depois de observar os últimos 15 minutos do mercado, o que é possível estimar sobre seu próximo movimento?** Em vez de responder apenas “vai subir ou cair?”, o projeto testa se existem preditores para seis estados mensuráveis do mercado em cada horizonte futuro:

- a direção do movimento;
- o quanto o preço se desloca;
- a amplitude da oscilação;
- o maior avanço dentro do período;
- a maior queda dentro do período;
- a eficiência do movimento — se ele foi mais direcional ou mais oscilatório.

Para responder à pergunta, o sistema compara informações de preço, horário e atividade de negociação com modelos estatísticos simples e uma rede neural. A avaliação é sempre feita em períodos posteriores, que o modelo não pôde usar no treinamento. Assim, o resultado esperado não é uma promessa de acerto: é uma resposta mensurável sobre **quais estados do mercado podem ou não ser previstos**, em quais horizontes e com que grau de incerteza.

O projeto não cria recomendações de compra e venda, não executa operações e não mede rentabilidade. Seu produto é evidência reprodutível sobre qualidade preditiva.

## Estado do projeto

**Em especificação — nenhuma implementação do pipeline foi iniciada.**

A primeira entrega é a [Spec A1](specs/A1-vertical-slice.md), publicada como [GitHub Issue #1](https://github.com/quattrovertical-cyber/portfolio-ciencia-de-dados/issues/1). Ela define uma vertical pequena, funcional e verificável de ponta a ponta. Resultados de mercado, previsões, pesos e conclusões preditivas ainda não existem neste repositório.

## O problema

O projeto estima comportamentos futuros do **US500** a partir de uma janela de observação de 15 barras M1 consecutivas. Cada observação produz previsões para horizontes de 5, 15, 30, 60 e 240 barras, cobrindo:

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

O contexto temporal codifica minuto do dia, dia da semana e mês como pares seno/cosseno. O volume é `log1p` da soma do tick volume da própria janela de observação; sua escala é aprendida somente dentro da amostra de treino.

## Validação e comparação

O projeto usa **walk-forward analysis (WFA)** após o treino funcional. Os folds contam apenas *trading dates*: datas civis UTC que contêm ao menos uma barra. Portanto, fins de semana, datas sem dados e variações de cobertura intradiária não fecham uma janela artificialmente.

- Rolling: 21 datas IS e 5 datas OOS.
- Anchored cíclico: 21, 42 e 63 datas IS, com reinício após 63.
- Todo scaler, modelo e calibração é ajustado exclusivamente no IS.
- Predições OOS são emitidas e congeladas antes da associação aos targets.

A referência será composta por distribuição empírica incondicional, GLM regularizado com calibração cronológica e Histogram Gradient Boosting com calibração cronológica de resíduos. A FanMLP será re-treinada em cada fold e variante. A avaliação prevista inclui log loss, Brier, pinball loss, MAE, RMSE, viés, cobertura, interval score, coerência, estabilidade temporal e diferenciais pareados contra as referências.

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

O projeto requer Python `>=3.12.13` e usa [uv](https://docs.astral.sh/uv/) para gerenciamento do ambiente e do lockfile. Os comandos executáveis serão documentados com `uv run` quando a implementação for iniciada.

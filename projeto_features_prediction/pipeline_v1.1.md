# Pipeline — Pesquisa Quantitativa de Direção, Retorno à Média e Fadiga

**Versão:** 1.1  
**Data:** 2026-12-23  
**Status:** Documento de consolidação conceitual; não substitui Specs técnicas  
**Escopo:** registrar o pipeline de pesquisa formulado até agora, separando decisões confirmadas, propostas ainda não aprovadas e questões reservadas para Specs futuras.

---

## 1. Objetivo geral

Desenvolver um pipeline quantitativo para estudar e estimar probabilidades associadas ao comportamento futuro de ativos financeiros, com foco em três fenômenos distintos:

1. **Direção:** probabilidade de movimento de alta, lateralização ou baixa.
2. **Retorno à média:** probabilidade de o preço retornar em direção a uma referência de valor médio.
3. **Fadiga:** probabilidade de perda de capacidade de progressão ou desaceleração do movimento.

O pipeline deve permitir aprendizagem, validação e avaliação fora da amostra, preservando a separação entre engenharia de variáveis, treinamento e definição dos horizontes de previsão.

O objetivo não é presumir que preço seja estacionário. A hipótese de pesquisa é que, mesmo quando o preço em nível não apresenta estacionariedade simples, podem existir comportamentos estatísticos mais estáveis em relação a referências dinâmicas, como médias móveis e referências de volume/preço em diferentes escalas.

## 2. Hipótese e enquadramento científico

### 2.1 Hipótese central

O preço pode deslocar a própria referência estatística utilizada para descrevê-lo. Assim, observar apenas o preço ou uma distância simples até uma média pode não ser suficiente para caracterizar o estado do mercado.

A pesquisa pretende investigar se variáveis construídas em múltiplas escalas conseguem descrever:
- onde o preço está em relação a referências;
- quanto se deslocou;
- com que velocidade se desloca;
- como a velocidade está mudando;
- qual é a intensidade da variação;
- quão eficiente é o deslocamento;
- se há sinais de fadiga;
- em qual regime estatístico o ativo se encontra.

A relação com a média deve ser tratada como hipótese mensurável e probabilística, não como regra determinística de reversão.

### 2.2 Distinções conceituais obrigatórias

- **Desaceleração não é reversão.** A perda de velocidade ou de capacidade de progressão não implica que o preço vá inverter.
- **Retorno à média não é sinônimo de direção.** Um ativo pode subir e ainda assim retornar a uma referência, ou cair sem retornar a ela.
- **Direção, reversão e fadiga são famílias de alvos distintas.** Não devem ser fundidas em um único rótulo.
- **Preço em nível e comportamento relativo a referências são objetos estatísticos diferentes.**
- **As chaves temporais de features, treinamento e alvos são independentes.** Nenhuma delas determina a duração das outras.

## 3. Arquitetura geral do pipeline

O fluxo conceitual é:

1. Definição e ingestão dos dados de mercado.
2. Preparação e validação temporal das observações.
3. Construção de referências e variáveis em múltiplas escalas.
4. Organização das features por classes.
5. Aplicação das janelas temporais das features.
6. Definição independente dos alvos e seus horizontes.
7. Construção dos conjuntos de treinamento, validação e teste por WFA.
8. Tratamento de redundância e avaliação de PCA, em etapa própria.
9. Treinamento dos modelos adequados a cada família de alvo.
10. Produção de probabilidades.
11. Calibração e avaliação probabilística.
12. Avaliação fora da amostra, auditoria e comparação experimental.

Esta é a arquitetura conceitual. A ordem exata de execução, os contratos de dados e os algoritmos serão detalhados nas Specs específicas.

## 4. Dados e calendário

### 4.1 Princípios já definidos

- O ativo inicial é o CFD `US500` da Tickmill.
- A frequência-base é M1, com candles fechados exportados pelo MetaTrader 5.
- O calendário aplicável é o da corretora para o CFD, não o da bolsa ou do índice subjacente.
- O timestamp exportado representa horário de servidor Tickmill; a normalização canônica é UTC, usando calendário versionado de offsets GMT+2/GMT+3.
- O tempo de referência das chaves temporais é expresso em **dias corridos**, não em número fixo de candles.
- Não criar candles artificiais em períodos sem negociação prevista: fins de semana, feriados, pausas, fechamentos e exceções do calendário.
- Lacunas M1 dentro de uma sessão Tickmill prevista são reconstruídas conforme a Spec.C.00: mediana móvel, por parâmetro, dos últimos até cinco candles disponíveis.
- Candles imputados são auditáveis e permanecem elegíveis nas etapas posteriores.
- A ausência de negociação prevista continua sendo parte do intervalo temporal entre observações.
- Fórmulas que dependam de tempo devem considerar os intervalos temporais reais, sem presumir espaçamento uniforme.

### 4.2 Contrato de dados aprovado

O contrato de dados é definido pela Spec.C.00 — Contrato de Dados M1 US500 Tickmill v1.0, incluindo:

- layout nativo MQL5;
- validação e rejeição integral de arquivos inválidos;
- calendário Tickmill versionado;
- conversão para UTC;
- regras de imputação intrassessão;
- logs de qualidade e auditoria;
- identificação explícita de candles imputados.

## 5. Classes conceituais de features

Foi proposta uma organização em oito classes. A classificação é uma estrutura conceitual de trabalho; as fórmulas, os nomes finais, as unidades e as variáveis de cada classe devem ser definidos nas Specs correspondentes.

### 5.1 Posição

Descreve a localização do preço em relação a referências estatísticas e faixas relevantes.

Questões que a classe deve permitir estudar:
- posição relativa a médias/referências;
- localização dentro de faixas ou distribuições;
- patamar atual do preço em relação ao histórico pertinente.

A definição de quais referências serão usadas e como serão calculadas ainda exige especificação.

### 5.2 Deslocamento

Descreve a variação acumulada do preço ou de uma referência entre observações ou ao longo de uma janela.

Deve distinguir deslocamento direcional de amplitude total e de distância em relação a uma referência.

### 5.3 Velocidade

Descreve a taxa de deslocamento ao longo do tempo. Quando houver intervalos irregulares entre observações, a formulação deve considerar o tempo efetivamente decorrido.

### 5.4 Aceleração

Descreve a mudança da velocidade. A definição deve ser compatível com o tratamento de intervalos temporais reais e com a frequência dos dados.

### 5.5 Volatilidade

Descreve a intensidade ou dispersão das variações em uma escala temporal. Métricas específicas, estimadores, unidades e janelas devem ser definidos em Spec própria.

### 5.6 Eficiência

Descreve a relação entre progresso direcional e movimento total realizado. A classe deve permitir distinguir deslocamentos com progressão eficiente de trajetórias com grande variação e pouco avanço líquido.

A fórmula exata e o tratamento de casos degenerados permanecem para especificação.

### 5.7 Fadiga

Busca representar perda de capacidade de progressão, desaceleração ou deterioração da continuidade do movimento.

Fadiga deve ser tratada como fenômeno independente de reversão. Uma trajetória pode apresentar fadiga e continuar na mesma direção, lateralizar ou reverter.

### 5.8 Regime

Busca caracterizar estados estatísticos do mercado, como condições de tendência, lateralização ou mudanças de comportamento. A definição operacional e a eventual classificação latente devem ser especificadas separadamente.

## 6. Chave temporal de features

### 6.1 Finalidade

A chave temporal de features serve para formular e caracterizar as variáveis em diferentes escalas. Sua função é estabilizar/organizar a informação observada, não definir o período de treinamento nem o horizonte previsto.

### 6.2 Janelas confirmadas

| Chave | Duração |
|---|---:|
| W7 | 7 dias corridos |
| W15 | 15 dias corridos |
| W30 | 30 dias corridos |
| W90 | 90 dias corridos |
| W180 | 180 dias corridos |
| W365 | 365 dias corridos |

Essas janelas são durações de calendário, não quantidades de candles ou observações.

Para uma data de referência `t`, a janela é conceitualmente o intervalo entre `t-D` e `t`, considerando observações canônicas efetivamente disponíveis nesse intervalo, inclusive candles imputados pela Spec.C.00. Não são criadas observações em períodos sem negociação prevista.

### 6.3 Independência

A janela W365 de uma feature não obriga o treinamento a durar 365 dias. É válido, por exemplo, formular uma feature com rolling de 365 dias, treinar com três anos de histórico e prever um horizonte de 30 dias.

### 6.4 Pendências para a Spec temporal

A Spec deve determinar, entre outros:
- convenção exata de inclusão/exclusão das extremidades;
- timestamp de referência;
- fuso horário;
- observação mínima por janela;
- comportamento quando não houver dados suficientes;
- tratamento de observações irregulares em cada classe de feature.

## 7. Chave temporal de treinamento — Walk-Forward Analysis (WFA)

### 7.1 Finalidade

A chave temporal de treinamento define a janela usada para aprendizagem, validação e teste. É independente das janelas das features e dos horizontes dos alvos.

### 7.2 Configuração inicial confirmada

| Segmento | Duração inicial |
|---|---:|
| Treinamento | 90 dias corridos |
| Validação | 30 dias corridos |
| Teste OOS | 30 dias corridos |
| Deslocamento do ciclo | 30 dias corridos |

O treinamento é móvel (*rolling*), não crescente (*expanding*).

### 7.3 Treinamento configurável

A duração do treinamento deve ser parametrizável. Foram citadas como possibilidades de configuração durações maiores, por exemplo:
- 180 dias;
- 365 dias;
- 730 dias;
- 1095 dias (3 anos).

A lista é ilustrativa; o conjunto final de valores aceitos e a parametrização devem ser definidos na Spec implementável.

### 7.4 Representação temporal preliminar

Para uma data de encerramento `T` e duração de treinamento `L`:

- `Train = [T-(L+60), T-60)`
- `Validation = [T-60, T-30)`
- `Test = [T-30, T)`

O ciclo seguinte desloca-se 30 dias corridos.

Esta representação foi apresentada como formulação da configuração inicial. A Spec deve fechar sem ambiguidades a semântica de `T`, os timestamps, a inclusão/exclusão de fronteiras e o momento em que cada ciclo é executado.

### 7.5 Independência

O período de treinamento não é determinado pelo horizonte do alvo nem pela janela de feature. Treinar três anos para prever 30 dias é uma configuração conceitualmente válida.

### 7.6 Purging, embargo e maturação

Purging, embargo e maturação dos alvos devem ser tratados em especificação própria. Não devem ser confundidos com as três chaves temporais nem introduzidos informalmente na definição básica do WFA.

## 8. Chave temporal de alvos

### 8.1 Finalidade

A chave temporal dos alvos define o horizonte futuro para o qual o modelo estima probabilidades. É independente da janela de features e do período de treinamento.

### 8.2 Horizontes confirmados

| Chave | Horizonte |
|---|---:|
| H1 | 1 dia corrido |
| H5 | 5 dias corridos |
| H30 | 30 dias corridos |

Os horizontes são expressos em dias corridos.

### 8.3 Regra conceitual para a observação futura

Para uma observação em `t` e horizonte `h`, a data nominal é `t+h`. A observação efetiva é a primeira sessão com dados na data nominal ou posteriormente:

`τ(t,h) = min{s : s >= t+h, s possui observação}`

Não interpolar, preencher ou criar preço artificial. Deve-se preservar a data nominal e registrar a data efetiva utilizada, bem como a diferença entre elas.

### 8.4 Famílias de alvos e combinações

As três famílias principais são:
- direção;
- retorno à média;
- fadiga.

Com três horizontes (H1, H5, H30), formam nove combinações principais:

| Família | H1 | H5 | H30 |
|---|---|---|---|
| Direção | Direção H1 | Direção H5 | Direção H30 |
| Retorno à média | Retorno H1 | Retorno H5 | Retorno H30 |
| Fadiga | Fadiga H1 | Fadiga H5 | Fadiga H30 |

### 8.5 Distinção de avaliação ainda pendente

A formulação discutida até aqui não fechou completamente a semântica de avaliação:
- direção e retorno à média foram descritos inicialmente como avaliações no endpoint do horizonte;
- fadiga foi descrita como ocorrência de evento dentro do horizonte.

Essa diferença precisa ser deliberadamente confirmada e formalizada na Spec de alvos. Não deve ser resolvida por inferência.

Também permanecem por definir as fórmulas, limiares, classes, tratamento de empate/neutralidade e critérios de maturação de cada alvo.

## 9. Modelagem: arquitetura conceitual

Os modelos citados durante a exploração são candidatos, não escolhas aprovadas.

### 9.1 Candidatos mencionados

| Necessidade | Modelos/métodos citados | Estado |
|---|---|---|
| Classificação tabular e relações não lineares | LightGBM, CatBoost | Propostas |
| Probabilidade direcional / baseline interpretável | Regressão logística | Proposta |
| Relações suaves e interpretáveis | GAM | Proposta |
| Estados/regimes latentes | HMM | Proposta |
| Tempo até evento / ocorrência de fadiga | Survival analysis | Proposta |
| Calibração de probabilidades | Isotonic regression, Platt scaling | Propostas |

A escolha de modelos deve ser feita em Specs específicas, após definição dos alvos, entradas, saídas, protocolo experimental e critérios de comparação.

Não se deve interpretar a tabela como decisão de usar todos os modelos ou como arquitetura final.

### 9.2 Saídas probabilísticas pretendidas

O pipeline pretende produzir probabilidades, e não apenas rótulos determinísticos, para:
- classes direcionais (alta, lateralização, baixa);
- evento/condição de retorno à média;
- evento/condição de fadiga.

O formato exato das saídas, a semântica de cada probabilidade, a normalização e a calibração devem ser formalizados nas Specs de modelagem e alvos.

## 10. PCA e tratamento de redundância

### 10.1 Decisão de organização

O usuário reservou a **Spec.A** para PCA. PCA deve ser tratado em etapa própria, sem misturar sua definição à Spec temporal.

### 10.2 Hipótese experimental

PCA foi levantado como possível mecanismo para reduzir redundância e ruído entre features. Não está aprovado como filtro universal nem como etapa obrigatória do pipeline.

A hipótese deve ser testada experimentalmente, comparando pelo menos:
- ausência de PCA;
- PCA global;
- PCA aplicado por classe de feature.

A comparação deve determinar se PCA melhora ou prejudica desempenho, estabilidade, interpretação e qualidade probabilística.

### 10.3 Pendências da Spec.A

Devem ser definidos:
- conjunto de variáveis submetidas a PCA;
- ajuste do PCA apenas com dados permitidos do conjunto de treino;
- regra de transformação de validação e teste;
- padronização/normalização anterior, se aplicável;
- critério de retenção de componentes;
- tratamento de componentes e variáveis com escala diferente;
- prevenção de vazamento temporal;
- métricas de comparação;
- protocolo para PCA global versus por classe;
- critério para aceitar ou rejeitar PCA em cada experimento.

Nenhuma dessas escolhas deve ser presumida neste documento.

## 11. Avaliação, validação e calibração

A arquitetura prevê avaliação por WFA e teste fora da amostra. A avaliação deve considerar a natureza probabilística das saídas, não apenas acurácia de classificação.

A calibração de probabilidades foi identificada como parte relevante da pesquisa, com isotonic regression e Platt scaling citados como candidatos.

As métricas finais, benchmarks, critérios de aceitação, método de calibração, momento de ajuste e agregação dos resultados ainda precisam de Specs próprias.

A separação temporal dos dados deve impedir que informação futura influencie:
- construção de features;
- ajuste de transformações;
- PCA;
- treinamento;
- calibração;
- seleção de hiperparâmetros;
- avaliação.

O desenho exato de purging, embargo e maturação deve ser especificado antes de implementar a avaliação definitiva.

## 12. Organização preliminar das Specs

A organização abaixo registra a sequência conceitual discutida, não uma autorização automática para iniciar cada documento.

| Identificador | Tema | Estado |
|---|---|---|
| Spec.A.00 | Regra geral de PCA | Reservada; ainda não formulada/aprovada |
| Spec.A.01+ | Experimentos ou PCA por classe/feature, se necessário | A definir |
| Spec.B.00 | Chave temporal do pipeline | v1.1 aprovada; compatível com a Spec.C.00 |
| Spec.C.00 | Contrato de Dados M1 US500 Tickmill | v1.0 aprovada e materializada |
| Specs de features | Definição matemática das classes e variáveis | A definir |
| Specs de alvos | Direção, retorno à média e fadiga | A definir |
| Specs de WFA e validação | Purging, embargo, maturação e execução dos ciclos | A definir |
| Specs de modelos | Arquiteturas e interfaces por família de alvo | A definir |
| Specs de avaliação | Métricas, calibração, benchmarks e critérios | A definir |

A divisão final e a sequência devem ser discutidas e autorizadas conforme o SDD.

## 13. Estado atual consolidado

### 13.1 Decisões confirmadas

- O pipeline estuda direção, retorno à média e fadiga como fenômenos distintos.
- Fadiga não equivale a reversão.
- Há oito classes conceituais de features: posição, deslocamento, velocidade, aceleração, volatilidade, eficiência, fadiga e regime.
- As janelas temporais de features são W7, W15, W30, W90, W180 e W365, em dias corridos.
- O WFA inicial é treino 90 dias, validação 30 dias, teste OOS 30 dias e deslocamento de 30 dias corridos.
- O período de treino é configurável para janelas maiores.
- Os horizontes dos alvos são H1, H5 e H30, em dias corridos.
- As três chaves temporais são independentes.
- A entrada inicial é US500 M1 do MT5 Tickmill, normalizada para UTC pelo calendário versionado da corretora.
- Não há candles artificiais em períodos sem negociação prevista.
- Lacunas M1 dentro de sessão prevista são imputadas por mediana móvel de até cinco candles anteriores, com auditoria e elegibilidade integral.
- PCA fica reservado para Spec.A e deve ser avaliado experimentalmente, não presumido como solução.
- As Specs devem ser implementáveis sem inferências e seguir o processo definido no SDD.

### 13.2 Propostas ainda não aprovadas

- Uso de LightGBM, CatBoost, regressão logística, GAM, HMM e survival analysis.
- Uso de isotonic regression e Platt scaling para calibração.
- Comparações experimentais entre ausência de PCA, PCA global e PCA por classe.
- A divisão final de todos os domínios em Specs principais e subSpecs.

### 13.3 Pendências técnicas explícitas

- Definição matemática de cada feature, seus parâmetros, unidades e casos-limite.
- Definição matemática dos três alvos e seus limiares/classes.
- Confirmação da semântica endpoint versus evento-dentro-do-horizonte.
- Regras de disponibilidade histórica e aquecimento das janelas de features.
- Quantidade mínima de observações e tratamento de janelas insuficientes.
- Parâmetros aceitos para a duração configurável do treino.
- Semântica operacional de `T` no WFA.
- Purging, embargo e maturação dos alvos.
- Especificação do PCA e protocolo experimental.
- Modelos definitivos e suas interfaces.
- Métricas, benchmarks, calibração e critérios de aceitação.
- Formatos de entrada/saída, persistência, auditoria e reprodutibilidade.

## 14. Relação entre este documento, o SDD e as Specs

- **SDD.md:** define como as Specs são formuladas, revisadas, aprovadas, versionadas e entregues.
- **pipeline.md (este documento):** consolida a arquitetura científica e o estado das decisões.
- **Specs aprovadas:** definem os contratos técnicos implementáveis de cada etapa.

Este documento é uma consolidação de contexto e não autoriza implementação de itens cujas regras ainda estejam pendentes. Em caso de dúvida técnica, a Spec específica deve fechar a decisão antes da implementação.

## 15. Regra de continuidade

Ao iniciar uma nova etapa do projeto:
1. ler o SDD;
2. ler este pipeline;
3. ler as últimas versões aprovadas das Specs relevantes;
4. identificar o próximo trabalho autorizado;
5. não presumir aprovação de propostas;
6. continuar pelo fluxo obrigatório do SDD.

## 16. Histórico de versões

| Versão | Data | Alteração | Estado |
|---|---|---|---|
| v1.0 | 2026-12-23 | Consolidação conceitual inicial. | Substituída por v1.1. |
| v1.1 | 2026-12-23 | Incorpora Spec.C.00 e substitui a proibição absoluta de imputação pela regra limitada a lacunas intrassessão previstas. | Aprovada |

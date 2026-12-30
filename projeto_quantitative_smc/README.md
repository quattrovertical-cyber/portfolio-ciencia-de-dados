# Quantitative SMC — Reversão e Continuidade no US500

![Status](https://img.shields.io/badge/Status-Em%20Implementa%C3%A7%C3%A3o-yellow?style=for-the-badge)
![Python](https://img.shields.io/badge/Python-3776AB?style=for-the-badge&logo=python&logoColor=white)
![SDD](https://img.shields.io/badge/Metodologia-Matt%20Pocock%20Skills%20%2F%20TDD-8A2BE2?style=for-the-badge)
![Tickmill](https://img.shields.io/badge/Dados-US500%20Ticks%20MT5-2088FF?style=for-the-badge)

> [!IMPORTANT]
> **Status do Projeto:** Em implementação (Arquitetura científica e roadmap completo de 25 domínios `A–Y` definidos com diretrizes teóricas em `docs/`; fase inicial de especificação técnica — aguardando abertura e aprovação da primeira unidade **`Spec.A.00`** em `docs/specs/`).

| Etapa | Escopo | Status |
| :--- | :--- | :--- |
| **1. Diretrizes & Mapa A–Y** | Guias de *Market/Volume Profile*, *SMC/ICT*, hipótese de deslocamento e roadmap de Specs | ✅ Concluído |
| **2. Perfis (Domínios A–F)** | Especificação e TDD de TPOs, permanência, *Volume Profile*, Delta/CVD e cortes alinhados (`Spec.A.00+`) | 🔄 Em andamento |
| **3. Features SMC/ICT (G–R)** | Formalização causal de estrutura, liquidez, *sweeps*, *displacement*, *MSS*, *OBs*, *FVG* e *PO3* | ⏳ Planejado |
| **4. Amostra, Modelo & WFA (S–Y)** | Definição de eventos, treino por *backpropagation* e teste OOS pareado (`X + G + Z` vs. `X + G`) | ⏳ Planejado |

Investigação quantitativa orientada a especificações e testes (*TDD*) que avalia se o **tempo e a atividade de atualizações do Bid por ponto de deslocamento** aumentam o poder preditivo para distinguir **retorno à faixa (*liquidity sweep*)** de **continuidade (*liquidity run*)** após a ultrapassagem de extremos conhecidos no **US500 (Tickmill MT5)**, combinando *Market Profile*, *Volume Profile*, estrutura *SMC/ICT* e redes neurais treinadas por *backpropagation* sob *Walk-Forward Analysis*.

> [!IMPORTANT]
> **Instrução obrigatória para o agente**
>
> Antes de usar qualquer skill no Quantitative SMC, leia `projeto_quantitative_smc/README.md` na branch `main` de `quattrovertical-cyber/portfolio-ciencia-de-dados`. Siga a hierarquia documental e as [regras obrigatórias para as skills](#regras-obrigatórias-para-as-skills). Trabalhe apenas na unidade autorizada. Se faltar uma decisão essencial ou uma skill conflitar com essas regras, interrompa a etapa afetada e consulte o pesquisador.

## Hierarquia e localização dos documentos

Este README é o pipeline do projeto. Os caminhos abaixo são relativos a `projeto_quantitative_smc/`.

| Papel | Documento ou recurso | Responsabilidade |
| --- | --- | --- |
| **Diretriz primária** | Pipeline · `README.md` | Define o objetivo, a sequência das etapas, as dependências e os critérios científicos. Registra o estado das decisões. |
| **Diretriz secundária** | [`docs/Guia_Perfis_US500_MT5.md`](docs/Guia_Perfis_US500_MT5.md) | Orienta a construção e a verificação dos perfis do US500 no MT5 com base na proposta v0.1. |
| **Diretriz secundária** | [`docs/SMC_ICT.md`](docs/SMC_ICT.md) | Fornece os conceitos de SMC/ICT e as hipóteses que orientam a definição das features. |
| **Hipótese principal da WFA** | [`docs/Apendice_Deslocamento_por_Eventos.md`](docs/Apendice_Deslocamento_por_Eventos.md) | Investiga o ganho preditivo do tempo e da atividade de cotação por ponto de deslocamento do Bid. O apêndice segue as diretrizes deste pipeline. |
| **Método de trabalho** | [Skills originais de Matt Pocock](https://github.com/mattpocock/skills) · agente | Conduzem a investigação, a redação das Specs e a implementação orientada por testes. |
| **Especificações de construção** | Specs aprovadas em [`docs/specs/`](docs/specs/) | Cada revisão aprovada define o contrato técnico, as interfaces e os testes da sua unidade. |

## Regras obrigatórias para as skills

Mantenha as skills originais intactas. Use `setup-matt-pocock-skills` para configurar apenas este subprojeto e selecione **Local Markdown** para as candidatas. Registre a instrução de abertura deste README nas instruções do projeto no ChatGPT ou no `AGENTS.md` do subprojeto no Codex, conforme o ambiente de trabalho.

### Critérios científicos de aceitação

Antes de submeter uma Spec à aprovação, indique onde a candidata atende a **cada um dos seis critérios** nas decisões de implementação ou de teste. Justifique na própria Spec os itens inaplicáveis. Se faltar evidência, retome a investigação.

| Critério | Evidência exigida na Spec |
| --- | --- |
| Formalização matemática | Definir entradas, saídas, fórmulas, símbolos, unidades, parâmetros e ordem de cálculo. |
| Causalidade temporal | Definir o que se conhece no corte, inclusive quais alvos já podem entrar no treino. Especificar como verificar que acrescentar dados futuros não altera as entradas e previsões anteriores. |
| Reprodutibilidade | Indicar quais resultados devem coincidir exatamente e quais admitem tolerância. Fixar precisão, limites de erro e controles de aleatoriedade aplicáveis. |
| Casos de referência independentes | Fornecer entradas concretas e resultados esperados calculados independentemente da implementação, com os passos do cálculo. |
| Casos-limite | Especificar o comportamento nos limites, empates, ausências e dados inválidos, inclusive falhas observáveis. |
| Independência da conversa | Identificar a unidade, as revisões das fontes e dependências, as interfaces e o procedimento de verificação. Outro agente deve conseguir implementar e testar sem o histórico do chat. |

### Da investigação à implementação

1. **Investigar.** Localize a unidade no mapa e confira as dependências. Use `grill-with-docs` com `grilling` e `domain-modeling` para consultar as fontes, resolver ambiguidades e registrar decisões. Confirme com o pesquisador quais interfaces públicas serão testadas.
2. **Redigir.** Use `to-spec` para sintetizar as decisões em `.scratch/<unidade>/spec.md`. Vincule cada requisito a um caso de teste e ao resultado esperado. Mantenha a candidata fora do GitHub, inclusive das issues.
3. **Revisar e publicar.** Confira os seis critérios e apresente a versão integral ao pesquisador. O rótulo local `ready-for-agent` serve apenas à triagem. Publique em `docs/specs/` apenas o texto exato da revisão aprovada expressamente pelo pesquisador. Qualquer alteração posterior exige nova versão e aprovação.
4. **Implementar.** Aguarde autorização explícita para codificar. Use `tdd` nas interfaces da revisão aprovada. Para cada comportamento, observe o teste falhar, implemente o necessário para passar e refatore. Informe os testes executados, os resultados e as verificações pendentes.

## Objetivo da pesquisa

**Quando o preço ultrapassa um topo ou fundo conhecido, o que ajuda a distinguir um retorno à faixa de uma continuação do movimento?**

Com dados do US500 da Tickmill no MetaTrader 5, a investigação principal testa se o tempo e a quantidade de atualizações do Bid por ponto de deslocamento ajudam a prever esse desfecho. Os dois modelos usam a mesma estrutura SMC/ICT, os mesmos perfis e as mesmas características geométricas das passagens.

Um extremo é observável. A concentração de ordens nesse nível é uma hipótese. A reação posterior do preço é o resultado a investigar. O volume de ticks mede atualizações de cotação e o delta descreve mudanças do Bid. Nenhum dos dois identifica a intenção dos participantes.

## Pipeline

| Ordem | Etapa | Domínios | Resultado esperado |
| --- | --- | --- | --- |
| 1 | [Market Profile](#market-profile) | A–C | Visitas por bloco de tempo, permanência e níveis por preço |
| 2 | [Volume Profile](#volume-profile) | D–F | Atividade e direção dos ticks, com os dois perfis alinhados no tempo |
| 3 | [Features SMC/ICT](#features-smcict) | G–R | Eventos e regiões ligados aos perfis disponíveis em cada instante |
| 4 | [Amostra e alvos](#amostra-e-alvos) | S–T | Observações que separam a informação disponível do desfecho futuro |
| 5 | [Modelo e retropropagação](#modelo-e-retropropagação) | U–V | Referência de comparação e modelo treinável por *backpropagation* |
| 6 | [Métricas de teste](#métricas-de-teste) | W | Critérios de comparação definidos antes do teste |
| 7 | [Walk-forward analysis (WFA)](#walk-forward-analysis) | X–Y | Estimativa do ganho preditivo fora da amostra ao incluir tempo e atividade de cotação por ponto |

## Escopo e decisões

**Escopo confirmado** — Construir os perfis na ordem indicada, relacioná-los às features SMC/ICT e avaliar um modelo com retropropagação por meio de métricas de teste e WFA.

**Proposta** — A decomposição abaixo reserva uma entrega verificável por Spec. Os parâmetros do guia, as regras dos detectores, os alvos, a arquitetura, as métricas e as janelas da WFA ficam para decisão nas respectivas Specs.

**Situação inicial** — Nenhuma Spec aprovada ou materializada. A primeira unidade a discutir é `Spec.A.00`. A abertura de cada Spec e a aprovação de sua revisão integral exigem autorização explícita.

## Como ler o mapa

Expanda cada domínio para ver a sequência proposta. A Spec `00` estabelece o contrato comum. Cada subSpec herda as regras aplicáveis desse contrato. As dependências determinam a ordem de implementação.

Na coluna **Também requer**, `A.03` abrevia `Spec.A.03`, `A.03–05` inclui as três unidades e `G–R` indica as saídas dos domínios G a R. O traço indica que não há outra dependência.

Este README registrará a versão, o estado, as decisões e as pendências de cada Spec. As Specs aprovadas ficarão em [`docs/specs/`](docs/specs/) com o nome `Spec.X.NN_titulo_vM.m.md`, a partir de `v1.0`. Cada Spec identificará as revisões e seções que utiliza, a interface que entrega e como verificar o resultado em uma sessão nova.

## Market Profile

O guia propõe perfis M5, M15, H1 e D1. Um TPO (*Time Price Opportunity*) registra a visita do preço a uma faixa em um bloco de tempo. A permanência mede a duração da cotação nessa faixa.

<details>
<summary><strong>A · Do tick à distribuição de TPOs</strong> · Guia §§ 1 e 3</summary>

| Spec | Entrega | Também requer |
| --- | --- | --- |
| `Spec.A.00` | Definir a chave do Market Profile por símbolo, frequência, início e corte | — |
| `Spec.A.01` | Ler os ticks do US500 exportados do MT5 | — |
| `Spec.A.02` | Preservar a ordem de chegada, inclusive nos empates de horário | A.01 |
| `Spec.A.03` | Delimitar o dia do servidor e as sessões de cotação | A.01 |
| `Spec.A.04` | Delimitar as janelas M5, M15, H1 e D1 | A.03 |
| `Spec.A.05` | Reconstruir o Bid de cada atualização na sessão contínua | A.02–03 |
| `Spec.A.06` | Sinalizar dados ausentes ou inválidos por janela | A.04–05 |
| `Spec.A.07` | Localizar cada Bid na grade comum de preços | A.05–06 |
| `Spec.A.08` | Obter abertura, máxima, mínima e fechamento do Bid por janela | A.04–06 |
| `Spec.A.09` | Identificar os blocos de tempo de cada frequência | A.04 |
| `Spec.A.10` | Registrar em quais blocos o preço visitou cada faixa | A.07, A.09 |
| `Spec.A.11` | Contar TPOs por faixa | A.10 |
| `Spec.A.12` | Medir a frequência de presença nos blocos observados | A.09–11 |
| `Spec.A.13` | Medir a participação de cada faixa no total de TPOs | A.11 |

</details>

<details>
<summary><strong>B · Permanência da cotação</strong> · Guia § 3</summary>

| Spec | Entrega | Também requer |
| --- | --- | --- |
| `Spec.B.00` | Definir o intervalo de validade da cotação para medir permanência | A.03–06 |
| `Spec.B.01` | Repartir a duração válida entre janelas consecutivas | A.04 |
| `Spec.B.02` | Acumular tempo por faixa, inclusive com Bid herdado | A.07, B.01 |
| `Spec.B.03` | Medir a participação temporal de cada faixa | B.02 |
| `Spec.B.04` | Medir a cobertura do tempo de cotação previsto | A.03, B.02 |
| `Spec.B.05` | Localizar a faixa de maior permanência | B.02 |

</details>

<details>
<summary><strong>C · Níveis e regiões do Market Profile</strong> · Guia § 4</summary>

| Spec | Entrega | Também requer |
| --- | --- | --- |
| `Spec.C.00` | Representar níveis e regiões na grade de preços | A.07 |
| `Spec.C.01` | Localizar o ponto de controle por TPO (TPOC) e resolver empates | A.11 |
| `Spec.C.02` | Delimitar a área de valor por TPO e suas bordas VAL e VAH | A.11, C.01 |
| `Spec.C.03` | Medir a distância do Bid ao TPOC | A.08, C.01 |
| `Spec.C.04` | Identificar o toque na faixa do TPOC | A.05, C.01 |
| `Spec.C.05` | Marcar faixas com um único TPO | A.11 |
| `Spec.C.06` | Localizar sequências internas de impressões únicas (*single prints*) | C.05 |
| `Spec.C.07` | Localizar caudas nas extremidades do perfil | C.05 |
| `Spec.C.08` | Delimitar o balanço inicial diário (IB) | A.03, A.05 |
| `Spec.C.09` | Medir extensões além das bordas do IB | C.08 |
| `Spec.C.10` | Medir a migração do TPOC entre períodos completos | C.01 |
| `Spec.C.11` | Medir a migração do TPOC entre cortes do D1 em formação | C.01 |

</details>

## Volume Profile

O Volume Profile usa os mesmos ticks, janelas e faixas do Market Profile. A direção de cada atualização é determinada antes do agrupamento por preço. Os dois perfis calculam seus níveis separadamente, um com o peso dos ticks e outro com o dos TPOs.

<details>
<summary><strong>D · Atividade e direção dos ticks</strong> · Guia §§ 1–2</summary>

| Spec | Entrega | Também requer |
| --- | --- | --- |
| `Spec.D.00` | Vincular o Volume Profile à chave e à grade do Market Profile | A.00, A.04, A.06–07 |
| `Spec.D.01` | Classificar cada atualização do Bid como alta, baixa ou neutra | A.02–03, A.05 |
| `Spec.D.02` | Contar as atualizações de cada classe por faixa de chegada | D.01 |
| `Spec.D.03` | Obter o volume de ticks por faixa | D.02 |
| `Spec.D.04` | Medir a participação da faixa no volume total | D.03 |
| `Spec.D.05` | Calcular o delta de ticks por faixa | D.02 |
| `Spec.D.06` | Calcular o delta relativo da faixa | D.03, D.05 |
| `Spec.D.07` | Consolidar o delta do candle | D.05 |
| `Spec.D.08` | Acumular o delta diário (CVD) na sequência de ticks | D.01 |

</details>

<details>
<summary><strong>E · Níveis e regiões do Volume Profile</strong> · Guia § 4</summary>

| Spec | Entrega | Também requer |
| --- | --- | --- |
| `Spec.E.00` | Associar o peso de ticks a cada faixa do perfil | C.00, D.03 |
| `Spec.E.01` | Aplicar o critério de ponto de controle ao volume de ticks (VPOC) | C.01 |
| `Spec.E.02` | Delimitar a área de valor por volume e suas bordas VAL e VAH | C.02, E.01 |
| `Spec.E.03` | Medir a distância do Bid ao VPOC | A.08, E.01 |
| `Spec.E.04` | Identificar o toque na faixa do VPOC | A.05, E.01 |
| `Spec.E.05` | Delimitar patamares de volume | D.03 |
| `Spec.E.06` | Identificar nós de alto volume (HVN) | E.05 |
| `Spec.E.07` | Identificar nós de baixo volume (LVN) | E.05 |
| `Spec.E.08` | Medir a migração do VPOC entre períodos completos | E.01 |
| `Spec.E.09` | Medir a migração do VPOC entre cortes do D1 em formação | E.01 |

</details>

<details>
<summary><strong>F · Perfis disponíveis em cada corte</strong> · Guia §§ 5–6</summary>

| Spec | Entrega | Também requer |
| --- | --- | --- |
| `Spec.F.00` | Distinguir perfis parciais, finais e incompletos no corte | A.00, A.06, D.00 |
| `Spec.F.01` | Alinhar ao fechamento M5 os perfis intradiários já encerrados | A.04, A.08 |
| `Spec.F.02` | Preservar a versão do D1 conhecida em cada corte | A.09–11, C.11, E.09 |
| `Spec.F.03` | Disponibilizar o D1 encerrado como referência do dia seguinte | A.03, F.02 |
| `Spec.F.04` | Reunir as medidas por faixa de preço | A.10–13, B.02–03, C.05–07, D.02–06, E.05–07 |
| `Spec.F.05` | Reunir as medidas por perfil | A.08, B.04–05, C.01–04, C.08–11, D.07–08, E.01–04, E.08–09 |
| `Spec.F.06` | Associar cada corte às suas duas distribuições e aos seus níveis | F.01–05 |
| `Spec.F.07` | Reproduzir os perfis da amostra Tickmill do guia (§ 6) | F.06 |
| `Spec.F.08` | Verificar equivalência entre leitura contínua e leitura em lotes | F.06 |
| `Spec.F.09` | Verificar se acrescentar ticks futuros preserva os cortes anteriores | F.06 |

</details>

## Features SMC/ICT

Os detectores identificam eventos e regiões. As linhas **MP** e **VP** medem, em Specs separadas, como esses eventos e regiões se relacionam com cada perfil. A faixa de negociação vem antes da liquidez interna e externa porque define os limites dessa classificação.

<details>
<summary><strong>G · Topos e fundos estruturais</strong> · SMC/ICT § 1</summary>

| Spec | Entrega | Também requer |
| --- | --- | --- |
| `Spec.G.00` | Distinguir o instante de formação de um extremo do instante de confirmação | A.08, F.06 |
| `Spec.G.01` | Identificar topo de curto prazo (STH) | — |
| `Spec.G.02` | Identificar fundo de curto prazo (STL) | — |
| `Spec.G.03` | Identificar topo intermediário (ITH) | G.01 |
| `Spec.G.04` | Identificar fundo intermediário (ITL) | G.02 |
| `Spec.G.05` | Identificar topo de longo prazo (LTH) | G.03 |
| `Spec.G.06` | Identificar fundo de longo prazo (LTL) | G.04 |
| `Spec.G.07` | Relacionar extremos confirmados entre escalas | G.01–06 |
| `Spec.G.08` | **MP** · Localizar cada extremo em relação à área de valor por TPO | G.01–06, C.02 |
| `Spec.G.09` | **VP** · Medir a distância de cada extremo ao VPOC | G.01–06, E.01 |

</details>

<details>
<summary><strong>H · Estados do mercado</strong> · SMC/ICT § 1</summary>

| Spec | Entrega | Também requer |
| --- | --- | --- |
| `Spec.H.00` | Delimitar o trecho de preço sob análise em cada escala | G.07 |
| `Spec.H.01` | Identificar consolidação (*consolidation*) | — |
| `Spec.H.02` | Identificar expansão (*expansion*) | — |
| `Spec.H.03` | Identificar retração (*retracement*) | H.02 |
| `Spec.H.04` | Identificar reversão estrutural já observada (*reversal*) | H.02 |
| `Spec.H.05` | **MP** · Medir a migração do TPOC durante cada estado | H.01–04, C.10–11 |
| `Spec.H.06` | **VP** · Medir a migração do VPOC durante cada estado | H.01–04, E.08–09 |

</details>

<details>
<summary><strong>I · Faixa de negociação e valor relativo</strong> · SMC/ICT § 7</summary>

| Spec | Entrega | Também requer |
| --- | --- | --- |
| `Spec.I.00` | Delimitar a faixa de negociação (*dealing range*) por estrutura | G.07 |
| `Spec.I.01` | Determinar o ponto médio da faixa (*equilibrium*) | — |
| `Spec.I.02` | Localizar o preço na região de *premium* | I.01 |
| `Spec.I.03` | Localizar o preço na região de *discount* | I.01 |
| `Spec.I.04` | Comparar a posição relativa do preço entre escalas | I.01–03 |
| `Spec.I.05` | **MP** · Posicionar o TPOC na faixa estrutural | I.01–03, C.01 |
| `Spec.I.06` | **VP** · Posicionar o VPOC na faixa estrutural | I.01–03, E.01 |

</details>

<details>
<summary><strong>J · Níveis e regiões de liquidez presumida</strong> · SMC/ICT § 2</summary>

| Spec | Entrega | Também requer |
| --- | --- | --- |
| `Spec.J.00` | Representar um nível candidato desde o instante em que se torna conhecido | G.00, F.06 |
| `Spec.J.01` | Recuperar topos anteriores confirmados | G.01, G.03, G.05 |
| `Spec.J.02` | Recuperar fundos anteriores confirmados | G.02, G.04, G.06 |
| `Spec.J.03` | Localizar máximas diárias de referência | F.02–03 |
| `Spec.J.04` | Localizar mínimas diárias de referência | F.02–03 |
| `Spec.J.05` | Localizar máximas semanais de referência | J.03 |
| `Spec.J.06` | Localizar mínimas semanais de referência | J.04 |
| `Spec.J.07` | Agrupar topos relativamente iguais (EQH) | J.01 |
| `Spec.J.08` | Agrupar fundos relativamente iguais (EQL) | J.02 |
| `Spec.J.09` | Identificar resistência estrutural | J.01 |
| `Spec.J.10` | Identificar suporte estrutural | J.02 |
| `Spec.J.11` | Localizar liquidez compradora presumida (*buy-side liquidity*, BSL) | J.01, J.03, J.05, J.07, J.09 |
| `Spec.J.12` | Localizar liquidez vendedora presumida (*sell-side liquidity*, SSL) | J.02, J.04, J.06, J.08, J.10 |
| `Spec.J.13` | Agrupar níveis em regiões candidatas (*liquidity pools*) | J.11–12 |
| `Spec.J.14` | Identificar liquidez externa à faixa (*external range liquidity*) | I.00, J.13 |
| `Spec.J.15` | Identificar liquidez interna à faixa (*internal range liquidity*) | I.00, J.13 |
| `Spec.J.16` | Identificar a região que poderia atrair o preço (*draw on liquidity*) | J.14–15 |
| `Spec.J.17` | **MP** · Medir a frequência de visitas em cada região candidata | J.13, A.12 |
| `Spec.J.18` | **MP** · Medir o tempo de permanência na região | J.13, B.02 |
| `Spec.J.19` | **VP** · Medir a participação da região no volume de ticks | J.13, D.04 |
| `Spec.J.20` | **VP** · Localizar a região em relação aos nós de volume | J.13, E.06–07 |

</details>

<details>
<summary><strong>K · Ultrapassagem, retorno e continuidade</strong> · SMC/ICT § 2</summary>

| Spec | Entrega | Também requer |
| --- | --- | --- |
| `Spec.K.00` | Marcar a ultrapassagem de um nível conhecido sem antecipar o desfecho | J.11–13, A.05 |
| `Spec.K.01` | Reconhecer uma ultrapassagem com retorno já confirmado (*liquidity sweep*) | — |
| `Spec.K.02` | Reconhecer uma ultrapassagem com continuidade já confirmada (*liquidity run*) | — |
| `Spec.K.03` | **MP** · Medir a permanência observada além do nível até o corte | B.02, F.06 |
| `Spec.K.04` | **MP** · Localizar a ultrapassagem em relação às bordas do IB | C.08–09, F.06 |
| `Spec.K.05` | **VP** · Medir o delta de ticks na região atravessada até o corte | D.05, F.06 |
| `Spec.K.06` | **VP** · Medir a variação do CVD até o corte do evento | D.08, F.06 |

</details>

<details>
<summary><strong>L · Deslocamento (displacement)</strong> · SMC/ICT § 3</summary>

| Spec | Entrega | Também requer |
| --- | --- | --- |
| `Spec.L.00` | Delimitar o movimento candidato a deslocamento | A.08, H.00 |
| `Spec.L.01` | Medir a magnitude do impulso | — |
| `Spec.L.02` | Medir a predominância direcional | — |
| `Spec.L.03` | Medir a sobreposição entre candles consecutivos | — |
| `Spec.L.04` | Identificar o deslocamento a partir das medidas observadas | L.01–03 |
| `Spec.L.05` | **MP** · Medir o tempo de passagem pelas faixas do deslocamento | L.04, B.02 |
| `Spec.L.06` | **VP** · Relacionar o avanço do preço ao delta de ticks | L.04, D.07 |

A [hipótese principal da WFA](docs/Apendice_Deslocamento_por_Eventos.md) usa a primeira passagem do Bid por barreiras de preço para descrever a trajetória antes do corte. A ultrapassagem de um nível conhecido continua sendo a unidade de previsão. Cada passagem observada fornece contexto para essa previsão.

</details>

<details>
<summary><strong>M · Mudança de estrutura com prioridade ao MSS</strong> · SMC/ICT § 4</summary>

| Spec | Entrega | Também requer |
| --- | --- | --- |
| `Spec.M.00` | Identificar o extremo estrutural de referência para a ruptura | G.07, H.00 |
| `Spec.M.01` | Detectar a mudança de estrutura com deslocamento (*Market Structure Shift*, MSS) | L.04 |
| `Spec.M.02` | Situar o MSS no contexto da escala superior | M.01, G.07 |
| `Spec.M.03` | Examinar a hipótese complementar de continuidade (*Break of Structure*, BOS) | H.02 |
| `Spec.M.04` | Examinar a hipótese complementar de mudança de comportamento (*Change of Character*, CHoCH) | H.00 |
| `Spec.M.05` | **MP** · Localizar o MSS em relação à área de valor por TPO | M.01, C.02 |
| `Spec.M.06` | **VP** · Localizar o MSS em relação à área de valor por volume | M.01, E.02 |

</details>

<details>
<summary><strong>N · Order Blocks e blocos derivados</strong> · SMC/ICT § 5</summary>

| Spec | Entrega | Também requer |
| --- | --- | --- |
| `Spec.N.00` | Delimitar a região de origem de um movimento, inclusive com múltiplos candles | A.08, G.07 |
| `Spec.N.01` | Identificar *Bullish Order Block* | L.04 |
| `Spec.N.02` | Identificar *Bearish Order Block* | L.04 |
| `Spec.N.03` | Identificar *Mitigation Block* | N.01–02, M.00 |
| `Spec.N.04` | Identificar *Breaker Block* | N.01–02, K.00, M.01 |
| `Spec.N.05` | Identificar *Rejection Block* pelos pavios | A.08 |
| `Spec.N.06` | Identificar *Propulsion Block* | N.01–02, L.04 |
| `Spec.N.07` | Marcar a revisita a um bloco conhecido | N.01–06 |
| `Spec.N.08` | Marcar a invalidação de um bloco | N.01–06 |
| `Spec.N.09` | **MP** · Medir a permanência na região de cada bloco | N.01–06, B.02 |
| `Spec.N.10` | **VP** · Medir a concentração de ticks na região de cada bloco | N.01–06, D.04 |
| `Spec.N.11` | **VP** · Medir o delta relativo na revisita ao bloco | N.07, D.06 |

</details>

<details>
<summary><strong>O · Desequilíbrios (imbalance)</strong> · SMC/ICT § 6</summary>

| Spec | Entrega | Também requer |
| --- | --- | --- |
| `Spec.O.00` | Representar os limites e o instante de confirmação de uma ineficiência | A.08, L.04 |
| `Spec.O.01` | Identificar *Bullish Fair Value Gap* (FVG) | — |
| `Spec.O.02` | Identificar *Bearish Fair Value Gap* (FVG) | — |
| `Spec.O.03` | Identificar uma região extensa de deslocamento acelerado (*Liquidity Void*) | L.04 |
| `Spec.O.04` | Medir a parcela já preenchida de uma região de desequilíbrio | O.01–03 |
| `Spec.O.05` | Associar ineficiências internas à faixa de negociação | I.00, J.15, O.01–03 |
| `Spec.O.06` | **MP** · Medir a sobreposição da região com *single prints* | O.01–03, C.06 |
| `Spec.O.07` | **VP** · Medir a sobreposição da região com nós de baixo volume | O.01–03, E.07 |

</details>

<details>
<summary><strong>P · Regiões de interesse (Premium and Discount Arrays)</strong> · SMC/ICT § 8</summary>

| Spec | Entrega | Também requer |
| --- | --- | --- |
| `Spec.P.00` | Identificar cada região pela origem e pela faixa estrutural vigente | I.00 |
| `Spec.P.01` | Incorporar topos e fundos anteriores | J.01–02 |
| `Spec.P.02` | Incorporar blocos estruturais ativos | N.01–06, N.08 |
| `Spec.P.03` | Incorporar regiões de desequilíbrio | O.01–04 |
| `Spec.P.04` | Classificar cada região em relação a *premium*, *equilibrium* e *discount* | P.01–03, I.01–03 |
| `Spec.P.05` | **MP** · Medir a distância de cada região ao TPOC | P.04, C.01 |
| `Spec.P.06` | **VP** · Medir a distância de cada região ao VPOC | P.04, E.01 |

</details>

<details>
<summary><strong>Q · Tempo e preço (Time and Price)</strong> · SMC/ICT § 9</summary>

| Spec | Entrega | Também requer |
| --- | --- | --- |
| `Spec.Q.00` | Alinhar o relógio das *Kill Zones* ao horário do provedor | A.03–04 |
| `Spec.Q.01` | Delimitar a *Asian Kill Zone* | — |
| `Spec.Q.02` | Delimitar a *London Kill Zone* | — |
| `Spec.Q.03` | Delimitar a *New York Kill Zone* | — |
| `Spec.Q.04` | Delimitar a *London Close Kill Zone* | — |
| `Spec.Q.05` | Associar a localização do preço à janela vigente | Q.01–04, I.01–03 |
| `Spec.Q.06` | **MP** · Medir a presença por faixa em cada janela | Q.01–04, A.12, F.06 |
| `Spec.Q.07` | **VP** · Medir a atividade de ticks por faixa em cada janela | Q.01–04, D.03, F.06 |

</details>

<details>
<summary><strong>R · Power of Three (PO3 ou AMD)</strong> · SMC/ICT § 10</summary>

| Spec | Entrega | Também requer |
| --- | --- | --- |
| `Spec.R.00` | Representar a sequência de fases observáveis por escala | G.07, Q.00 |
| `Spec.R.01` | Marcar a fase candidata de acumulação (*accumulation*) | H.01, J.13 |
| `Spec.R.02` | Marcar a ultrapassagem associada à hipótese de manipulação (*manipulation*) | K.00, R.01 |
| `Spec.R.03` | Marcar a fase direcional de distribuição (*distribution*) | L.04, R.02 |
| `Spec.R.04` | Identificar a fase conhecida no corte sem completar a sequência com dados futuros | R.01–03 |
| `Spec.R.05` | **MP** · Medir a evolução da área de valor por TPO entre fases | R.04, C.02 |
| `Spec.R.06` | **VP** · Medir a variação do CVD em cada fase | R.04, D.08 |

</details>

## Amostra e alvos

Um *sweep* ou *run* confirmado antes do corte pode descrever o histórico. No evento em análise, a reação do preço após a ultrapassagem é exatamente o que se quer prever. Ela entra apenas na construção do alvo.

<details>
<summary><strong>S · Evento de previsão e desfecho</strong> · SMC/ICT § 2 e questão de pesquisa</summary>

| Spec | Entrega | Também requer |
| --- | --- | --- |
| `Spec.S.00` | Definir a unidade de observação para investigar uma ultrapassagem | K.00 |
| `Spec.S.01` | Fixar o instante de previsão e a informação disponível nesse corte | F.06 |
| `Spec.S.02` | Distinguir eventos repetidos no mesmo nível | S.01 |
| `Spec.S.03` | Delimitar o horizonte de observação do desfecho | S.01 |
| `Spec.S.04` | Definir o critério de retorno à faixa após o corte | S.03 |
| `Spec.S.05` | Definir o critério de continuidade após o corte | S.03 |
| `Spec.S.06` | Resolver a ocorrência dos dois movimentos no horizonte | S.04–05 |
| `Spec.S.07` | Tratar casos sem movimento conclusivo | S.04–05 |
| `Spec.S.08` | Distinguir horizonte incompleto de desfecho observado | S.03 |
| `Spec.S.09` | Codificar o alvo de cada observação | S.06–08 |
| `Spec.S.10` | Determinar quando o alvo fica disponível para treino | S.09 |

</details>

<details>
<summary><strong>T · Conjunto de dados para aprendizagem</strong></summary>

| Spec | Entrega | Também requer |
| --- | --- | --- |
| `Spec.T.00` | Identificar cada observação por evento e instante de previsão | S.01–02 |
| `Spec.T.01` | Catalogar a origem e o instante de disponibilidade de cada feature | F.06, G–R |
| `Spec.T.02` | Montar a matriz de entradas com a informação conhecida no corte | T.01 |
| `Spec.T.03` | Distinguir medidas indisponíveis de zeros observados | T.02 |
| `Spec.T.04` | Determinar a elegibilidade de cada observação e o motivo de exclusão | T.03 |
| `Spec.T.05` | Vincular alvos e datas de disponibilidade sem alterar as entradas | T.04, S.09–10 |
| `Spec.T.06` | Verificar que dados posteriores ao corte preservam as entradas | F.09, T.05 |
| `Spec.T.07` | Definir as variantes de entrada com e sem cada perfil para a comparação | T.01, T.04 |

</details>

## Modelo e retropropagação

O mapa separa a definição das arquiteturas candidatas da escolha do modelo em cada rodada. Essa escolha usa a validação interna do período de treino e os critérios definidos em W.

<details>
<summary><strong>U · Seleção e construção do modelo</strong></summary>

| Spec | Entrega | Também requer |
| --- | --- | --- |
| `Spec.U.00` | Definir a tarefa de aprendizagem a partir das entradas e do alvo | T.05 |
| `Spec.U.01` | Selecionar uma referência de comparação (*baseline*) | — |
| `Spec.U.02` | Construir o preditor de referência | U.01 |
| `Spec.U.03` | Selecionar arquiteturas candidatas compatíveis com retropropagação | — |
| `Spec.U.04` | Definir a entrada da rede para cada grupo de features | U.03, T.07 |
| `Spec.U.05` | Construir as camadas internas da rede | U.03–04 |
| `Spec.U.06` | Construir a saída compatível com o alvo | U.05, S.09 |
| `Spec.U.07` | Inicializar os parâmetros treináveis | U.05–06 |
| `Spec.U.08` | Calcular a previsão pela propagação direta | U.04–07 |

</details>

<details>
<summary><strong>V · Treino por retropropagação</strong></summary>

| Spec | Entrega | Também requer |
| --- | --- | --- |
| `Spec.V.00` | Delimitar quais observações podem participar de um ajuste | S.10, T.05 |
| `Spec.V.01` | Definir o tratamento das entradas indisponíveis no treino | T.03 |
| `Spec.V.02` | Ajustar a transformação de escala das entradas | V.01 |
| `Spec.V.03` | Definir a seleção de features dentro do treino | V.02, T.07 |
| `Spec.V.04` | Definir a função de perda em relação ao alvo | U.06, S.09 |
| `Spec.V.05` | Calcular gradientes por retropropagação (*backpropagation*) | U.08, V.04 |
| `Spec.V.06` | Conferir os gradientes com uma referência independente | V.05 |
| `Spec.V.07` | Definir como o otimizador atualiza os parâmetros pelos gradientes | V.05 |
| `Spec.V.08` | Organizar as observações em lotes de treino | V.03 |
| `Spec.V.09` | Executar uma época de treinamento | V.07–08 |
| `Spec.V.10` | Determinar a parada do treinamento | V.09 |
| `Spec.V.11` | Verificar a reprodutibilidade do ajuste | U.07, V.06, V.10 |

</details>

## Métricas de teste

A escolha das métricas depende do alvo e da forma da previsão. O critério de seleção no treino e o critério de avaliação fora da amostra têm funções distintas.

<details>
<summary><strong>W · Seleção das métricas e critérios de comparação</strong></summary>

| Spec | Entrega | Também requer |
| --- | --- | --- |
| `Spec.W.00` | Definir a unidade de avaliação comum ao modelo e à referência | S.09, U.02, U.06 |
| `Spec.W.01` | Selecionar o critério de escolha dos candidatos na validação interna | — |
| `Spec.W.02` | Selecionar a métrica primária de teste | — |
| `Spec.W.03` | Selecionar diagnósticos por tipo de desfecho | W.02 |
| `Spec.W.04` | Selecionar a medida de calibração se a saída for probabilística | U.06 |
| `Spec.W.05` | Definir como informar quantas observações sustentam cada resultado | T.04 |
| `Spec.W.06` | Medir a diferença de desempenho em observações pareadas | W.02, W.05 |
| `Spec.W.07` | Definir como estimar a incerteza respeitando a dependência temporal | W.06 |
| `Spec.W.08` | Fixar o critério de interpretação do ganho fora da amostra | W.06–07 |

</details>

## Walk-forward analysis

Em cada rodada, o treino (*in-sample*, IS) precede o teste (*out-of-sample*, OOS). As comparações usam os mesmos eventos, cortes, alvos e rodadas, conforme os contratos dos domínios S, T, U, V, W, X e Y.

### WFA principal por eventos · ativa

A [comparação principal](docs/Apendice_Deslocamento_por_Eventos.md#5-qual-comparação-responde-à-pergunta) mede o ganho de acrescentar **tempo e atividade de cotação por ponto** a uma previsão que já considera a trajetória do Bid. Para cada ultrapassagem, compare `X + G + Z` com `X + G`.

| Grupo | Conteúdo | Uso na comparação |
| --- | --- | --- |
| `X` | SMC/ICT, Market Profile (MP) e Volume Profile (VP) | Comum aos dois modelos |
| `G` | Disponibilidade, sentido, distância relativa e eficiência das passagens | Comum aos dois modelos |
| `Z` | Tempo e número de atualizações do Bid por ponto | Apenas no modelo sob teste |

Em `T.01` e `T.07`, registre os grupos e defina as duas matrizes de entrada. Congele as previsões antes de associar os alvos (`X.10–11`). A conclusão em `Y.06` deve considerar a diferença pareada fora da amostra, sua incerteza e a estabilidade entre rodadas, conforme `W.02`, `W.05–08` e `Y.05`.

### WFA complementar com candles temporais · desativada

A comparação original do efeito de cada perfil só será executada se o pesquisador a reativar. As quatro variantes são **SMC/ICT**, **SMC/ICT + MP**, **SMC/ICT + VP** e **SMC/ICT + MP + VP**. Os candles e os perfis usados na base comum `X` continuam disponíveis na WFA principal.

### Aplicação do mapa

`Y.01` mantém a comparação com o preditor de referência. As comparações dos perfis em `Y.02–04` pertencem à WFA complementar. Enquanto ela estiver desativada, `Y.05` avalia a estabilidade do ganho de `Z` entre rodadas e `Y.06` responde à hipótese principal sem depender de resultados de `Y.02–04`.

<details>
<summary><strong>X · Execução de cada rodada da WFA</strong></summary>

| Spec | Entrega | Também requer |
| --- | --- | --- |
| `Spec.X.00` | Definir a ordem cronológica das observações elegíveis | T.05–06, W.08 |
| `Spec.X.01` | Delimitar o histórico de treino (IS) | — |
| `Spec.X.02` | Delimitar a janela de teste seguinte (OOS) | X.01 |
| `Spec.X.03` | Definir o avanço entre rodadas | X.01–02 |
| `Spec.X.04` | Excluir do ajuste alvos ainda desconhecidos na fronteira temporal | X.01–02, S.10 |
| `Spec.X.05` | Separar validação cronológica interna com o mesmo controle de fronteira | X.04, V.00 |
| `Spec.X.06` | Ajustar o pré-processamento exclusivamente no treino de cada divisão | X.05, V.01–03 |
| `Spec.X.07` | Escolher a arquitetura e os hiperparâmetros pela validação interna | X.06, U.03, V.10–11, W.01 |
| `Spec.X.08` | Ajustar a referência no histórico elegível da rodada | X.04, U.02 |
| `Spec.X.09` | Reajustar o modelo escolhido e suas transformações no histórico elegível | X.04, X.06–07, V.10 |
| `Spec.X.10` | Fixar as previsões OOS da referência e das variantes antes de revelar os desfechos | X.08–09, T.07 |
| `Spec.X.11` | Associar os desfechos observados às previsões congeladas | X.10, S.09–10 |
| `Spec.X.12` | Calcular as métricas aplicáveis à rodada | X.11, W.02–05 |

</details>

<details>
<summary><strong>Y · Comparação fora da amostra</strong></summary>

| Spec | Entrega | Também requer |
| --- | --- | --- |
| `Spec.Y.00` | Consolidar as previsões sem contar o mesmo evento duas vezes por variante | X.03, X.11–12 |
| `Spec.Y.01` | Comparar o modelo SMC/ICT com a referência nos mesmos eventos | W.06 |
| `Spec.Y.02` | Estimar o efeito de acrescentar o Market Profile ao SMC/ICT | T.07, Y.01 |
| `Spec.Y.03` | Estimar o efeito de acrescentar o Volume Profile ao SMC/ICT | T.07, Y.01 |
| `Spec.Y.04` | Comparar os dois perfis juntos com cada variante isolada | Y.02–03 |
| `Spec.Y.05` | Examinar a estabilidade das diferenças entre rodadas | Y.01–04 |
| `Spec.Y.06` | Concluir o que os testes sustentam sobre retorno e continuidade | Y.05, W.07–08 |

</details>

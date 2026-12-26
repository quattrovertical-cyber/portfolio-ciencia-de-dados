# Apêndice · Tempo e atividade por deslocamento do Bid

**Quantitative SMC · US500 da Tickmill no MT5**

*Domínio L · Hipótese principal da WFA por eventos*

> Depois que o preço ultrapassa um topo ou fundo conhecido, saber **quanto tempo e quantas atualizações de cotação foram necessários para avançar um ponto** melhora a previsão de retorno à faixa ou de continuidade?

A WFA por eventos é a investigação principal do [pipeline](../README.md#walk-forward-analysis). A unidade de previsão continua sendo a ultrapassagem de um nível conhecido. As primeiras passagens por barreiras descrevem a trajetória observada antes do corte. A WFA com candles temporais fica como investigação complementar desativada.

## 1. O que a sequência pode acrescentar

Considere nove atualizações do Bid, separadas por um segundo e contidas no mesmo bloco de TPO. Os valores da tabela são deslocamentos em pontos a partir de 5.000,00. Os dois percursos começam na mesma âncora. O corte ilustrativo exclui o instante 9 s.

| Tempo em segundos | 0 | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Percurso A | 0 | 1 | 1 | 1 | 0 | 0 | 0 | 1 | 2 |
| Percurso B | 0 | 0 | 0 | 1 | 0 | 1 | 1 | 1 | 2 |

Nos dois casos, o Bid ultrapassa pela primeira vez um topo conhecido de 5.001,50 no segundo 8. A abertura e a mínima são 5.000,00. A máxima e o fechamento são 5.002,00. As três faixas visitadas recebem, na ordem crescente de preço, **4, 4 e 1 atualizações**, **4, 4 e 1 segundos** de permanência e **um TPO cada**. Com o primeiro tick neutro, ambos têm três altas, uma baixa, cinco neutros e delta de +2.

Agora marque uma passagem sempre que o Bid se afastar ao menos um ponto da última marca. Os dois percursos passam por 0, +1, 0, +1 e +2, nessa ordem.

| Medida | Percurso A | Percurso B |
| --- | ---: | ---: |
| Instantes das marcas, incluindo a âncora, em segundos | 0, 1, 4, 7, 8 | 0, 3, 4, 5, 8 |
| Tempo das duas últimas altas, em segundos por ponto | 3 → 1 | 1 → 3 |
| Atualizações das duas últimas altas, por ponto | 3 → 1 | 1 → 3 |

**A acelera e B desacelera na aproximação ao mesmo topo.** A ordem distingue trajetórias que coincidem nas medidas agregadas acima. O exemplo termina antes do desfecho. Ele demonstra uma diferença mensurável, sem atribuir maior probabilidade de continuidade a nenhum percurso.

Neste exemplo há uma atualização por segundo, de modo que as duas medidas variam juntas. Para separá-las, imagine duas altas de um ponto em dois segundos. Se uma exigir duas atualizações após a âncora e a outra exigir oito, a velocidade será a mesma e a atividade por ponto será quatro vezes maior na segunda.

## 2. Hipótese principal e vínculo com o domínio L

A hipótese é que **a sequência de duração e atividade por ponto melhora a previsão fora da amostra**, mesmo quando o modelo já considera a estrutura SMC/ICT, os dois perfis e a geometria das passagens. Uma possibilidade é que avanços alinhados à ultrapassagem, cada vez mais rápidos e com menos atualizações por ponto, antecedam mais continuidades. A relação inversa e a ausência de ganho também são resultados possíveis.

O domínio L já prevê medir o tempo de passagem pelas faixas em `L.05` e relacionar o avanço ao delta de ticks em `L.06`. Ambas as medidas partem de um impulso identificado por `L.04`. Aqui a distância de referência é fixada antes do movimento. Contam-se todas as atualizações, inclusive as neutras, e preserva-se a ordem dos percursos. Assim, uma ultrapassagem pode ser estudada mesmo sem um impulso reconhecido por `L.04`.

No US500 da Tickmill, “esforço” significa apenas **atividade de cotação por ponto**. A contagem não mede contratos executados, liquidez disponível, agressão ou intenção institucional.

## 3. Como observar uma passagem

Sejam $b_i$ o Bid reconstruído, em pontos de índice, e $t_i$ o horário, em milissegundos. O índice $i$ respeita a ordem original de chegada, inclusive em empates. Seja $\delta>0$ uma distância em pontos. A primeira âncora $i_0$ é o primeiro Bid válido de cada trecho contínuo de cotação do dia do servidor. A próxima marca é a primeira atualização que atinge ou ultrapassa uma das duas barreiras simétricas.

$$
i_k=\min\left\{i>i_{k-1} \mid \lvert b_i-b_{i_{k-1}}\rvert\geq\delta\right\}.
$$

O Bid observado em $i_k$ vira a nova âncora. Um salto que cruza várias barreiras produz uma única passagem, sem interpolação. O cálculo usa a precisão do Bid, antes do agrupamento em faixas. A largura da faixa do perfil e a distância $\delta$ são parâmetros distintos. O exemplo de um ponto serve apenas para conferência. A configuração 6P do dólar futuro não determina a barreira do US500.

Para cada passagem concluída, use o deslocamento efetivo $d_k=\lvert b_{i_k}-b_{i_{k-1}}\rvert$ e a direção $s_k=\operatorname{sgn}(b_{i_k}-b_{i_{k-1}})$. A contagem exclui a âncora inicial e inclui a chegada, de modo que cada atualização seja contada uma única vez entre passagens consecutivas.

| Grandeza | Cálculo | Unidade |
| --- | --- | --- |
| Duração | $T_k=t_{i_k}-t_{i_{k-1}}$ | ms |
| Atividade | $N_k=i_k-i_{k-1}$ | atualizações |
| Tempo por ponto | $u_k=T_k/d_k$ | ms/ponto |
| Atividade por ponto | $a_k=N_k/d_k$ | atualizações/ponto |
| Eficiência direcional | $e_k=d_k/(H_k-L_k)$ | fração |

$H_k$ e $L_k$ são a máxima e a mínima do Bid entre as duas âncoras, ambas incluídas. O uso de $d_k$ preserva a distância efetiva nos saltos. Uma queda de $u_k$ indica aumento da velocidade média em módulo. Usar tempo por ponto evita dividir por uma duração de zero milissegundos.

### Informação disponível no corte

Para cada evento, use o corte $c$ de `S.01`. Conforme a convenção de corte exclusivo do guia, apenas marcas com $t_{i_k}<c$ entram no cálculo. Conserve, em ordem cronológica, as duas últimas passagens completas do trecho vigente. A escolha de duas permite medir uma mudança entre passagens e permanece uma proposta.

- **Medidas sob teste, $Z$.** Os pares $(u_{k-1},a_{k-1})$ e $(u_k,a_k)$, do mais antigo ao mais recente.
- **Controles, $G$.** Para cada posição, registre a disponibilidade, o sentido relativo $q s_k$, a razão $d_k/\delta$ e a eficiência $e_k$, usando o índice dessa posição. O sentido da ultrapassagem $q$ vale +1 acima de um topo e −1 abaixo de um fundo. O produto +1 indica alinhamento. Conserve também passagens contrárias.

Uma passagem ainda aberta no corte não fornece medidas a $Z$ ou $G$. Não se espera seu encerramento para prever. Com uma única passagem, preencha a posição mais recente e marque a anterior como indisponível. Sem passagens, ambas ficam indisponíveis. Preserve o evento e o tratamento de ausências definido em T e V. Uma duração observada de zero permanece zero.

A mudança de candle ou de lote preserva a âncora e o histórico. Na troca de dia, pausa de cotação ou quebra de integridade, descarte o trecho aberto e reinicie o histórico de passagens na retomada válida, conforme A. A duração mede tempo decorrido entre marcas. O limite de validade usado por B para atribuir permanência a uma faixa tem outra finalidade.

## 4. Encaixe no pipeline

| Parte do mapa | Uso proposto | O que permanece intacto |
| --- | --- | --- |
| A–F | Reutilizar a ordem, sessões, Bid e indicadores de integridade de `A.02–06`. Consultar os perfis disponíveis em `F.06`. | Grade, janelas, TPO, permanência, volume, delta e CVD. |
| J–L | Associar as passagens à ultrapassagem de `K.00` de um nível já conhecido. Situar a hipótese junto a L, após `L.06`. | Detectores, níveis e critérios de deslocamento. |
| S–T | Manter os identificadores, cortes e alvos de cada ultrapassagem. Separar $G$ e $Z$ no catálogo e nas variantes de `T.01–07`. | Nenhuma linha nova por passagem. A resposta futura do evento fica exclusivamente no alvo. |
| U–X | Aplicar o mesmo modelo, orçamento de seleção, métrica e janelas. Ajustar parâmetros apenas no treino de cada divisão. | Referência, fronteiras temporais e congelamento das previsões antes da associação aos alvos. |
| Y | Avaliar o ganho de $Z$ nos mesmos eventos e sua estabilidade entre rodadas. | A conclusão de `Y.06` independe da reativação da WFA complementar com candles. |

## 5. Qual comparação responde à pergunta

A WFA principal usa **SMC/ICT + MP + VP** como base comum $X$. Os controles $G$ descrevem a geometria e a disponibilidade das passagens. As medidas $Z$ registram tempo e atividade de cotação por ponto. A comparação pareada mantém $X$ e $G$ nos dois modelos para isolar a contribuição de $Z$.

| Comparação por eventos | Pergunta |
| --- | --- |
| **Principal da WFA** · $X+G+Z$ contra $X+G$ | Quanto a duração e a atividade acrescentam quando direção, distância, eficiência e disponibilidade já estão presentes? |
| **Diagnóstico secundário** · $X+G+Z$ contra $X$ | Qual o ganho do conjunto completo de medidas por passagem sobre a configuração com os dois perfis? |

O sinal $+$ significa acrescentar colunas. Seja $M$ a métrica de `W.02`, orientada para que valores maiores sejam melhores. Se for uma perda, use seu negativo. O contraste de interesse, calculado nas previsões pareadas fora da amostra, é

$$
\Delta=M(X+G+Z)-M(X+G).
$$

A hipótese nula é que o ganho esperado seja menor ou igual a zero. A alternativa é que seja positivo. Só considere a hipótese sustentada se o ganho atender à regra de `W.08`, definida antes do teste. Informe o número de observações, a diferença pareada e a incerteza que respeita a dependência temporal conforme `W.05–07`. Examine a estabilidade entre rodadas conforme `Y.05`. Se o ganho aparecer apenas no diagnóstico secundário, ele pode decorrer da geometria ou da disponibilidade das passagens. Se a incerteza impedir distinguir ganho de ausência de ganho, o resultado é inconclusivo.

Compare as mesmas chaves de evento e corte, alvos e rodadas. Informe a cobertura de zero, uma e duas passagens. Fixe antes do teste a distância ou o conjunto de distâncias candidatas e a regra de escolha. Havendo seleção, faça-a apenas na validação cronológica interna de cada treino. Preserve os controles correspondentes à mesma distância em cada par. Se os resultados de teste já tiverem orientado o desenho, trate a análise como exploratória até avaliá-la em dados ainda não examinados.

O ganho conjunto por si só não demonstra interação entre tempo e atividade. Para avaliar a contribuição de cada medida, retire uma por vez nos mesmos eventos.

### WFA complementar com candles temporais · desativada

A comparação original entre **SMC/ICT**, **SMC/ICT + MP**, **SMC/ICT + VP** e **SMC/ICT + MP + VP** só será executada se o pesquisador a reativar. Usar dados de candles e perfis na base comum $X$ independe dessa comparação.

A comparação entre **candles temporais**, **passagens isoladas** e **ambos** permanece como diagnóstico opcional desativado em `T.07`. Nesse diagnóstico, a entrada temporal se restringe às medidas dos candles.

## 6. Verificações antes de qualquer teste preditivo

1. **Reproduzir o exemplo.** Com $\delta=1$, os dois últimos pares $(u,a)$ são $(3000,3)$ e $(1000,1)$ em A. Em B a ordem se inverte. A eficiência das duas últimas altas é 1 nos dois percursos.
2. **Preservar o passado.** Acrescentar um Bid de 5.004,25 exatamente no segundo 9 mantém inalterado o corte de 9 s. No corte seguinte que inclua esse tick, o salto desde 5.002,00 produz uma passagem de 2,25 pontos, com uma atualização.
3. **Respeitar a sequência.** Com $\delta=1$, dois Bids consecutivos de 5.000,00 e 5.001,00 no mesmo milissegundo geram uma passagem com $T=0$ e $N=1$. Uma pausa entre eles impede a passagem.
4. **Verificar a integração.** O processamento contínuo e em lotes deve preservar marcas e contagens. A WFA principal deve produzir o contraste pareado e a conclusão de `Y.06` com a WFA complementar desativada. Uma eventual reativação da comparação complementar deve preservar as entradas e previsões do teste principal segundo os critérios de reprodutibilidade do pipeline.

## Referências e alcance

- [Pipeline do Quantitative SMC](https://github.com/quattrovertical-cyber/portfolio-ciencia-de-dados/blob/a60a80764e8b9db2f1912a6a58839cc427853cc8/projeto_quantitative_smc/README.md) · revisão consultada em 26/12/2026. O README vigente continua sendo a diretriz primária.
- [Guia de perfis do US500](https://github.com/quattrovertical-cyber/portfolio-ciencia-de-dados/blob/a60a80764e8b9db2f1912a6a58839cc427853cc8/projeto_quantitative_smc/docs/Guia_Perfis_US500_MT5.md) · §§ 1–3 e 5–6. [SMC/ICT](https://github.com/quattrovertical-cyber/portfolio-ciencia-de-dados/blob/a60a80764e8b9db2f1912a6a58839cc427853cc8/projeto_quantitative_smc/docs/SMC_ICT.md) · §§ 2–3.
- [Zhao, Hong e Linton (2024), § 2.1, equação 3](https://www.janeway.econ.cam.ac.uk/working-paper-pdfs/jiwp2423.pdf#page=9) · fundamento da amostragem por primeira passagem. O valor preditivo no US500 permanece uma hipótese deste projeto.

Este apêndice não constitui uma Spec nem altera a ordem das unidades. A escolha de parâmetros, interfaces e critérios de execução segue o processo de investigação e aprovação do README.

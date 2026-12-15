# Metodologia científica

**Política aprovada em 2026-12-15 (migração em andamento):** código, documentação e relatórios compactos por etapa/run_id permanecem versionados; todos os artefatos computacionais integrais terão base oficial local em `statistical_candles/artifacts/`. Extratores versionados em `statistical_candles/src/extract/` produzirão relatórios em `statistical_candles/reports/` (operacional inclusive falhas e retomadas, resultados e proveniência, síntese científica). Ver [AGENTS.md](AGENTS.md) e cursor. Caminhos de dados históricos neste documento referem-se à estrutura anterior; mapa de migração ainda pendente, não executar comandos históricos nem presumir disponibilidade remota. Critérios científicos inalterados.

Metodologia fundacional preservada, atualizada para o contrato preditivo vigente; comandos explicitamente históricos não autorizam execução. Estado vigente: [PROJECT_STATE.md](GOVERNANCE/PROJECT_STATE.md). Origem: README no commit c7df9020b2c0e4225cf81d89d7b48a79df5d7e70, linhas 3–63, 144–258, 341–403, 455–471. Referências numeradas remetem aos documentos do [índice](GOVERNANCE/PROJECT_INDEX.md).

## 1. Objetivo

Construir dataset com features pré-estabelecidas para modelos de estimação probabilística multihorizonte do comportamento futuro do US500: localização terminal, deslocamento assinado, amplitude total, excursões superior/inferior e eficiência direcional em 5/15/30/60/240 barras M1, inclusive redes neurais com backpropagation. O contrato vigente em [PREDICTIVE_PIPELINE.md §0.15](PREDICTIVE_PIPELINE.md) substitui a regressão escalar anterior. A investigação estatística multiescala é exploratória, destinada a avaliar a pertinência da tentativa de modelagem. A exploração de similaridade entre escalas foi instrumental e está encerrada. O desenvolvimento e validação preditiva concentram-se em M1; aplicação no terminal de trading é externa ao escopo. Finalidade corrigida por determinação do pesquisador em 2026-12-13; ver [revisão estratégica](GOVERNANCE/STRATEGIC_REDIRECTION.md). A formulação anterior está preservada no histórico Git.

**Princípio metodológico:** preservar as observações originais M1 e construir janelas multiescala diretamente sobre elas, evitando perda de informação causada por agregações intermediárias.

---

## 2. Dados utilizados

Base histórica inicial (preservada para reprodução):

| Item | Informação |
|---|---|
| Ativo | US500 |
| Origem | MetaTrader 5 |
| Temporalidade original | M1 |
| Registros | 100.000 |
| Período | 02/09/2026 a 11/12/2026 |
| Volume real | Sem dados relevantes |
| Volume utilizado | Tick volume |
| Formato processado | Parquet |

Arquivo original: `statistical_candles/data/raw/US500_M1.csv`

Arquivo processado: `statistical_candles/data/processed/m1.parquet`

Os dados apresentam intervalos sem negociação. As janelas não atravessam essas descontinuidades.

Base ampliada aceita operacionalmente: 2.800.304 M1 (2019-01-02 a 2026-12-11), sobreposição exata 100.000/100.000 com legado; 2.758.655 janelas móveis M15×58, 50 features inalteradas, 96 meses, 190 janelas afetadas por 478 momentos indefinidos esperados, zero anomalias inesperadas, 2.758.465 janelas com X finito (99,9931%). Identidades, relatórios e limites em PREDICTIVE_PIPELINE.md §§3.2.3–3.2.6; aceite por relato local, hash hidratado e inventário Git, sem reprodução independente. A base ampliada usa somente janelas M15 retrospectivas, não candles agregados. Processamento mensal por fim da janela, halo de 14 barras e índices globais; serial ZSTD3/65536, checkpoints e consolidação verificada.

---

## 3. Metodologia multiescala

A engenharia de entrada possui cinco escalas retrospectivas:

| Escala | Observações M1 por janela |
|---|---:|
| M5 | 5 |
| M15 | 15 |
| M30 | 30 |
| M60 | 60 |
| M120 | 120 |

A configuração preditiva inicial utiliza apenas as 50 features da janela retrospectiva M15; os horizontes futuros são 5/15/30/60/240 barras e não as escalas de entrada desta tabela. As janelas são móveis e avançam uma observação M1 por vez. Portanto, existe sobreposição entre janelas consecutivas.

Cada janela possui um índice que identifica sua posição exata na série M1 original. Os índices são construídos somente dentro de segmentos contínuos de dados.

Campos do índice:
- `window_id`
- `scale`
- `segment_id`
- `window_start`
- `window_end`
- `start_index`
- `end_index`
- `observations`

**Elegibilidade preditiva:** Regra aprovada em 2026-12-14: preservar integralmente M1 e features brutas; $E_X(i)=1$ se e somente se as 50 features da janela i forem finitas. Nos modelos que exigem finitude, $E_X=0$ implica inelegibilidade para ajuste e previsão (abstenção explícita), sem imputação, sem exclusão de barras ou renumeração de índices/segmentos. Combinar com máscaras individuais de disponibilidade do alvo e suporte/purga por horizonte; reportar candidatos antes da máscara, exclusões por motivo e interseções, elegíveis e previsões únicas, cobertura antes/depois da máscara e por horizonte; mesmas amostras para comparação entre modelos. Não presumir que 190 janelas correspondam a 190 perdas supervisionadas. Não inferir ausência aleatória; concentração temporal observada. Nenhum alvo OOS ou treino autorizado por esta decisão.

**Dependência estatística:** janelas sobrepostas não são observações independentes. Essa dependência deverá ser considerada em análises inferenciais, testes e validações futuras.

---

## 5. Scripts e características

Todos os links apontam para os arquivos do repositório.

### 5.1 Ingestão

- [load_data.py](statistical_candles/src/ingestion/load_data.py)

Importa os dados M1, normaliza os campos, valida os registros e gera o arquivo Parquet processado.

### 5.2 Construção das janelas e índices

- [multiscale_windows.py](statistical_candles/src/features/multiscale_windows.py)
- [build_window_index.py](statistical_candles/src/features/build_window_index.py)
- [validate_windows.py](testes_e_validacoes/statistical_candles/src/dataset/validate_windows.py)
- [validate_window_index.py](testes_e_validacoes/statistical_candles/src/dataset/validate_window_index.py)

Gera as janelas multiescala e seus índices sobre a série M1 original. As validações verificam quantidades, continuidade temporal, dimensões e integridade dos índices.

### 5.3 Distribuição

- [compute_distribution.py](statistical_candles/src/features/compute_distribution.py)
- [validate_distribution.py](testes_e_validacoes/statistical_candles/src/dataset/validate_distribution.py)

Calcula estatísticas dos preços de fechamento e das variações sucessivas:
- Média e mediana.
- Desvio-padrão.
- Mínimo e máximo.
- Quantis.
- Assimetria.
- Excesso de curtose.

Saída: `statistical_candles/data/features/distribution/`

Cada arquivo possui 30 colunas. As estimativas de assimetria e curtose do M5 são instáveis devido ao pequeno número de observações por janela.

### 5.4 Amplitude

- [compute_amplitude.py](statistical_candles/src/features/compute_amplitude.py)
- [validate_amplitude.py](testes_e_validacoes/statistical_candles/src/dataset/validate_amplitude.py)

Calcula características geométricas das janelas a partir de OHLC M1:
- Amplitude total.
- Amplitude positiva e negativa em relação à abertura.
- Corpo assinado e absoluto.
- Posição do fechamento na amplitude.
- Proporção do corpo.
- Sombras superior e inferior.

Saída: `statistical_candles/data/features/amplitude/`

Cada arquivo possui 14 colunas.

### 5.5 Trajetória

- [compute_trajectory.py](statistical_candles/src/features/compute_trajectory.py)
- [validate_trajectory.py](testes_e_validacoes/statistical_candles/src/dataset/validate_trajectory.py)

Reconstrói o caminho do preço a partir dos fechamentos M1:
- Deslocamento líquido.
- Distância percorrida.
- Eficiência direcional.
- Quantidade de movimentos positivos, negativos e nulos.
- Alternâncias.
- Maior movimento positivo e negativo.
- Maior sequência positiva e negativa.

Saída: `statistical_candles/data/features/trajectory/`

Cada arquivo possui 16 colunas.

### 5.6 Dinâmica

- [compute_dynamics.py](statistical_candles/src/features/compute_dynamics.py)
- [validate_dynamics.py](testes_e_validacoes/statistical_candles/src/dataset/validate_dynamics.py)

Investiga mudanças nos deslocamentos e na intensidade dos movimentos, utilizando exclusivamente os fechamentos M1.

Para os fechamentos ($P_i$), define-se o deslocamento:

$$
\Delta P_i = P_{i+1} - P_i
$$

E a segunda diferença:

$$
a_i = \Delta P_{i+1} - \Delta P_i
$$

A segunda diferença representa a mudança entre deslocamentos consecutivos. É denominada aceleração discreta, mas não deve ser interpretada automaticamente como aceleração física.

**Seis métricas calculadas:**

| Métrica | Definição |
|---|---|
| `mean_abs_acceleration` | Média dos módulos das segundas diferenças |
| `std_acceleration` | Desvio-padrão amostral das segundas diferenças |
| `max_acceleration` | Maior segunda diferença, preservando o sinal |
| `min_acceleration` | Menor segunda diferença, preservando o sinal |
| `intensity_change` | Intensidade média da segunda metade menos a da primeira |
| `std_abs_delta` | Desvio-padrão amostral dos módulos dos deslocamentos |

A intensidade é definida como ($I_i = \lvert\Delta P_i\rvert$). A divisão entre as metades utiliza o índice inteiro `mid = len(deltas) // 2`; quando o número de deslocamentos é ímpar, a segunda metade contém uma observação a mais.

O desvio-padrão utiliza `ddof=1`. A mudança de intensidade é uma diferença absoluta entre metades, não uma razão, evitando divisão por zero.

Saída: `statistical_candles/data/features/dynamics/`

Cada arquivo possui 11 colunas: cinco metadados e seis métricas.

**Limitação amostral:** M5 possui apenas quatro deslocamentos e três segundas diferenças por janela. Suas métricas de dispersão e extremos são calculáveis, mas têm baixa estabilidade amostral.

---

## 7. Premissas metodológicas

**Validação preditiva obrigatória:** Walk-Forward Analysis (WFA) sobre toda a extensão temporal elegível, após aquecimento inicial, com reestimativa causal por fold, purga de suportes cruzados e métricas OOS. Definição dos novos alvos e regras em [PREDICTIVE_PIPELINE.md §§0,3](PREDICTIVE_PIPELINE.md#3-walk-forward-analysis--optimization-wfawfo--validador-principal-obrigatório). Referência oficial: [Korotky, 2017](https://www.mql5.com/en/articles/3279); modos rolling, anchored e cluster, parâmetros D/W/S/k e cadeia de relatório IS/OOS. Geometria e suporte §3 aceitos; receita revisada §0.16 aprovada; benchmark e integração causal sintética aceitos; núcleo produtivo e campanha pendentes; não utilizar resultados OOS para ajustar retrospectivamente a receita.

1. Os dados M1 originais são a referência de todas as escalas.
2. Não são utilizadas agregações intermediárias para calcular as características.
3. As amplitudes e deslocamentos são expressos em pontos absolutos do ativo.
4. Retornos percentuais não são utilizados como medida central.
5. Trajetória e Dinâmica são reconstruídas a partir dos fechamentos M1.
6. Amplitude utiliza OHLC M1.
7. Janelas não atravessam lacunas de dados.
8. Janelas sobrepostas geram dependência entre observações.
9. Resultados descritivos não constituem prova de fractalidade.
10. O experimento escalar e PRED-04R são históricos (§§0.12–0.14). O contrato §0.16 possui alvos integrais 2758655×65, leitor causal validado por fixture/metadados, referências PASS 60/60 e FanMLP 50→16→110 PASS 11/11 exclusivamente sintético. Perda CE/pinball igualmente ponderada por tarefa e horizonte, máscaras individuais, escalas IS e máximo cumulativo A/U/V em pontos físicos. Benchmark e integração de emissão/congelamento/associação OOS aceitos no escopo sintético; adaptação produtiva precede WFA integral. Não confundir teste funcional e generalização de mercado.

---

## 8. Ambiente de execução

O projeto utiliza Python e `uv` para gerenciamento do ambiente.

Dependências declaradas em `statistical_candles/pyproject.toml`:
- NumPy
- Pandas
- PyArrow
- SciPy
- Scikit-learn
- Matplotlib

### Ambiente histórico de SC-013

Na raiz do repositório portfolio-ciencia-de-dados, utilizar o workspace uv principal (.venv), Windows 11 AMD64, CPython 3.13.18, NumPy 2.5.5, pandas 3.1.2 e PyArrow 26.0.1, conforme CP-032 revisado e §14.12.16 do [relatório](testes_e_validacoes/EXPERIMENTS/INDEPENDENT_REPRODUCTION.md). O lock congelado tem SHA256 1cd5064383180178e680d2fee0eca32587a18b842c42f1749534082199f7c9e6. A sincronização integral instala as dependências já declaradas dos membros, inclusive threadpoolctl 3.8.0, sem alterar o lock. Não adicionar dependências nem executar ML nesta fase.

```powershell
uv sync --locked --all-packages
uv pip check
uv lock --check
(Get-FileHash uv.lock -Algorithm SHA256).Hash
```

Para a fase preditiva, consultar [PREDICTIVE_PIPELINE.md](PREDICTIVE_PIPELINE.md) e o cursor. O gate G0 pertence exclusivamente à reprodução histórica SC-013.

A forma vigente para executar um script autorizado é `uv run --locked --all-packages python projeto_statistical_candles/statistical_candles/src/predictive/<script>.py`, a partir da raiz do repositório, substituindo o nome pelo executor indicado no cursor. Não repetir etapas aceitas nem executar treinamento antes da autorização no cursor. Consultar AGENTS.md para barras de progresso e limites computacionais.

### Comandos históricos das etapas fundacionais

Os exemplos abaixo são históricos, válidos na estrutura anterior ao arquivamento (snapshot b897204801d259d3d16cac4473513c81dd5d4b9a), não instruções de execução corrente. Os validadores foram movidos para testes_e_validacoes/.

```powershell
uv run python src/ingestion/load_data.py
uv run python src/features/multiscale_windows.py
uv run python src/features/build_window_index.py

uv run python src/features/compute_distribution.py
uv run python src/dataset/validate_distribution.py

uv run python src/features/compute_amplitude.py
uv run python src/dataset/validate_amplitude.py

uv run python src/features/compute_trajectory.py
uv run python src/dataset/validate_trajectory.py

uv run python src/features/compute_dynamics.py
uv run python src/dataset/validate_dynamics.py

uv run python src/analysis/build_multiscale_dataset.py
uv run python src/analysis/validate_multiscale_dataset.py

uv run python src/analysis/compute_multiscale_descriptive.py
uv run python src/analysis/analyze_multiscale_scaling.py
uv run python src/analysis/test_shuffle_null_model.py
uv run python src/analysis/test_conditional_shuffle_null_models.py
uv run python src/analysis/test_block_shuffle_null_model.py
uv run python src/analysis/audit_block_boundary_contamination.py
```

As etapas já concluídas não precisam ser executadas novamente, salvo alteração nos dados ou na metodologia. A integração e sua auditoria podem ser repetidas sem recalcular as quatro classes de características.

---

## 10. Direção geral do projeto

A base multiescala de características é instrumento para treinamento preditivo. A investigação exploratória antecedente buscou caracterizar:
- Semelhanças e diferenças estatísticas entre escalas.
- Estruturas recorrentes de movimento.
- Relações entre amplitude, trajetória e dinâmica.
- Mudanças de regime.
- Comportamentos direcionais e não direcionais.
- Possíveis propriedades de escala e estruturas fractais.

A investigação deverá avançar de forma incremental, com validação e documentação proporcionais à decisão preditiva seguinte. O roteiro §§0.5,0.11 é histórico; aceite funcional e treino real anteriores preservados; novo contrato §0.15 e WFA conforme cursor.

**Nenhuma hipótese deverá ser considerada comprovada apenas por semelhança visual ou proximidade entre médias.**


---

## 11. Modelagem probabilística e validação causal

Contrato científico revisado e aprovado em 2026-12-14: estimação probabilística multihorizonte do comportamento futuro do US500: localização terminal, deslocamento assinado, amplitude total, excursões superior/inferior e eficiência direcional. Duas famílias de bandas em gráficos separados e empilhados; especificação operacional §0.16 aprovada e validada funcionalmente em fixtures; sem ajuste de mercado do novo contrato. Preservar evidências anteriores e engenharia M1/M15. Ver PREDICTIVE_PIPELINE.md §0.15. A descrição histórica abaixo registra a receita anterior; para a receita vigente prevalecem §0.16 e a síntese ao final desta seção.

Para cada fechamento i e horizonte h, direção = sign(close[i+h]−close[i]); amplitude = max(high[i+1:i+h+1])−min(low[i+1:i+h+1]) em pontos. Entrada M15 retrospectiva, suporte [i−14,i+h] contínuo. Disponibilidade nominal MT5: abertura +1 minuto, timezone não inferido. Uma linha por candidato e máscara independente por h, sem imputar futuro. Dataset 98978×84 aceito; manifesto e hashes em PREDICTIVE_PIPELINE.md §0.7.

Modelo candidato MLP 50→16→30: softmax por h, três quantis ordenados cumulativos softplus, amplitude normalizada por mediana de treino com piso 1; CE e pinball ponderadas por horizonte. Configuração inicial tanh, sigmoid disponível, SGD, Xavier, 100 épocas, taxa .01, batch 128, seed 20261213. Treino somente em suportes completos [0,8000), diagnóstico [8000,10000), sem ajustar no diagnóstico. Não recalcular features, não balancear classes artificialmente. Referências frequência Laplace/logística e quantis empíricos/Ridge residual. Detalhes e métricas em §0.5.

WFA/WFO separado da aprendizagem: reestimar parâmetros e transformações somente em IS, seleção temporal interna, congelar para forward; purga por h, exposição histórica mapeada em §3.2.8 (índice 10000 apenas legado), orçamento e receita prévios, resultados únicos por configuração/h/modelo, relatório por fold, sequência e cluster. Comparar log loss/Brier e calibração de direção, MAE/pinball e cobertura/largura de quantis; consistência, eficiência, completude e cobertura por horizonte. Não interpretar intervalos nominais como garantia ou marginais como probabilidade de lucro. Não escolher W/S ou limiar retrospectivamente em OOS e chamá-lo confirmação independente. Sem trading no escopo.

Persistência direcional é hipótese interpretativa do pesquisador: organização temporal passada pode informar direção/amplitude futuras. Equilíbrio marginal não prova independência, nem causalidade algorítmica. Os alvos anteriores não mensuravam persistência diretamente; §0.15 aprova eficiência direcional como dimensão futura, sem equivalência com duração contínua; receita §0.16 aprovada, sem validação preditiva real. Evidências e limites em §0.11.


Restrição aprovada PRED-05.1 (§3.2.1): rolling fixo mensal/semanal; anchored cíclico até três meses com reinício; grade de 12 células reservada para investigação posterior; CPU padrão/GPU opcional selecionável e sujeita a validação. Fonte ampliada e features M15 aceitas operacionalmente, base histórica preservada; ver §§3.2.4–3.2.7. Hipóteses de acumulação e estabilidade abertas. A cadência de informação relevante e o trimestre do PIB são motivação econômica, não memória comprovada ou garantia de divulgação em cada janela. Protocolo aprovado §3: calendário civil, OOS semanal comum, reinício antes de exceder três meses, reestimação integral sem warm start, receita fixa, log loss e pinball primárias; calendário e suporte aceitos.

### Receita vigente e validação operacional (2026-12-15)

Entrada: 50 features de 15 M1 consecutivas, sem agregação em candle; finitude integral de X, sem imputação. Alvos §0.16: D=C(i+h)-C(i), A=max(high futuro)-min(low futuro), U=max(0,max(high futuro)-C(i)), V=max(0,C(i)-min(low futuro)), percurso P=sum(abs(diff(close))) e E=abs(D)/P para P>0, E=0 e zero_path=true se P=0. Direção sign(D); futuro contínuo, suporte [i−14,i+h], disponibilidade abertura da barra final +1 min; máscaras independentes. Tabela 2.758.655×65 separada de X, incluindo alvos matematicamente válidos mesmo com X não finito.

FanMLP 50→16→110 (2686 parâmetros), cinco cabeças de 22 saídas: softmax baixa/neutro/alta, D Q05/10/25/50/75/90/95, A/E Q10/50/90, U/V Q50/80/90. Tanh, Xavier, SGD .01, batch 128, 100 épocas, seed 20261213 reiniciada por fold. Escalas X somente IS; D/A/U/V escala própria max(mediana absoluta,1 ponto) nos elegíveis IS, E sem escala. CE e média pinball ponderadas igualmente por tarefa/h, máscara antes da perda; A/U/V máximo cumulativo entre h em unidades físicas, D/E livres. Frequências Laplace/logística L2 e quantis empíricos/Ridge com quantis de resíduos IS, mesmas coortes e níveis. Sem calibração adicional, busca, early stopping ou warm start na campanha inicial.

Avaliação: emitir em todas as origens retrospectivamente elegíveis; congelar por hash antes de associar alvos OOS. Log loss e média pinball primárias, skill contra ambas referências com denominador positivo; suporte, Brier, acurácia, recall, matriz, calibração, MAE/RMSE/viés, pinball por quantil, frequências estrita/inclusiva e empates, intervalos e excursões com cobertura simultânea empírica, coerência sinal/quantil e cruzada/inter-horizonte, estratos zero_path. Agregar por amostra e comparar modalidades em origens comuns; não somar perdas de unidades diferentes nem usar IC iid. Bandas de localização e excursão distintas. Diagnósticos complementares e adaptação produtiva ainda pendentes; §0.16 é fonte normativa.

Operação: seis workers, uma thread BLAS por processo; checkpoints Parquet por fold, coordenador único, staging por tentativa e consolidação streaming. Testes sintéticos aceitos: referências 60/60, rede 11/11, integração 8/8, orquestração 6/6, retomada externa 2/4/0. Pré-flight de 820 folds aceito por metadados; previsão de parede 8,48 h, não CPU agregada medida. Limite candidato 24 h CPU agregadas/4 GiB RSS por processo e disco integral precisam de resolução antes da autorização de mercado. Não confundir execução funcional com evidência preditiva. Retomada externa foi controlada; não prova tolerância a corte de energia. Comando vigente exclusivamente no cursor.

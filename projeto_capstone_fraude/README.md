# Detecção de fraude em compras online

![Status](https://shields.io/badge/Status-Em%20Implementa%C3%A7%C3%A3o-yellow?style=for-the-badge)
![Python](https://shields.io/badge/Python-3776AB?style=for-the-badge&logo=python&logoColor=white)
![Pandas](https://shields.io/badge/Pandas-150458?style=for-the-badge&logo=pandas&logoColor=white)
![uv](https://shields.io/badge/uv-DE5FE9?style=for-the-badge&logo=astral&logoColor=white)

> [!IMPORTANT]
> **Status do Projeto:** Em implementação (ETL e EDA concluídos; geração de imagens e relatórios em andamento).
> 
> | Etapa | Escopo | Status |
> | :--- | :--- | :--- |
> | **1. Integração e Limpeza** | Carga de fontes (`xlsx`, `csv`, `json`), deduplicação (150k registros) e Parquets | ✅ Concluído |
> | **2. Análise Exploratória** | Distribuições univariadas e bivariadas (valor, horário, documentos e scores) | ✅ Concluído |
> | **3. Imagens e Relatórios** | Exportação dos gráficos finais (`images/`) e consolidação dos relatórios de resultados | 🔄 Em andamento |
> | **4. Modelagem Preditiva** | Treinamento de classificador e comparação com `score_fraude_modelo` | ⏳ Planejado |

Capstone de Ciência de Dados para explorar compras online, comparar operações fraudulentas e legítimas e identificar padrões associados à ocorrência de fraude.

## Contexto e objetivo

Fraudes em compras online produzem perdas financeiras, custos operacionais e decisões equivocadas quando transações legítimas são tratadas como suspeitas. Este projeto organiza uma base transacional, documenta seu tratamento e realiza análises exploratórias univariadas e bivariadas.

O objetivo desta etapa é responder, de forma descritiva:

- como as fraudes se distribuem por valor e horário;
- quais diferenças aparecem entre operações fraudulentas e legítimas;
- se a entrega de documentos está associada à fraude;
- como os scores disponíveis se relacionam com a variável `fraude`;
- quais análises devem orientar uma futura modelagem preditiva.

Este projeto ainda não treina um classificador. As conclusões abaixo são exploratórias e não devem ser interpretadas como prova causal.

## Dados

Os arquivos brutos estão em `data/raw/`:

- `compras_marco.xlsx`;
- `compras_abril.csv`;
- `documentos.json`.

O notebook 001 integra as fontes em uma base inicial com **150.250 registros e 21 colunas**. Após a remoção de **250 registros duplicados**, a base de trabalho passa a conter **150.000 compras**. Nessa base, há **7.500 fraudes**, equivalentes a **5%** das operações.

As bases finais são separadas por finalidade:

| Base | Conteúdo |
|---|---|
| `002.4.1_dados_compras.parquet` | identificador, produto, categoria, valor, data/hora, dia da semana, país, entrega de documentos e fraude |
| `002.4.2_fraudes_scores.parquet` | identificador, dez scores, score do modelo atual e fraude |

Os dados intermediários e as estatísticas estão persistidos em `data/processed/`. Os notebooks não dependem de resultados não persistidos entre etapas.

## Pipeline do projeto

```text
data/raw/
  ├── compras_marco.xlsx
  ├── compras_abril.csv
  └── documentos.json
          │
          ▼
001_carregamento_de_dados.ipynb
          │
          ▼
002.1_remocao_de_duplicidades.ipynb
          │
          ▼
002.2_tratamento_de_valores_ausentes.ipynb
          │
          ▼
002.3_transformacao_dos_dados.ipynb
          │
          ▼
002.4_separacao_das_bases.ipynb
       ┌──┴──┐
       ▼     ▼
     003     004
 univariada bivariada
```

O índice detalhado de dependências, entradas e saídas está em [`INDICE_GERAL_PROJETO_TEMP.md`](INDICE_GERAL_PROJETO_TEMP.md).

## Etapas

### 1. Carregamento e integração

`001_carregamento_de_dados.ipynb` lê os três arquivos brutos, inspeciona os esquemas, padroniza nomes, concatena as compras e relaciona as operações aos documentos pela chave `id_compra`. Também verifica datas, valores ausentes e persiste a base integrada.

### 2. Limpeza e preparação

| Notebook | Função |
|---|---|
| `002.1_remocao_de_duplicidades.ipynb` | converte a data, identifica e remove registros duplicados; reduz 150.250 para 150.000 linhas |
| `002.2_tratamento_de_valores_ausentes.ipynb` | diagnostica e trata ausências em país, entrega de documentos e scores |
| `002.3_transformacao_dos_dados.ipynb` | padroniza indicadores de documentos, agrupa países e cria `dia_semana` e `hora_compra` |
| `002.4_separacao_das_bases.ipynb` | separa a base de compras da base de scores e valida as duas saídas |

### 3. Análise univariada

| Notebook | Pergunta principal |
|---|---|
| `003.1_analise-univ_fraudes_por_valor.ipynb` | em quais faixas de valor as fraudes se concentram em quantidade e valor financeiro? |
| `003.2_analise-univ_fraudes_por_horario.ipynb` | como as fraudes se distribuem entre os períodos do dia? |
| `003.3_analise-univ_distribuicoes_numericas.ipynb` | qual é a escala, assimetria, dispersão e presença de extremos nas variáveis numéricas? |
| `003.4_analise-univ_distribuicoes_categoricas.ipynb` | como se distribuem fraude, país agrupado e demais categorias? |

### 4. Análise bivariada

| Notebook | Pergunta principal |
|---|---|
| `004.1_analise-biv_estatisticas_basicas.ipynb` | como média, soma, quantidade, mínimo e máximo diferem entre fraude e não fraude? |
| `004.2_analise-biv_taxas_fraudes_hora_dia.ipynb` | quais combinações de dia e hora apresentam maior taxa relativa de fraude? |
| `004.3_analise-biv_media_fraudes_hora_dia.ipynb` | como comparar taxa percentual, volume de fraudes e volume total de operações? |
| `004.4_analise-biv_entrega_documentos.ipynb` | a entrega dos documentos apresenta comportamento diferente entre as classes? |
| `004.5_analise-biv_correlacao_scores.ipynb` | quais scores têm maior associação linear com a variável de fraude? |

## Resultados observados

Os resultados abaixo foram obtidos dos Parquets persistidos em `data/processed/`.

### Valor das compras

As fraudes totalizam **R$ 547.271,12**. A faixa de **R$ 0 a menos de R$ 500** concentra **7.345 fraudes**, ou **97,93%** da quantidade de fraudes, e representa **73,64%** do valor financeiro fraudulento. Isso indica que a quantidade de fraudes está fortemente concentrada em compras de menor valor, embora faixas superiores tenham participação financeira proporcionalmente maior.

### Diferença financeira entre as classes

| Classe | Operações | Média da compra | Valor total |
|---|---:|---:|---:|
| Não fraude | 142.500 | R$ 41,97 | R$ 5.981.199,00 |
| Fraude | 7.500 | R$ 72,97 | R$ 547.271,12 |

As fraudes apresentam média de valor maior, mas existe sobreposição entre as distribuições. Portanto, o valor da compra sozinho não separa perfeitamente as classes.

### Horário

Na tabela consolidada por dia e hora, a maior taxa observada foi de **27,42%**, na **sexta-feira às 3h**, com 17 fraudes em 62 operações. Esse resultado deve ser interpretado com o volume de operações em conjunto: taxas altas em células com poucos registros podem ser instáveis.

### Entrega de documentos

As proporções médias persistidas por classe são:

| Classe | Documento 1 | Documento 2 | Documento 3 |
|---|---:|---:|---:|
| Não fraude | 91,38% | 15,82% | 56,64% |
| Fraude | 68,53% | 20,72% | 32,28% |

O padrão sugere diferenças relevantes na entrega dos documentos entre as classes, especialmente para os documentos 1 e 3. A análise é associativa, não causal.

### Scores

O notebook 004.5 persiste a matriz de correlação dos dez scores, do `score_fraude_modelo` e da variável `fraude`. A matriz deve ser consultada junto com as demais análises: correlação linear isolada não mede interações, não prova causalidade e não substitui validação preditiva.

## Visualizações

Os notebooks produzem análises tabulares e visuais. Para finalizar a apresentação no GitHub, inserir aqui os gráficos finais exportados para `images/`.

**[PENDENTE: inserir gráfico da distribuição de fraudes por faixa de valor.]**

**[PENDENTE: inserir gráfico da taxa de fraude por dia da semana e hora.]**

**[PENDENTE: inserir gráfico comparando a entrega de documentos entre fraude e não fraude.]**

**[PENDENTE: inserir gráfico de valores das compras por classe de fraude.]**

**[PENDENTE: inserir heatmap ou gráfico da correlação dos scores.]**

Os caminhos devem ser relativos à raiz do projeto, por exemplo:

```markdown
![Taxa de fraude por dia e hora](images/nome-do-grafico.png)
```

## Estrutura do projeto

```text
projeto_capstone_fraude/
├── data/
│   ├── raw/              # fontes originais
│   └── processed/        # Parquets intermediários, bases finais e estatísticas
├── dados_facul/          # materiais didáticos e dados fornecidos para o capstone
├── images/               # gráficos destinados à apresentação
├── notebooks/            # pipeline executável, na ordem das etapas
├── src/                  # pacote Python do projeto
├── specs/                # especificações do trabalho
├── INDICE_GERAL_PROJETO_TEMP.md
├── pyproject.toml
└── uv.lock
```

**[PENDENTE: substituir `INDICE_GERAL_PROJETO_TEMP.md` por um nome definitivo quando a organização do projeto for encerrada.]**

## Como executar

Pré-requisito: Python compatível com o projeto e [`uv`](https://docs.astral.sh/uv/).

Na raiz do projeto:

```bash
uv sync
```

Depois, abra os notebooks e execute-os nesta ordem:

1. `001_carregamento_de_dados.ipynb`;
2. `002.1_remocao_de_duplicidades.ipynb`;
3. `002.2_tratamento_de_valores_ausentes.ipynb`;
4. `002.3_transformacao_dos_dados.ipynb`;
5. `002.4_separacao_das_bases.ipynb`;
6. notebooks `003.1` a `003.4`;
7. notebooks `004.1` a `004.5`.

As etapas 003 e 004 dependem das bases separadas em 002.4 e podem ser executadas em qualquer ordem entre si.

## Próximos passos

- [ ] Exportar os gráficos finais para `images/` e substituir os marcadores deste README.
- [ ] Renomear o índice temporário para um nome definitivo.
- [ ] Revisar as conclusões com os gráficos finais e intervalos ou contagens de suporte.
- [ ] Definir uma etapa de modelagem preditiva, com separação adequada entre treino e avaliação.
- [ ] Comparar um classificador com o `score_fraude_modelo` usando métricas apropriadas para classe desbalanceada.

## Tecnologias

Python, Pandas, NumPy, PyArrow, Matplotlib, Seaborn, Jupyter Notebook e `uv`.

## Autor

Matheus — [GitHub](https://github.com/quattrovertical-cyber)

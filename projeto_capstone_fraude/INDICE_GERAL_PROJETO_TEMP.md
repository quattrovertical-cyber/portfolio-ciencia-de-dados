# Índice geral do projeto

Este documento apresenta a estrutura real do pipeline de análise de fraude, suas dependências e os produtos persistidos por cada notebook.

## Organização

- `001`: carregamento e integração das fontes brutas.
- `002.1` a `002.4`: limpeza, tratamento, transformação e separação das bases.
- `003.1` a `003.4`: análises univariadas.
- `004.1` a `004.5`: análises bivariadas.

Todos os notebooks possuem resumo, índice de células, entradas, saídas e persistência explícita.

## Fluxo de dependências

```text
data/raw/
├── compras_marco.xlsx
├── compras_abril.csv
└── documentos.json
        ↓
001_carregamento_de_dados
        ↓
002.1_remocao_de_duplicidades
        ↓
002.2_tratamento_de_valores_ausentes
        ↓
002.3_transformacao_dos_dados
        ↓
002.4_separacao_das_bases
        ├── 002.4.1_dados_compras.parquet
        └── 002.4.2_fraudes_scores.parquet
```

## Etapa 001 — carregamento e integração

| Notebook | Entrada | Saída |
|---|---|---|
| `001_carregamento_de_dados.ipynb` | `data/raw/compras_marco.xlsx`, `data/raw/compras_abril.csv`, `data/raw/documentos.json` | `data/processed/001_carregamento_de_dados.parquet` |

## Etapa 002 — preparação das bases

| Notebook | Entrada | Saída |
|---|---|---|
| `002.1_remocao_de_duplicidades.ipynb` | `001_carregamento_de_dados.parquet` | `002.1_remocao_de_duplicidades.parquet` |
| `002.2_tratamento_de_valores_ausentes.ipynb` | `002.1_remocao_de_duplicidades.parquet` | `002.2_tratamento_de_valores_ausentes.parquet` |
| `002.3_transformacao_dos_dados.ipynb` | `002.2_tratamento_de_valores_ausentes.parquet` | `002.3_transformacao_dos_dados.parquet` |
| `002.4_separacao_das_bases.ipynb` | `002.3_transformacao_dos_dados.parquet` | `002.4.1_dados_compras.parquet` e `002.4.2_fraudes_scores.parquet` |

## Etapa 003 — análise univariada

Todos os notebooks desta etapa dependem das bases produzidas em `002.4`.

| Notebook | Base principal | Saída |
|---|---|---|
| `003.1_analise-univ_fraudes_por_valor.ipynb` | `002.4.1_dados_compras.parquet` | `003.1_analise-univ_fraudes_por_valor.parquet` |
| `003.2_analise-univ_fraudes_por_horario.ipynb` | `002.4.1_dados_compras.parquet` | `003.2_analise-univ_fraudes_por_horario.parquet` |
| `003.3_analise-univ_distribuicoes_numericas.ipynb` | compras e scores | `003.3_analise-univ_distribuicoes_numericas.parquet` |
| `003.4_analise-univ_distribuicoes_categoricas.ipynb` | `002.4.1_dados_compras.parquet` | `003.4_analise-univ_distribuicoes_categoricas.parquet` |

## Etapa 004 — análise bivariada

Todos os notebooks desta etapa dependem das bases produzidas em `002.4`.

| Notebook | Análise | Saída |
|---|---|---|
| `004.1_analise-biv_estatisticas_basicas.ipynb` | estatísticas básicas por classe de fraude | `004.1_analise-biv_estatisticas_basicas.parquet` |
| `004.2_analise-biv_taxas_fraudes_hora_dia.ipynb` | taxas de fraude por hora e dia | `004.2_analise-biv_taxas_fraudes_hora_dia.parquet` |
| `004.3_analise-biv_media_fraudes_hora_dia.ipynb` | média de fraudes por hora e dia | `004.3_analise-biv_media_fraudes_hora_dia.parquet` |
| `004.4_analise-biv_entrega_documentos.ipynb` | fraude e entrega de documentos | `004.4_analise-biv_entrega_documentos.parquet` |
| `004.5_analise-biv_correlacao_scores.ipynb` | correlação entre scores e fraude | `004.5_analise-biv_correlacao_scores.parquet` |

## Ordem recomendada de execução

`001` → `002.1` → `002.2` → `002.3` → `002.4` → `003` e `004` em qualquer ordem entre si.

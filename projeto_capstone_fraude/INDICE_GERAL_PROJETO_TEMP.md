# Índice geral do projeto

Documento temporário para validar a organização do pipeline e servir de base ao README.

## Convenções

- `001`, `002`, `003`: etapas principais.
- `002.1`, `002.2`: subetapas.
- `003.1_analise-univ_...`: notebooks da análise univariada.
- Cada notebook declara entrada e saída(s) na primeira célula.
- Cada etapa gera Parquet próprio e não sobrescreve saídas anteriores.

## Hierarquia de dependências

```text
data/raw/
├── compras_marco.xlsx
├── compras_abril.csv
└── documentos.json
        │
        ▼
001_carregamento_de_dados.ipynb
        └── data/processed/001_carregamento_de_dados.parquet
                │
                ▼
002.1_remocao_de_duplicidades.ipynb
        └── data/processed/002.1_remocao_de_duplicidades.parquet
                │
                ▼
002.2_tratamento_de_valores_ausentes.ipynb
        └── data/processed/002.2_tratamento_de_valores_ausentes.parquet
                │
                ▼
002.3_transformacao_dos_dados.ipynb
        └── data/processed/002.3_transformacao_dos_dados.parquet
                │
                ▼
002.4_separacao_das_bases.ipynb
        ├── data/processed/002.4.1_dados_compras.parquet
        └── data/processed/002.4.2_fraudes_scores.parquet
```

## Etapa 001 — Carregamento

Notebook: `notebooks/001_carregamento_de_dados.ipynb`

Entradas: `data/raw/compras_marco.xlsx`, `data/raw/compras_abril.csv`, `data/raw/documentos.json`

Saída: `data/processed/001_carregamento_de_dados.parquet`

## Etapa 002 — Limpeza e preparação

| Notebook | Entrada | Saída |
|---|---|---|
| `002.1_remocao_de_duplicidades.ipynb` | `001_carregamento_de_dados.parquet` | `002.1_remocao_de_duplicidades.parquet` |
| `002.2_tratamento_de_valores_ausentes.ipynb` | `002.1_remocao_de_duplicidades.parquet` | `002.2_tratamento_de_valores_ausentes.parquet` |
| `002.3_transformacao_dos_dados.ipynb` | `002.2_tratamento_de_valores_ausentes.parquet` | `002.3_transformacao_dos_dados.parquet` |
| `002.4_separacao_das_bases.ipynb` | `002.3_transformacao_dos_dados.parquet` | `002.4.1_dados_compras.parquet` e `002.4.2_fraudes_scores.parquet` |

## Etapa 003 — Análise univariada

### Dependências da base de compras

```text
002.4.1_dados_compras.parquet
        ├── 003.1_analise-univ_fraudes_por_valor
        ├── 003.2_analise-univ_fraudes_por_horario
        └── 003.4_analise-univ_distribuicoes_categoricas
```

### Dependência da base de scores

```text
002.4.2_fraudes_scores.parquet
        └── 003.3_analise-univ_distribuicoes_numericas
```

### Saídas previstas

```text
003.1_analise-univ_fraudes_por_valor.parquet
003.2_analise-univ_fraudes_por_horario.parquet
003.3_analise-univ_distribuicoes_numericas.parquet
003.4_analise-univ_distribuicoes_categoricas.parquet
```

## Pipeline resumido

```text
Raw
└── 001_carregamento_de_dados
    └── 002.1_remocao_de_duplicidades
    └── 002.2_tratamento_de_valores_ausentes
    └── 002.3_transformacao_dos_dados
    └── 002.4_separacao_das_bases
        ├── 002.4.1_dados_compras
        │   ├── 003.1_analise-univ_fraudes_por_valor
        │   ├── 003.2_analise-univ_fraudes_por_horario
        │   └── 003.4_analise-univ_distribuicoes_categoricas
        └── 002.4.2_fraudes_scores
            └── 003.3_analise-univ_distribuicoes_numericas
```

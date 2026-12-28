# Regras temporárias para notebooks

## 1. Nomenclatura dos arquivos

- A etapa principal usa três dígitos: `001`, `002`, `003`.
- Subetapas usam pontos: `002.1`, `002.2`, `002.3`.
- O nome deve ser descritivo e usar underscore:
  - `001_carregamento_de_dados.ipynb`
  - `002.1_remocao_de_duplicidades.ipynb`
  - `002.2_tratamento_de_valores_ausentes.ipynb`
- Cada subetapa gera seu próprio Parquet; nunca sobrescrever a saída de outra subetapa.

## 2. Numeração das células

- A primeira célula é sempre `<etapa>.0_resumo_e_indice`.
- Células principais seguem `<etapa>.<numero>_<descricao>`.
- Subcélulas seguem `<etapa>.<numero>.<subnumero>_<descricao>`.
- A numeração da célula deve corresponder ao índice da primeira célula.
- Não criar células excessivamente pequenas nem agrupar operações de naturezas diferentes.

Exemplo:

```python
# 002.1.3.1_verificacao_de_duplicidades
```

## 3. Primeira célula

A primeira célula é Markdown e deve seguir este formato visual:

```html
---

<!-- 002.1.0_resumo_e_indice -->

<div style="font-size: 14px;">

<h3 style="font-size: 16px;"><strong>Resumo</strong></h3>
<p>Descrição objetiva da finalidade do notebook.</p>

<h3 style="font-size: 16px;"><strong>Índice</strong></h3>
<ul>
  <li><strong>002.1.1</strong> — Descrição da etapa</li>
  <li><strong>002.1.2</strong> — Descrição da etapa</li>
</ul>

<p><strong>Entrada:</strong> <code>data/processed/entrada.parquet</code></p>
<p><strong>Saída:</strong> <code>data/processed/saida.parquet</code></p>

</div>

---
```

Regras da primeira célula:

- Não usar uma seção ou título chamado `Dependências`.
- Não usar uma seção separada chamada `Saídas`.
- `Entrada` e `Saída` ficam depois do índice, em parágrafos próprios.
- Para mais de uma saída, usar `Saídas` no segundo parágrafo.
- O resumo deve explicar o que o notebook faz, não apenas repetir o nome do arquivo.
- O índice deve listar todas as células relevantes, inclusive a persistência final.

## 4. Importação da etapa anterior

- A leitura deve usar o Parquet produzido imediatamente antes:

```python
df = pd.read_parquet("../data/processed/etapa_anterior.parquet")
```

- Não voltar a ler CSV quando já existir Parquet correspondente.
- Cada notebook deve ser executável de forma independente após sua dependência estar disponível.

## 5. Persistência final

- A última célula deve ter título numerado e explícito.
- A saída deve ser Parquet, nunca CSV.
- Usar caminho próprio e não sobrescrever saídas anteriores.
- Registrar sucesso ou falha com `try/except`.

Modelo para uma saída:

```python
# 002.1.4_persistencia_do_dataframe

caminho_saida = "../data/processed/002.1_remocao_de_duplicidades.parquet"

try:
    df.to_parquet(caminho_saida, index=False)
    print(f"Gravação concluída com sucesso: {caminho_saida}")
except Exception as erro:
    print(f"Falha ao gravar o Parquet em {caminho_saida}: {erro}")
    raise
```

Modelo para duas saídas:

```python
# 002.4.5_persistencia_das_bases

try:
    dados_compras.to_parquet(caminho_compras, index=False)
    print(f"Gravação concluída com sucesso: {caminho_compras}")
except Exception as erro:
    print(f"Falha ao gravar o Parquet em {caminho_compras}: {erro}")
    raise

try:
    fraudes_scores.to_parquet(caminho_scores, index=False)
    print(f"Gravação concluída com sucesso: {caminho_scores}")
except Exception as erro:
    print(f"Falha ao gravar o Parquet em {caminho_scores}: {erro}")
    raise
```

## 6. Checklist antes de entregar

- [ ] Nome do arquivo segue a etapa e a subetapa.
- [ ] Primeira célula contém resumo, índice, entrada e saída.
- [ ] Títulos das células usam a mesma numeração do índice.
- [ ] Dependência aponta para o Parquet imediatamente anterior.
- [ ] Última célula possui título de persistência.
- [ ] Persistência usa `to_parquet` com caminho próprio.
- [ ] Persistência possui `try/except` e `raise`.
- [ ] Nenhuma saída anterior é sobrescrita.

## 7. Auditoria obrigatória do índice

O índice deve ser construído a partir dos títulos existentes nas células do arquivo. Nunca criar itens do índice apenas com base na intenção da etapa.

Para cada notebook, conferir:

1. Extrair todos os títulos `# <numero>_<descricao>` das células de código.
2. Extrair todos os números `<strong><numero></strong>` da primeira célula.
3. Comparar as duas listas na mesma ordem.
4. Se houver qualquer diferença, corrigir o índice ou o título da célula antes de entregar.

Exemplo de correspondência obrigatória:

```text
Índice: 002.3.1, 002.3.2, 002.3.2.1, 002.3.4
Células: 002.3.1, 002.3.2, 002.3.2.1, 002.3.4
Resultado: válido
```

Não é válido:

```text
Índice: 002.3.1, 002.3.2, 002.3.3, 002.3.4
Células: 002.3.1, 002.3.2, 002.3.2.1, 002.3.4
```

Também é obrigatório verificar:

- o caminho de entrada declarado na primeira célula é o mesmo usado no código;
- o caminho de saída declarado na primeira célula é o mesmo usado na persistência;
- cada saída declarada aparece em um `to_parquet()` da última célula;
- a última célula possui o título de persistência correspondente ao índice;
- não há fragmentos antigos de HTML depois do `</ul>` principal;
- não há títulos antigos ou duplicados nas células;
- todos os notebooks continuam sendo JSON válidos e o código das células compila.

Esta auditoria deve ser executada arquivo por arquivo antes de qualquer entrega ou criação da próxima etapa.

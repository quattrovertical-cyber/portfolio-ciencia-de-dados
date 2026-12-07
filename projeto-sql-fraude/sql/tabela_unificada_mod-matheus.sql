/* =====================================================================
   ANÁLISE DE FRAUDE EM TRANSAÇÕES — construção da tabela de modelagem
   Base: abt_fraude (150.000 linhas × 20 colunas), grão = 1 transação
   Dialeto: BigQuery (GoogleSQL / Standard SQL)
   ===================================================================== */

-- Ajuste o projeto e o dataset conforme o seu ambiente do BigQuery.
-- Todas as tabelas fonte (transacoes, scores_*, dim_*) devem estar no
-- mesmo dataset que a abt_fraude criada abaixo.

/* ---------------------------------------------------------------------
    0. CONSTRUÇÃO DA TABELA DE MODELAGEM (abt_fraude)
       Une as 4 tabelas no grão de transação e remove registros de teste.
       As dimensões (dim_paises, dim_categorias) não entram aqui — são usadas
       apenas para enriquecer a análise.
   --------------------------------------------------------------------- */
CREATE OR REPLACE TABLE `unipdsaula-513520.capstoneDeFraude.abt_fraude` AS(
    SELECT
        t.entrega_doc_1, t.entrega_doc_2, t.entrega_doc_3, t.data_compra, t.valor_compra, t.pais, t.produto, t.categoria_produto,
        sm.score_8, sm.score_fraude_modelo, sm.fraude, sc.score_1,
        sc.score_2, sc.score_4, sc.score_5, sc.score_7,
        sf.score_3, sf.score_6, sf.score_9, sf.score_10
    FROM `unipdsaula-513520.capstoneDeFraude.transacoes` t
        INNER JOIN `unipdsaula-513520.capstoneDeFraude.scores_comportamentais` sc
            USING(id_transacao) -- ON t.id_transacao = sc.id_transacao
        INNER JOIN `unipdsaula-513520.capstoneDeFraude.scores_financeiros` sf
            USING(id_transacao) -- ON t.id_transacao = sf.id_transacao
        INNER JOIN `unipdsaula-513520.capstoneDeFraude.scores_modelo` sm
            USING(id_transacao) -- ON t.id_transacao = sm.id_transacao
    WHERE t.is_teste = 0 -- impede o vazamento de registro de smoke test para o dataset
    )
;

-- Conferências de aceite
SELECT COUNT(*) AS linhas
FROM `unipdsaula-513520.capstoneDeFraude.abt_fraude`
; -- deve retornar 150000
SELECT ROUND(AVG(fraude) * 100, 2) AS tx_media_fraude_pct
FROM `unipdsaula-513520.capstoneDeFraude.abt_fraude`
; -- deve retornar 5.0
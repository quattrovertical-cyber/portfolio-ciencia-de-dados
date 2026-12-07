/* =====================================================================
   ANÁLISE DE FRAUDE EM TRANSAÇÕES — queries analíticas
   Base: abt_fraude (150.000 linhas × 20 colunas), grão = 1 transação
   Dialeto: BigQuery (GoogleSQL / Standard SQL)
   Notas de portabilidade ao final do arquivo.
   ===================================================================== */

/* ---------------------------------------------------------------------
    1. PANORAMA — tamanho do problema
       antes de recortar por segmento, precisamos da linha de base:
       quao grande e o problema, em numero e em dinheiro?
       total de transações, nº de fraudes, taxa (%) e valor financeiro exposto.
       AVG(fraude) funciona como taxa porque fraude é 0/1.
  ---------------------------------------------------------------------- */
SELECT
    COUNT(*) AS ttl_transacoes, -- quantidade de transações na base
    SUM(fraude) AS ttl_fraudes, -- quantidade de fraudes na base
    ROUND((AVG(fraude) * 100), 2) AS tx_media_fraude_pct, -- taxa de fraude em %
    ROUND(SUM(CASE WHEN fraude = 1 THEN valor_compra ELSE 0 END), 2) AS valor_exposto_fraude, -- valor total exposto a fraude
    ROUND(AVG(CASE WHEN fraude = 1 THEN valor_compra END), 2) AS ticket_medio_fraude, -- ticket médio das transações fraudulentas
    ROUND(AVG(valor_compra), 2) AS ticket_medio_geral -- ticket médio geral
FROM `unipdsaula-513520.capstoneDeFraude.abt_fraude`
; -- Resultado: 150000 | 7500 | 5.000% | R$547.271,12 | R$72,97 | R$43,52

            /* -----------------------------------------------------
               INSIGHT:
               - 5% obtido e a regua que embasara a estrategia de risco,
                 sera o benchmark a ser comparado com os segmentos de risco
                 testados no capstone.
               - ticket_medio_fraude = 72.9$; ticket_medio_geral = 43.5$;
                 uma possivel indicacao de que as fraudes ocorrem nas 
                 transacoes de maior valor quando comparado a media geral.
                 (obs: analisar com parcimonia, pois, nao houve tratamento
                 de outliers, e a media pode ser distorcida por valores
                 muito altos, que nao sao representativos do comportamento
                 geral da populacao).
               ----------------------------------------------------- */ 

/* ---------------------------------------------------------------------
    2. FRAUDE POR PAÍS (JOIN com dimensão + piso por volume de transações)
       primeiro recorte natural: o risco é o mesmo em todos os países?
       ou há algum país que se destaca?
       o HAVING descarta praças pequenas demais para uma taxa confiável.
   --------------------------------------------------------------------- */
SELECT
    p.nome_pais,
    p.regiao,
    COUNT(*) AS ttl_transacoes,
    ROUND((AVG(fraude) * 100), 2) AS tx_media_fraude_pct,
FROM `unipdsaula-513520.capstoneDeFraude.abt_fraude` f
    INNER JOIN `unipdsaula-513520.capstoneDeFraude.dim_paises` p
        ON f.pais = p.sigla_pais
GROUP BY p.nome_pais, p.regiao
HAVING COUNT(*) >= 1000 -- linha de corte para um volume mínimo de 1000 transações
order BY tx_media_fraude_pct DESC
; -- BR 5,52% (111.628) | AR 3,69% (31.964) | US 3,08% (2.273) | UY 0,98% (2.967)

            /* -----------------------------------------------------
               INSIGHT:
               taxa_fraude_pct / Brasil = 5.25%;
               ja esta acima da taxa media geral de 5% obtida no panorama,
               alem de ter um volume de transacoes de 111628 (muito maior
               se comparado ao segundo pais - Argentina = 31964).
               O Brasil domina a taxa geral por volume de transacoes e 
               fraudes, faz sentido, portanto, calibrar as acoes para 
               focar no Brasil, ao inves de tratar todos os paises com
               o mesmo peso.
               ----------------------------------------------------- */ 

-- Versão sem a dimensão (apenas com a sigla), caso dim_paises não esteja disponível:
SELECT
    pais,
    COUNT(*) AS ttl_transacoes,
    ROUND((AVG(fraude) * 100), 2) AS tx_media_fraude_pct,
FROM `unipdsaula-513520.capstoneDeFraude.abt_fraude`
GROUP BY pais
HAVING COUNT(*) >= 1000
ORDER BY tx_media_fraude_pct DESC
;

/* ---------------------------------------------------------------------
    3. RISCO CADASTRADO vs REALIDADE (JOIN com dim_categorias)
       Confronta o nivel_risco_categoria pré-cadastrado com a taxa observada.
       A empresa classificou as categorias de risco como baixo/medio/alto.
       Antes de confiar nessa etiqueta para tomar decisao, e preciso testar
       se ela bate com as FRAUDES OBSERVADAS (reais).
   --------------------------------------------------------------------- */
SELECT
    c.nivel_risco_categoria,
    COUNT(*) AS ttl_transacoes,
    ROUND((AVG(f.fraude) * 100), 2) AS tx_media_fraude_pct
FROM `unipdsaula-513520.capstoneDeFraude.abt_fraude` f
    INNER JOIN `unipdsaula-513520.capstoneDeFraude.dim_categorias` c
        ON f.categoria_produto = c.id_categoria
GROUP BY c.nivel_risco_categoria
ORDER BY tx_media_fraude_pct DESC
;
            /* -----------------------------------------------------
               INSIGHT:
               medio = 5.21%; alto = 5.06%; baixo = 4,74%
               não é recomendável utilizar essa etiqueta como variavel
               para calibracao ou composicao de features de um modelo
               de ML, pois não separa bem o risco real de fraude, as
               taxas circulam todas em torno da media, e a classificacao
               "medio" tem a maior taxa de fraude, contrariando a 
               expectativa, em que "alto" deveria agrupar o maior numero
               de transacoes fraudulentas.
               ----------------------------------------------------- */ 

/* ---------------------------------------------------------------------
    4. FRAUDE POR FAIXA DE VALOR (CASE WHEN)
       Transformar o valor continuo em faixas comparaveis.
   --------------------------------------------------------------------- */
SELECT
    CASE
        WHEN valor_compra < 100 THEN '1) ate 100'
        WHEN valor_compra < 500 THEN '2) 100-500'
        ELSE '3) 500+'
    END AS faixa_valor,
    COUNT(*) AS ttl_transacoes,
    ROUND((AVG(f.fraude) * 100), 2) AS tx_media_fraude_pct
FROM `unipdsaula-513520.capstoneDeFraude.abt_fraude` f
GROUP BY faixa_valor
ORDER BY faixa_valor ASC
;
            /* -----------------------------------------------------
               INSIGHT:
               Ha uma discrepancia grande entre os volumes de 
               trançaões das as faixas de valor,
               o que sugere a necessidade de identificar em que
               faixas realmente se concentra o volume financeiro.
               ----------------------------------------------------- */ 

WITH base AS (
    SELECT
        CASE
            WHEN valor_compra < 100 THEN '1) ate 100'
            WHEN valor_compra < 500 THEN '2) 100-500'
            WHEN valor_compra >= 500 THEN '3) 500+'
            ELSE '4) NULL'
        END AS faixa_valor,
    fraude,
    valor_compra
    FROM `unipdsaula-513520.capstoneDeFraude.abt_fraude`
)
SELECT
    faixa_valor,
    COUNT(*) AS ttl_transacoes,
    SUM(fraude) AS fraudes,
    ROUND(SAFE_DIVIDE(
        SUM(fraude),
        COUNT(*)) * 100, 2)
        AS tx_media_fraude_pct, -- ou ROUND((AVG(fraude) * 100), 2) AS taxa_fraude_pct
    ROUND(SAFE_DIVIDE(
        SUM(fraude),
        SUM(SUM(fraude)) OVER()) * 100, 2)
        AS pct_dos_casos, -- percentual das fraudes totais nesta faixa (valor da faixa, em relação ao total da tabela)
    ROUND(SUM(CASE WHEN fraude = 1 THEN valor_compra ELSE 0 END), 2) AS valor_exposto, -- caso o registro seja fraude, então somará o valor da compra
    ROUND(SAFE_DIVIDE(
        SUM(CASE WHEN fraude = 1 THEN valor_compra ELSE 0 END),
        SUM(SUM(CASE WHEN fraude = 1 THEN valor_compra ELSE 0 END)) OVER()) * 100, 2)
        AS pct_do_valor_exposto, -- percentual do valor exposto a fraude do grupo especifico em relacao a base toda
    ROUND(SAFE_DIVIDE(
        SUM(CASE WHEN fraude = 1 THEN valor_compra ELSE 0 END),
        SUM(fraude)), 2)
        AS tx_perda_media_por_fraude
FROM base
GROUP BY faixa_valor 
ORDER BY faixa_valor ASC
;
            /* -----------------------------------------------------
               INSIGHT:
               - taxa_fraude_pct: responde qual e a faixa que apresenta
                 o maior risco de fraude (a probabilidade na faixa 3 eCe 
                 3 vezes maior do que na faixa 1);
               - fraudes e pct_dos_casos: apontam para a faixa que possui
                 a maior quantidade de fraudes (faixa 1 = 6313 = 84,17%);
               - valor_exposto e pct_do_valor_exposto: respondem em que
                 faixa está concentra a perda financeira mais significante,
                 a faixa 2 concentra 42,6% das perdas;.
               - tx_perda_media_por_fraude: indica qual é a faixa que tem
                 o maior impacto individual por fraude;

               RESUMO:
               - fraudes frequentes de baixo impacto na faixa 1;
               - fraudes raras de altissimo impacto financeiro na faixa 3;
               - fraudes frequentes e de grande volume de perda financeira
                 total na faixa 2;

               RECOMENDACOES:
               - priorizar a faixa 2 para prevencao a perdas financeiras;
               - aplicar regras mais rigidas para bloqueios na faixa 3,
                 a faixa 3 e estrategica, pois dada a quantidade de
                 operacoes, a friccao nao causaria grande taxa de
                 insatisfacao.
               ----------------------------------------------------- */

/* ---------------------------------------------------------------------
    5. O SCORE DO MODELO SEPARA FRAUDE? (NTILE - funcao de janela)
       Dividir as bases em 10 faixas iguais por score e medir a taxa
       de cada uma. Espera-se que a taxa cresça de forma consistente
       com o decil de 1 a 10.
   --------------------------------------------------------------------- */

-- 1o passo da CTE, agrupar fraudes por decil
WITH faixas as (
    SELECT
        fraude,
        NTILE(10) OVER(ORDER BY score_fraude_modelo) AS decil
    FROM `unipdsaula-513520.capstoneDeFraude.abt_fraude`
)
SELECT
    decil,
    COUNT(*) AS ttl_transacoes,
    SUM(fraude) AS fraudes,
    ROUND((AVG(fraude) * 100), 2) AS tx_media_fraude_pct
FROM faixas
GROUP BY decil
ORDER BY decil ASC
; -- 1:2,77  2:4,59  3:3,33  4:0,31  5:0,62  6:1,27  7:2,05  8:5,10  9:8,63  10:21,33
  -- Leitura: separa bem só no topo (decil 10 ~= 4x a base); o meio nao e monotonico.

            /* -----------------------------------------------------
               INSIGHT:
               Os scores são originalmente progressivos, entao deveriam
               apresentar uma taxa de fraude crescente do decil 1 ao 10,
               o que vemos sao discrepancias com decis baixos apresentando
               taxas mais altas que decis altos.
               
               RECOMENDACOES:
               Recalibrar o modelo, pois, nao esta apontando bem o
               risco de fraude.
               ----------------------------------------------------- */ 

/* ---------------------------------------------------------------------
    6. CURVA DE CAPTURA ACUMULADA
       Ordenando a fila do maior score para o menor, quanto da fraude total
       e capturada ao revisar os X% de maior risco?
   --------------------------------------------------------------------- */
WITH faixas AS (
    SELECT
        fraude,
        NTILE(10) OVER (ORDER BY score_fraude_modelo DESC) AS decil_desc
    FROM `unipdsaula-513520.capstoneDeFraude.abt_fraude`
    ),
    por_decil AS (
        SELECT decil_desc, SUM(fraude) AS fraudes
        FROM faixas
        GROUP BY decil_desc
)
SELECT
    decil_desc AS decil_top,
    10 * decil_desc AS pct_fila_revisada,
    SUM(fraudes) OVER (ORDER BY decil_desc) AS fraudes_acumuladas,
    ROUND(SAFE_DIVIDE(
        SUM(fraudes) OVER (ORDER BY decil_desc),
        SUM(fraudes) OVER ()
        ) * 100, 1) 
        AS pct_fraude_capturada
    FROM por_decil
ORDER BY decil_desc;
-- 10% da fila -> 42,7% da fraude | 20% -> 59,9% | 30% -> 70,1% | 50% -> 76,8% | 100% -> 100%

            /* -----------------------------------------------------
               INSIGHT:
               ???
               ----------------------------------------------------- */

/* ---------------------------------------------------------------------
    7. BÔNUS — FRAUDE POR MÊS  (série temporal)
       No BigQuery, DATE_TRUNC recebe a data primeiro e o intervalo como
       palavra-chave (MONTH), diferente do PostgreSQL.
   --------------------------------------------------------------------- */
SELECT
    DATE_TRUNC(data_compra, MONTH) AS mes,
    COUNT(*) AS ttl_transacoes,
    ROUND(AVG(fraude) * 100, 2) AS tx_media_fraude_pct
FROM `unipdsaula-513520.capstoneDeFraude.abt_fraude`
GROUP BY mes
ORDER BY mes
; -- 2020-03: 5,04% (76.961) | 2020-04: 4,96% (73.039) — sem sazonalidade nos 2 meses.

            /* -----------------------------------------------------
               INSIGHT:
               ???
               ----------------------------------------------------- */

/* =====================================================================
   NOTAS DE PORTABILIDADE (partindo deste dialeto BigQuery)
   - Tabelas totalmente qualificadas em BigQuery: `projeto.dataset.tabela`
     entre crases (obrigatório quando o projeto tem hífen).
   - NTILE, ROUND, AVG, SUM, CASE, JOIN e GROUP BY funcionam igual nos
     principais bancos (PostgreSQL, MySQL 8+, SQL Server, Snowflake).
   - Ao adaptar para outros dialetos, o principal ajuste é DATE_TRUNC:
       * PostgreSQL:  DATE_TRUNC('month', data_compra)::date
       * MySQL:       DATE_FORMAT(data_compra, '%Y-%m-01')
       * SQLite:      strftime('%Y-%m', data_compra)
       * SQL Server:  DATEFROMPARTS(YEAR(data_compra), MONTH(data_compra), 1)
   ===================================================================== */

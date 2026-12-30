-- Views analiticas de BI — Vértice Varejo & Fluxo (SQLite 3.x)

DROP VIEW IF EXISTS vw_resumo_mensal;
DROP VIEW IF EXISTS vw_fluxo_caixa_mensal;
DROP VIEW IF EXISTS vw_desempenho_canais;
DROP VIEW IF EXISTS vw_desempenho_produtos;
DROP VIEW IF EXISTS vw_desempenho_canal_mensal;
DROP VIEW IF EXISTS vw_desempenho_canal_produto;

CREATE VIEW vw_resumo_mensal AS
WITH base_mensal AS (
    SELECT
        c.mes,
        c.mes_nome,
        COUNT(v.venda_id) AS pedidos,
        SUM(v.quantidade) AS unidades,
        ROUND(SUM(v.receita_bruta_brl), 2) AS receita_brl,
        ROUND(SUM(v.quantidade * v.custo_unitario_brl), 2) AS cmv_brl,
        ROUND(SUM(v.frete_motoboy_brl), 2) AS frete_motoboy_brl,
        ROUND(SUM(v.lucro_operacional_brl), 2) AS lucro_operacional_brl
    FROM fato_vendas v
    JOIN dim_calendario c ON c.data_iso = v.data_iso
    GROUP BY c.mes, c.mes_nome
)
SELECT
    mes,
    mes_nome,
    pedidos,
    unidades,
    receita_brl,
    cmv_brl,
    frete_motoboy_brl,
    lucro_operacional_brl,
    ROUND((lucro_operacional_brl / receita_brl) * 100.0, 1) AS margem_operacional_pct
FROM base_mensal
ORDER BY mes;

CREATE VIEW vw_fluxo_caixa_mensal AS
WITH caixa_mensal AS (
    SELECT
        c.mes,
        c.mes_nome,
        ROUND(SUM(CASE WHEN f.tipo = 'Entrada' THEN f.valor_brl ELSE 0.0 END), 2) AS entradas_brl,
        ROUND(SUM(CASE WHEN f.tipo = 'Saída' THEN f.valor_brl ELSE 0.0 END), 2) AS saidas_brl
    FROM fato_despesas_caixa f
    JOIN dim_calendario c ON c.data_iso = f.data_iso
    GROUP BY c.mes, c.mes_nome
)
SELECT
    mes,
    mes_nome,
    entradas_brl,
    saidas_brl,
    ROUND(entradas_brl - saidas_brl, 2) AS saldo_mensal_brl,
    ROUND(SUM(entradas_brl - saidas_brl) OVER (ORDER BY mes), 2) AS saldo_acumulado_brl
FROM caixa_mensal
ORDER BY mes;

CREATE VIEW vw_desempenho_canais AS
WITH canal_agg AS (
    SELECT
        ca.canal_id,
        ca.codigo,
        ca.nome,
        ca.taxa_comissao_pct,
        COUNT(v.venda_id) AS pedidos,
        SUM(v.quantidade) AS unidades,
        ROUND(SUM(v.receita_bruta_brl), 2) AS receita_brl,
        ROUND(SUM(v.quantidade * v.custo_unitario_brl), 2) AS cmv_brl,
        ROUND(SUM(v.frete_motoboy_brl), 2) AS frete_motoboy_brl,
        ROUND(SUM(v.lucro_operacional_brl), 2) AS lucro_operacional_brl
    FROM fato_vendas v
    JOIN dim_canais ca ON ca.canal_id = v.canal_id
    GROUP BY ca.canal_id, ca.codigo, ca.nome, ca.taxa_comissao_pct
)
SELECT
    canal_id,
    codigo,
    nome,
    taxa_comissao_pct,
    pedidos,
    unidades,
    receita_brl,
    cmv_brl,
    frete_motoboy_brl,
    lucro_operacional_brl,
    ROUND(receita_brl / pedidos, 2) AS ticket_medio_brl,
    ROUND((lucro_operacional_brl / receita_brl) * 100.0, 1) AS margem_operacional_pct
FROM canal_agg
ORDER BY receita_brl DESC;

CREATE VIEW vw_desempenho_produtos AS
WITH prod_agg AS (
    SELECT
        p.produto_id,
        p.sku,
        p.nome,
        p.categoria,
        p.custo_unitario_brl,
        p.preco_venda_brl,
        p.estoque_atual,
        p.estoque_minimo,
        p.lead_time_dias,
        COALESCE(SUM(v.quantidade), 0) AS unidades_vendidas,
        ROUND(COALESCE(SUM(v.receita_bruta_brl), 0.0), 2) AS receita_brl,
        ROUND(COALESCE(SUM(v.quantidade * v.custo_unitario_brl), 0.0), 2) AS cmv_brl,
        ROUND(COALESCE(SUM(v.frete_motoboy_brl), 0.0), 2) AS frete_motoboy_brl,
        ROUND(COALESCE(SUM(v.lucro_operacional_brl), 0.0), 2) AS lucro_operacional_brl
    FROM dim_produtos p
    LEFT JOIN fato_vendas v ON v.produto_id = p.produto_id
    GROUP BY
        p.produto_id, p.sku, p.nome, p.categoria,
        p.custo_unitario_brl, p.preco_venda_brl,
        p.estoque_atual, p.estoque_minimo, p.lead_time_dias
)
SELECT
    produto_id,
    sku,
    nome,
    categoria,
    custo_unitario_brl,
    preco_venda_brl,
    estoque_atual,
    estoque_minimo,
    lead_time_dias,
    unidades_vendidas,
    receita_brl,
    cmv_brl,
    frete_motoboy_brl,
    lucro_operacional_brl,
    ROUND(unidades_vendidas / 365.0, 2) AS giro_diario_medio,
    RANK() OVER (ORDER BY receita_brl DESC, sku ASC) AS rank_receita
FROM prod_agg
ORDER BY rank_receita;

CREATE VIEW vw_desempenho_canal_mensal AS
SELECT
    ca.codigo AS canal_codigo,
    ca.nome AS canal_nome,
    c.mes,
    c.mes_nome,
    COUNT(v.venda_id) AS pedidos,
    SUM(v.quantidade) AS unidades,
    ROUND(SUM(v.receita_bruta_brl), 2) AS receita_brl,
    ROUND(SUM(v.quantidade * v.custo_unitario_brl), 2) AS cmv_brl,
    ROUND(SUM(v.frete_motoboy_brl), 2) AS frete_motoboy_brl,
    ROUND(SUM(v.lucro_operacional_brl), 2) AS lucro_operacional_brl
FROM fato_vendas v
JOIN dim_canais ca ON ca.canal_id = v.canal_id
JOIN dim_calendario c ON c.data_iso = v.data_iso
GROUP BY ca.codigo, ca.nome, c.mes, c.mes_nome
ORDER BY ca.codigo, c.mes;

CREATE VIEW vw_desempenho_canal_produto AS
SELECT
    ca.codigo AS canal_codigo,
    p.produto_id,
    p.sku,
    p.nome,
    p.categoria,
    p.estoque_atual,
    p.lead_time_dias,
    SUM(v.quantidade) AS unidades_vendidas,
    ROUND(SUM(v.receita_bruta_brl), 2) AS receita_brl,
    ROUND(SUM(v.lucro_operacional_brl), 2) AS lucro_operacional_brl
FROM fato_vendas v
JOIN dim_canais ca ON ca.canal_id = v.canal_id
JOIN dim_produtos p ON p.produto_id = v.produto_id
GROUP BY
    ca.codigo, p.produto_id, p.sku, p.nome, p.categoria, p.estoque_atual, p.lead_time_dias
ORDER BY ca.codigo, receita_brl DESC;

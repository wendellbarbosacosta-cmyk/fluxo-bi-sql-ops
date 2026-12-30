PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS dim_produtos (
    produto_id INTEGER PRIMARY KEY,
    sku TEXT NOT NULL UNIQUE,
    nome TEXT NOT NULL,
    categoria TEXT NOT NULL,
    custo_unitario_brl REAL NOT NULL CHECK (custo_unitario_brl > 0),
    preco_venda_brl REAL NOT NULL CHECK (preco_venda_brl > custo_unitario_brl),
    estoque_atual INTEGER NOT NULL CHECK (estoque_atual >= 0),
    estoque_minimo INTEGER NOT NULL CHECK (estoque_minimo >= 0),
    lead_time_dias INTEGER NOT NULL CHECK (lead_time_dias >= 1)
);

CREATE TABLE IF NOT EXISTS dim_canais (
    canal_id INTEGER PRIMARY KEY,
    codigo TEXT NOT NULL UNIQUE,
    nome TEXT NOT NULL,
    taxa_comissao_pct REAL NOT NULL CHECK (taxa_comissao_pct >= 0 AND taxa_comissao_pct <= 40)
);

CREATE TABLE IF NOT EXISTS dim_calendario (
    data_iso TEXT PRIMARY KEY,
    ano INTEGER NOT NULL CHECK (ano = 2026),
    mes INTEGER NOT NULL CHECK (mes BETWEEN 1 AND 12),
    mes_nome TEXT NOT NULL,
    trimestre INTEGER NOT NULL CHECK (trimestre BETWEEN 1 AND 4),
    dia_semana TEXT NOT NULL,
    eh_fim_de_semana INTEGER NOT NULL CHECK (eh_fim_de_semana IN (0, 1))
);

CREATE TABLE IF NOT EXISTS fato_vendas (
    venda_id INTEGER PRIMARY KEY AUTOINCREMENT,
    data_iso TEXT NOT NULL,
    produto_id INTEGER NOT NULL,
    canal_id INTEGER NOT NULL,
    quantidade INTEGER NOT NULL CHECK (quantidade > 0),
    preco_unitario_brl REAL NOT NULL CHECK (preco_unitario_brl > 0),
    custo_unitario_brl REAL NOT NULL CHECK (custo_unitario_brl > 0),
    frete_motoboy_brl REAL NOT NULL CHECK (frete_motoboy_brl >= 0),
    forma_pagamento TEXT NOT NULL CHECK (forma_pagamento IN ('Pix', 'Crédito', 'Débito', 'Dinheiro')),
    receita_bruta_brl REAL NOT NULL CHECK (receita_bruta_brl > 0),
    lucro_operacional_brl REAL NOT NULL,
    FOREIGN KEY (data_iso) REFERENCES dim_calendario(data_iso),
    FOREIGN KEY (produto_id) REFERENCES dim_produtos(produto_id),
    FOREIGN KEY (canal_id) REFERENCES dim_canais(canal_id)
);

CREATE TABLE IF NOT EXISTS fato_despesas_caixa (
    lancamento_id INTEGER PRIMARY KEY AUTOINCREMENT,
    data_iso TEXT NOT NULL,
    tipo TEXT NOT NULL CHECK (tipo IN ('Entrada', 'Saída')),
    categoria TEXT NOT NULL,
    descricao TEXT NOT NULL,
    valor_brl REAL NOT NULL CHECK (valor_brl > 0),
    origem_venda_id INTEGER,
    FOREIGN KEY (data_iso) REFERENCES dim_calendario(data_iso),
    FOREIGN KEY (origem_venda_id) REFERENCES fato_vendas(venda_id)
);

CREATE INDEX IF NOT EXISTS idx_fato_vendas_data ON fato_vendas(data_iso);
CREATE INDEX IF NOT EXISTS idx_fato_vendas_produto ON fato_vendas(produto_id);
CREATE INDEX IF NOT EXISTS idx_fato_vendas_canal ON fato_vendas(canal_id);
CREATE INDEX IF NOT EXISTS idx_fato_despesas_data ON fato_despesas_caixa(data_iso);
CREATE INDEX IF NOT EXISTS idx_fato_despesas_tipo ON fato_despesas_caixa(tipo);
CREATE INDEX IF NOT EXISTS idx_fato_despesas_origem ON fato_despesas_caixa(origem_venda_id);

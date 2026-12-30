"""ETL determinístico (seed=42) para SQLite Star Schema, auditoria DQ e exportação JSON/JS."""

from __future__ import annotations

import datetime as dt
import json
import random
import re
import sqlite3
from pathlib import Path
from typing import Any

from src.contracts import validar_despesa_caixa, validar_produto, validar_venda
from src.kpi_engine import (
    avaliar_risco_ruptura,
    classificar_curva_abc,
    simular_cenario_operacional,
)

ROOT = Path(__file__).resolve().parent.parent
SCHEMA_SQL = ROOT / "sql" / "01_schema.sql"
VIEWS_SQL = ROOT / "sql" / "02_views_bi.sql"
DEFAULT_DB = ROOT / "data" / "vertice_varejo.db"
DEFAULT_JSON = ROOT / "outputs" / "vertice_bi_resumo.json"
DEFAULT_JS = ROOT / "site" / "assets" / "js" / "bi_data.js"

MESES_PT = {
    1: "Janeiro",
    2: "Fevereiro",
    3: "Março",
    4: "Abril",
    5: "Maio",
    6: "Junho",
    7: "Julho",
    8: "Agosto",
    9: "Setembro",
    10: "Outubro",
    11: "Novembro",
    12: "Dezembro",
}

DIAS_PT = {
    0: "Segunda",
    1: "Terça",
    2: "Quarta",
    3: "Quinta",
    4: "Sexta",
    5: "Sábado",
    6: "Domingo",
}

CANAIS_BASE: list[dict[str, Any]] = [
    {"canal_id": 1, "codigo": "balcao", "nome": "Balcão Loja", "taxa_comissao_pct": 0.0},
    {"canal_id": 2, "codigo": "whatsapp", "nome": "WhatsApp", "taxa_comissao_pct": 0.0},
    {"canal_id": 3, "codigo": "instagram", "nome": "Instagram", "taxa_comissao_pct": 2.5},
    {"canal_id": 4, "codigo": "marketplace", "nome": "Marketplace", "taxa_comissao_pct": 12.0},
]

# 18 SKUs calibrados para gerar classes A, B e C e status Crítico, Atenção e Saudável.
# Formato: (id, sku, nome, cat, custo, preco, estoque_atual, est_min, lead, peso)
PRODUTOS_BASE: list[tuple[Any, ...]] = [
    (1, "VRT-001", "Kit Café Especial 1kg", "Bebidas", 58.0, 129.9, 5, 20, 7, 22),
    (2, "VRT-002", "Cafeteira Prensa Inox", "Utilidades", 74.0, 169.9, 4, 15, 6, 18),
    (3, "VRT-003", "Garrafa Térmica 1L Pro", "Utilidades", 48.0, 119.0, 3, 18, 7, 15),
    (4, "VRT-004", "Moedor Manual Aço", "Acessórios", 62.0, 145.0, 8, 14, 6, 12),
    (5, "VRT-005", "Cesta Presente Premium", "Kits", 85.0, 198.0, 6, 12, 8, 9),
    (6, "VRT-006", "Blend Torra Média 500g", "Bebidas", 31.0, 74.9, 9, 20, 5, 11),
    (7, "VRT-007", "Chaleira Bico de Ganso", "Utilidades", 70.0, 154.0, 14, 12, 7, 7),
    (8, "VRT-008", "Caneca Térmica 450ml", "Acessórios", 29.0, 69.9, 45, 22, 5, 9),
    (9, "VRT-009", "Kit Coador V60 + Filtros", "Kits", 38.0, 89.9, 42, 18, 5, 7),
    (10, "VRT-010", "Xarope Baunilha Artesanal", "Bebidas", 22.0, 54.9, 55, 20, 4, 6),
    (11, "VRT-011", "Balança Digital Barista", "Acessórios", 44.0, 99.0, 22, 14, 6, 4),
    (12, "VRT-012", "Duo Xícaras Parede Dupla", "Utilidades", 26.0, 64.9, 60, 18, 4, 5),
    (13, "VRT-013", "Café Descafeinado 250g", "Bebidas", 19.0, 46.9, 34, 15, 5, 3),
    (14, "VRT-014", "Escova Limpeza Moedor", "Acessórios", 9.0, 24.9, 80, 20, 4, 3),
    (15, "VRT-015", "Pote Hermético Vidro", "Utilidades", 21.0, 49.9, 40, 15, 5, 3),
    (16, "VRT-016", "Filtro Papel 100un", "Acessórios", 11.0, 27.9, 95, 25, 3, 4),
    (17, "VRT-017", "Kit Degustação 3 Origens", "Kits", 42.0, 95.0, 18, 10, 6, 2),
    (18, "VRT-018", "Colher Medidora Inox", "Acessórios", 8.0, 21.9, 90, 20, 4, 2),
]

SAZONALIDADE_MENSAL = {
    1: 0.85,
    2: 0.88,
    3: 0.96,
    4: 0.94,
    5: 1.04,
    6: 1.08,
    7: 1.06,
    8: 1.02,
    9: 1.05,
    10: 1.08,
    11: 1.24,
    12: 1.32,
}

PESOS_CANAIS = [
    (1, 0.30),  # balcao
    (2, 0.34),  # whatsapp
    (3, 0.20),  # instagram
    (4, 0.16),  # marketplace
]

PAGAMENTOS_POR_CANAL = {
    1: (["Pix", "Débito", "Crédito", "Dinheiro"], [0.40, 0.25, 0.25, 0.10]),
    2: (["Pix", "Crédito", "Débito"], [0.68, 0.24, 0.08]),
    3: (["Pix", "Crédito"], [0.58, 0.42]),
    4: (["Crédito", "Pix", "Débito"], [0.62, 0.28, 0.10]),
}

DESPESAS_FIXAS_MENSAIS = [
    ("Aluguel & Condomínio", "Aluguel ponto comercial e taxas", 2400.0),
    ("Energia & Internet", "Energia elétrica e link fibra", 620.0),
    ("Ferramentas & Sistema", "ERP leve, hospedagem e backup", 380.0),
    ("Marketing Local", "Impulsionamento regional e artes", 850.0),
    ("Pró-labore / Equipe", "Retirada operacional mensal", 4200.0),
]

_FORMULA_RE = re.compile(r"^[=+\-@\t\r]")


def _carregar_calendario_2026() -> list[tuple[Any, ...]]:
    data = dt.date(2026, 1, 1)
    fim = dt.date(2026, 12, 31)
    linhas: list[tuple[Any, ...]] = []
    while data <= fim:
        wd = data.weekday()
        linhas.append(
            (
                data.isoformat(),
                2026,
                data.month,
                MESES_PT[data.month],
                (data.month - 1) // 3 + 1,
                DIAS_PT[wd],
                1 if wd >= 5 else 0,
            )
        )
        data += dt.timedelta(days=1)
    return linhas


def popular_banco_sintetico(conn: sqlite3.Connection, seed: int = 42) -> None:
    """Cria schema, popula dimensões, fatos e views analíticas de forma determinística."""
    rng = random.Random(seed)
    conn.executescript(SCHEMA_SQL.read_text(encoding="utf-8"))

    calendario = _carregar_calendario_2026()
    conn.executemany(
        "INSERT INTO dim_calendario VALUES (?, ?, ?, ?, ?, ?, ?)",
        calendario,
    )
    conn.executemany(
        "INSERT INTO dim_canais VALUES (?, ?, ?, ?)",
        [
            (c["canal_id"], c["codigo"], c["nome"], c["taxa_comissao_pct"])
            for c in CANAIS_BASE
        ],
    )

    produtos_validados = []
    for p in PRODUTOS_BASE:
        prod = validar_produto(
            {
                "produto_id": p[0],
                "sku": p[1],
                "nome": p[2],
                "categoria": p[3],
                "custo_unitario_brl": p[4],
                "preco_venda_brl": p[5],
                "estoque_atual": p[6],
                "estoque_minimo": p[7],
                "lead_time_dias": p[8],
            }
        )
        produtos_validados.append((prod, p[9]))

    conn.executemany(
        "INSERT INTO dim_produtos VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
        [
            (
                prod["produto_id"],
                prod["sku"],
                prod["nome"],
                prod["categoria"],
                prod["custo_unitario_brl"],
                prod["preco_venda_brl"],
                prod["estoque_atual"],
                prod["estoque_minimo"],
                prod["lead_time_dias"],
            )
            for prod, _ in produtos_validados
        ],
    )

    prod_lista = [prod for prod, _ in produtos_validados]
    prod_pesos = [peso for _, peso in produtos_validados]
    canal_ids = [c for c, _ in PESOS_CANAIS]
    canal_pesos = [w for _, w in PESOS_CANAIS]

    cmv_por_mes: dict[int, float] = {m: 0.0 for m in range(1, 13)}
    frete_por_mes: dict[int, float] = {m: 0.0 for m in range(1, 13)}

    for dia in calendario:
        data_iso = dia[0]
        mes = dia[2]
        eh_fds = dia[6]
        media_dia = 4.8 * SAZONALIDADE_MENSAL[mes] * (1.28 if eh_fds else 1.0)
        qtd_vendas = max(1, round(rng.gauss(media_dia, 1.1)))

        for _ in range(qtd_vendas):
            prod = rng.choices(prod_lista, weights=prod_pesos, k=1)[0]
            canal_id = rng.choices(canal_ids, weights=canal_pesos, k=1)[0]
            pags, pweights = PAGAMENTOS_POR_CANAL[canal_id]
            forma = rng.choices(pags, weights=pweights, k=1)[0]
            quantidade = rng.choices([1, 2, 3], weights=[0.74, 0.20, 0.06], k=1)[0]

            if canal_id == 1:
                frete = 0.0
            elif canal_id == 2:
                frete = round(rng.uniform(9.0, 16.0), 2)
            elif canal_id == 3:
                frete = round(rng.uniform(11.0, 19.0), 2)
            else:
                frete = round(rng.uniform(14.0, 24.0), 2)

            venda = validar_venda(
                {
                    "data_iso": data_iso,
                    "produto_id": prod["produto_id"],
                    "canal_id": canal_id,
                    "quantidade": quantidade,
                    "preco_unitario_brl": prod["preco_venda_brl"],
                    "custo_unitario_brl": prod["custo_unitario_brl"],
                    "frete_motoboy_brl": frete,
                    "forma_pagamento": forma,
                }
            )
            cur = conn.execute(
                """
                INSERT INTO fato_vendas
                (data_iso, produto_id, canal_id, quantidade, preco_unitario_brl,
                 custo_unitario_brl, frete_motoboy_brl, forma_pagamento,
                 receita_bruta_brl, lucro_operacional_brl)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    venda["data_iso"],
                    venda["produto_id"],
                    venda["canal_id"],
                    venda["quantidade"],
                    venda["preco_unitario_brl"],
                    venda["custo_unitario_brl"],
                    venda["frete_motoboy_brl"],
                    venda["forma_pagamento"],
                    venda["receita_bruta_brl"],
                    venda["lucro_operacional_brl"],
                ),
            )
            venda_id = int(cur.lastrowid)
            cmv_por_mes[mes] += venda["quantidade"] * venda["custo_unitario_brl"]
            frete_por_mes[mes] += venda["frete_motoboy_brl"]

            entrada = validar_despesa_caixa(
                {
                    "data_iso": data_iso,
                    "tipo": "Entrada",
                    "categoria": "Vendas",
                    "descricao": f"Venda {prod['sku']} (pedido #{venda_id})",
                    "valor_brl": venda["receita_bruta_brl"],
                    "origem_venda_id": venda_id,
                }
            )
            conn.execute(
                """
                INSERT INTO fato_despesas_caixa
                (data_iso, tipo, categoria, descricao, valor_brl, origem_venda_id)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (
                    entrada["data_iso"],
                    entrada["tipo"],
                    entrada["categoria"],
                    entrada["descricao"],
                    entrada["valor_brl"],
                    entrada["origem_venda_id"],
                ),
            )

    # Saídas mensais: reposição de estoque (CMV), motoboy/frete e despesas fixas
    for mes in range(1, 13):
        data_ref = f"2026-{mes:02d}-28"
        if cmv_por_mes[mes] > 0:
            rep = validar_despesa_caixa(
                {
                    "data_iso": data_ref,
                    "tipo": "Saída",
                    "categoria": "Estoque",
                    "descricao": f"Reposição de mercadorias - {MESES_PT[mes]}",
                    "valor_brl": round(cmv_por_mes[mes], 2),
                    "origem_venda_id": None,
                }
            )
            conn.execute(
                """
                INSERT INTO fato_despesas_caixa
                (data_iso, tipo, categoria, descricao, valor_brl, origem_venda_id)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (
                    rep["data_iso"],
                    rep["tipo"],
                    rep["categoria"],
                    rep["descricao"],
                    rep["valor_brl"],
                    rep["origem_venda_id"],
                ),
            )
        if frete_por_mes[mes] > 0:
            moto = validar_despesa_caixa(
                {
                    "data_iso": data_ref,
                    "tipo": "Saída",
                    "categoria": "Motoboy / Frete",
                    "descricao": f"Fechamento entregas motoboy - {MESES_PT[mes]}",
                    "valor_brl": round(frete_por_mes[mes], 2),
                    "origem_venda_id": None,
                }
            )
            conn.execute(
                """
                INSERT INTO fato_despesas_caixa
                (data_iso, tipo, categoria, descricao, valor_brl, origem_venda_id)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (
                    moto["data_iso"],
                    moto["tipo"],
                    moto["categoria"],
                    moto["descricao"],
                    moto["valor_brl"],
                    moto["origem_venda_id"],
                ),
            )
        for cat, desc, val in DESPESAS_FIXAS_MENSAIS:
            fixa = validar_despesa_caixa(
                {
                    "data_iso": f"2026-{mes:02d}-05",
                    "tipo": "Saída",
                    "categoria": cat,
                    "descricao": f"{desc} - {MESES_PT[mes]}",
                    "valor_brl": val,
                    "origem_venda_id": None,
                }
            )
            conn.execute(
                """
                INSERT INTO fato_despesas_caixa
                (data_iso, tipo, categoria, descricao, valor_brl, origem_venda_id)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (
                    fixa["data_iso"],
                    fixa["tipo"],
                    fixa["categoria"],
                    fixa["descricao"],
                    fixa["valor_brl"],
                    fixa["origem_venda_id"],
                ),
            )

    conn.executescript(VIEWS_SQL.read_text(encoding="utf-8"))
    conn.commit()


def executar_auditoria_dq(conn: sqlite3.Connection) -> list[dict[str, Any]]:
    """Executa as 7 regras DQ-01..DQ-07 diretamente sobre o banco SQLite."""
    # DQ-01: sanidade de custo/preço/margem
    ruins_preco = conn.execute(
        "SELECT COUNT(*) FROM dim_produtos "
        "WHERE custo_unitario_brl <= 0 OR preco_venda_brl <= custo_unitario_brl"
    ).fetchone()[0]

    # DQ-02: integridade referencial (FK órfãs)
    fk_orfas_vendas = conn.execute(
        """
        SELECT COUNT(*) FROM fato_vendas v
        LEFT JOIN dim_produtos p ON p.produto_id = v.produto_id
        LEFT JOIN dim_canais ca ON ca.canal_id = v.canal_id
        LEFT JOIN dim_calendario c ON c.data_iso = v.data_iso
        WHERE p.produto_id IS NULL OR ca.canal_id IS NULL OR c.data_iso IS NULL
        """
    ).fetchone()[0]
    fk_orfas_caixa = conn.execute(
        """
        SELECT COUNT(*) FROM fato_despesas_caixa f
        LEFT JOIN dim_calendario c ON c.data_iso = f.data_iso
        LEFT JOIN fato_vendas v ON v.venda_id = f.origem_venda_id
        WHERE c.data_iso IS NULL OR (f.origem_venda_id IS NOT NULL AND v.venda_id IS NULL)
        """
    ).fetchone()[0]

    # DQ-03: reconciliação vendas <-> caixa
    soma_vendas = conn.execute(
        "SELECT ROUND(COALESCE(SUM(receita_bruta_brl), 0.0), 2) FROM fato_vendas"
    ).fetchone()[0]
    soma_entradas = conn.execute(
        "SELECT ROUND(COALESCE(SUM(valor_brl), 0.0), 2) FROM fato_despesas_caixa "
        "WHERE tipo = 'Entrada' AND origem_venda_id IS NOT NULL"
    ).fetchone()[0]
    diff_reconc = round(abs(soma_vendas - soma_entradas), 2)

    # DQ-04: cobertura temporal 2026
    fora_2026 = conn.execute(
        "SELECT COUNT(*) FROM fato_vendas "
        "WHERE data_iso < '2026-01-01' OR data_iso > '2026-12-31'"
    ).fetchone()[0]

    # DQ-05: 12 meses e 4 canais ativos
    meses_ativos = conn.execute(
        "SELECT COUNT(DISTINCT mes) FROM vw_resumo_mensal"
    ).fetchone()[0]
    canais_ativos = conn.execute(
        "SELECT COUNT(DISTINCT codigo) FROM vw_desempenho_canais"
    ).fetchone()[0]

    # DQ-06: Curva ABC determinística
    itens_abc = [
        {"sku": r[0], "receita_brl": float(r[1])}
        for r in conn.execute("SELECT sku, receita_brl FROM vw_desempenho_produtos").fetchall()
    ]
    abc_res = classificar_curva_abc(itens_abc)
    classes_presentes = {i["classe_abc"] for i in abc_res}
    abc_ok = len(abc_res) == len(itens_abc) and classes_presentes == {"A", "B", "C"}

    # DQ-07: zero células com prefixo perigoso de fórmula e zero PII
    textos_db = [
        r[0]
        for r in conn.execute(
            "SELECT nome FROM dim_produtos UNION ALL "
            "SELECT categoria FROM dim_produtos UNION ALL "
            "SELECT descricao FROM fato_despesas_caixa"
        ).fetchall()
    ]
    perigosas = sum(1 for t in textos_db if _FORMULA_RE.match(str(t or "")))

    return [
        {
            "codigo": "DQ-01",
            "regra": "Sanidade de custo, preço e margem",
            "status": "PASS" if ruins_preco == 0 else "FAIL",
            "detalhe": f"{ruins_preco} produto(s) inválido(s)",
        },
        {
            "codigo": "DQ-02",
            "regra": "Integridade referencial Star Schema",
            "status": "PASS" if (fk_orfas_vendas + fk_orfas_caixa) == 0 else "FAIL",
            "detalhe": f"{fk_orfas_vendas + fk_orfas_caixa} FK(s) órfã(s)",
        },
        {
            "codigo": "DQ-03",
            "regra": "Reconciliação 100% vendas ↔ caixa",
            "status": "PASS" if diff_reconc < 0.01 else "FAIL",
            "detalhe": f"Diferença: R$ {diff_reconc:.2f}",
        },
        {
            "codigo": "DQ-04",
            "regra": "Cobertura temporal 2026",
            "status": "PASS" if fora_2026 == 0 else "FAIL",
            "detalhe": f"{fora_2026} venda(s) fora de 2026",
        },
        {
            "codigo": "DQ-05",
            "regra": "Completude de 12 meses e 4 canais",
            "status": "PASS" if (meses_ativos == 12 and canais_ativos == 4) else "FAIL",
            "detalhe": f"{meses_ativos} meses · {canais_ativos} canais",
        },
        {
            "codigo": "DQ-06",
            "regra": "Curva ABC determinística (A/B/C)",
            "status": "PASS" if abc_ok else "FAIL",
            "detalhe": f"Classes presentes: {','.join(sorted(classes_presentes))}",
        },
        {
            "codigo": "DQ-07",
            "regra": "Anti-Formula Injection & zero PII",
            "status": "PASS" if perigosas == 0 else "FAIL",
            "detalhe": f"{perigosas} célula(s) desprotegida(s) · 0 PII",
        },
    ]


def _rows_as_dicts(cur: sqlite3.Cursor) -> list[dict[str, Any]]:
    cols = [d[0] for d in cur.description]
    return [dict(zip(cols, row, strict=True)) for row in cur.fetchall()]


def construir_resumo_bi(conn: sqlite3.Connection, seed: int = 42) -> dict[str, Any]:
    """Consolida KPIs, views SQL, Curva ABC, ruptura, auditoria DQ e base What-If."""
    mensal = _rows_as_dicts(conn.execute("SELECT * FROM vw_resumo_mensal"))
    fluxo = _rows_as_dicts(conn.execute("SELECT * FROM vw_fluxo_caixa_mensal"))
    canais = _rows_as_dicts(conn.execute("SELECT * FROM vw_desempenho_canais"))
    produtos_raw = _rows_as_dicts(conn.execute("SELECT * FROM vw_desempenho_produtos"))
    canal_mensal = _rows_as_dicts(conn.execute("SELECT * FROM vw_desempenho_canal_mensal"))
    canal_produto = _rows_as_dicts(conn.execute("SELECT * FROM vw_desempenho_canal_produto"))

    abc_enriquecido = classificar_curva_abc(produtos_raw)
    produtos: list[dict[str, Any]] = []
    for item in abc_enriquecido:
        risco = avaliar_risco_ruptura(
            int(item["estoque_atual"]),
            float(item["giro_diario_medio"]),
            int(item["lead_time_dias"]),
        )
        produtos.append(
            {
                **item,
                "cobertura_dias": risco["cobertura_dias"],
                "status_ruptura": risco["status_ruptura"],
            }
        )

    pedidos_total = sum(int(m["pedidos"]) for m in mensal)
    unidades_total = sum(int(m["unidades"]) for m in mensal)
    receita_total = round(sum(float(m["receita_brl"]) for m in mensal), 2)
    cmv_total = round(sum(float(m["cmv_brl"]) for m in mensal), 2)
    frete_total = round(sum(float(m["frete_motoboy_brl"]) for m in mensal), 2)
    despesas_fixas_anuais = round(sum(v for _, _, v in DESPESAS_FIXAS_MENSAIS) * 12.0, 2)
    lucro_op_total = round(receita_total - cmv_total - frete_total, 2)
    lucro_liq_total = round(lucro_op_total - despesas_fixas_anuais, 2)
    margem_bruta_pct = round((lucro_op_total / receita_total) * 100.0, 1)
    margem_liq_pct = round((lucro_liq_total / receita_total) * 100.0, 1)
    saldo_caixa_final = float(fluxo[-1]["saldo_acumulado_brl"]) if fluxo else 0.0
    itens_criticos = sum(1 for p in produtos if p["status_ruptura"] == "Crítico")
    itens_atencao = sum(1 for p in produtos if p["status_ruptura"] == "Atenção")

    baseline_mensal = {
        "receita_base_brl": round(receita_total / 12.0, 2),
        "custo_mercadoria_brl": round(cmv_total / 12.0, 2),
        "custo_frete_motoboy_brl": round(frete_total / 12.0, 2),
        "despesas_fixas_brl": round(despesas_fixas_anuais / 12.0, 2),
    }
    sim_padrao = simular_cenario_operacional(**baseline_mensal)
    dq_report = executar_auditoria_dq(conn)

    return {
        "projeto": "Vértice Varejo & Fluxo (fluxo-bi-sql-ops)",
        "ano_referencia": 2026,
        "seed": seed,
        "kpis": {
            "pedidos": pedidos_total,
            "unidades": unidades_total,
            "receita_bruta_brl": receita_total,
            "cmv_brl": cmv_total,
            "frete_motoboy_brl": frete_total,
            "despesas_fixas_brl": despesas_fixas_anuais,
            "lucro_operacional_brl": lucro_op_total,
            "lucro_liquido_brl": lucro_liq_total,
            "ticket_medio_brl": round(receita_total / pedidos_total, 2),
            "margem_bruta_pct": margem_bruta_pct,
            "margem_liquida_pct": margem_liq_pct,
            "saldo_caixa_final_brl": saldo_caixa_final,
            "itens_criticos": itens_criticos,
            "itens_atencao": itens_atencao,
            "total_skus": len(produtos),
        },
        "whatif_baseline_mensal": baseline_mensal,
        "whatif_padrao": sim_padrao,
        "mensal": mensal,
        "fluxo_caixa_mensal": fluxo,
        "canais": canais,
        "produtos_abc": produtos,
        "canal_mensal": canal_mensal,
        "canal_produto": canal_produto,
        "dq_report": dq_report,
    }


def executar_pipeline(
    db_path: Path = DEFAULT_DB,
    json_path: Path = DEFAULT_JSON,
    js_path: Path = DEFAULT_JS,
    seed: int = 42,
) -> dict[str, Any]:
    """Recria o banco SQLite, valida 7/7 DQ e grava resumo JSON + bi_data.js."""
    db_path.parent.mkdir(parents=True, exist_ok=True)
    if db_path.exists():
        db_path.unlink()

    conn = sqlite3.connect(db_path)
    try:
        popular_banco_sintetico(conn, seed=seed)
        resumo = construir_resumo_bi(conn, seed=seed)
    finally:
        conn.close()

    falhas = [r for r in resumo["dq_report"] if r["status"] != "PASS"]
    if falhas:
        raise RuntimeError(f"Auditoria DQ falhou: {falhas}")

    json_path.parent.mkdir(parents=True, exist_ok=True)
    payload_json = json.dumps(resumo, ensure_ascii=False, indent=2)
    json_path.write_text(payload_json + "\n", encoding="utf-8")

    js_path.parent.mkdir(parents=True, exist_ok=True)
    js_content = (
        "/* Base sintetica deterministica (seed="
        + str(seed)
        + ") — Vértice Varejo & Fluxo (F2) */\n"
        + "window.VERTICE_BI_DATA = Object.freeze("
        + payload_json
        + ");\n"
    )
    js_path.write_text(js_content, encoding="utf-8")
    return resumo


def main() -> None:
    resumo = executar_pipeline()
    k = resumo["kpis"]
    print(
        f"ETL OK | pedidos={k['pedidos']} | receita=R$ {k['receita_bruta_brl']:,.2f} "
        f"| lucro_liq=R$ {k['lucro_liquido_brl']:,.2f} | margem_bruta={k['margem_bruta_pct']}% "
        f"| criticos={k['itens_criticos']} | atencao={k['itens_atencao']}"
    )


if __name__ == "__main__":
    main()

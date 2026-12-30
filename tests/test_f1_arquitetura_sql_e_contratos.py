"""Testes da Fase 1: docs, grafos Mermaid, DDL SQLite, motor KPI, contratos e privacidade."""

from __future__ import annotations

import re
import sqlite3
from pathlib import Path

import pytest

from src.contracts import (
    sanitizar_celula_excel,
    sanitizar_texto,
    validar_despesa_caixa,
    validar_produto,
    validar_venda,
)
from src.kpi_engine import (
    avaliar_risco_ruptura,
    classificar_curva_abc,
    simular_cenario_operacional,
)

ROOT = Path(__file__).resolve().parent.parent
SCHEMA_SQL = ROOT / "sql" / "01_schema.sql"
DOC_ARQ = ROOT / "docs" / "F1_ARQUITETURA_E_GRAFO.md"
DOC_DQ = ROOT / "docs" / "F1_CONTRATOS_DADOS_E_DQ.md"
ENV_EXAMPLE = ROOT / ".env.example"


def test_documentacao_f1_grafos_e_env_parity() -> None:
    arq = DOC_ARQ.read_text(encoding="utf-8")
    dq = DOC_DQ.read_text(encoding="utf-8")
    assert arq.count("```mermaid") == 2
    assert "flowchart LR" in arq
    assert "flowchart TD" in arq
    for cor in (
        "#111827",
        "#1D4ED8",
        "#059669",
        "#D97706",
        "#DC2626",
        "#F8FAFC",
        "#FFFFFF",
        "#0F172A",
    ):
        assert cor in arq, f"Cor ausente no Design System: {cor}"
    for regra in ("DQ-01", "DQ-02", "DQ-03", "DQ-04", "DQ-05", "DQ-06", "DQ-07"):
        assert regra in dq, f"Regra ausente: {regra}"

    env_keys = [
        linha.split("=", 1)[0].strip()
        for linha in ENV_EXAMPLE.read_text(encoding="utf-8").splitlines()
        if linha.strip() and not linha.strip().startswith("#") and "=" in linha
    ]
    assert len(env_keys) == 7
    for chave in env_keys:
        assert f"`{chave}`" in arq, f"Variável .env.example ausente no doc F1: {chave}"


def test_schema_sql_sqlite_integridade_e_checks() -> None:
    ddl = SCHEMA_SQL.read_text(encoding="utf-8")
    conn = sqlite3.connect(":memory:")
    try:
        conn.executescript(ddl)
        tabelas = {
            row[0]
            for row in conn.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()
        }
        assert {
            "dim_produtos",
            "dim_canais",
            "dim_calendario",
            "fato_vendas",
            "fato_despesas_caixa",
        }.issubset(tabelas)

        conn.execute(
            "INSERT INTO dim_calendario VALUES (?, ?, ?, ?, ?, ?, ?)",
            ("2026-01-10", 2026, 1, "Janeiro", 1, "Sábado", 1),
        )
        conn.execute(
            "INSERT INTO dim_canais VALUES (?, ?, ?, ?)",
            (1, "whatsapp", "WhatsApp", 0.0),
        )
        conn.execute(
            "INSERT INTO dim_produtos VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (1, "SKU-001", "Kit Café", "Bebidas", 20.0, 45.0, 30, 10, 5),
        )
        conn.execute(
            """
            INSERT INTO fato_vendas
            (data_iso, produto_id, canal_id, quantidade, preco_unitario_brl,
             custo_unitario_brl, frete_motoboy_brl, forma_pagamento,
             receita_bruta_brl, lucro_operacional_brl)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            ("2026-01-10", 1, 1, 2, 45.0, 20.0, 10.0, "Pix", 90.0, 40.0),
        )
        conn.execute(
            """
            INSERT INTO fato_despesas_caixa
            (data_iso, tipo, categoria, descricao, valor_brl, origem_venda_id)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            ("2026-01-10", "Entrada", "Vendas", "Venda pedido 1", 90.0, 1),
        )

        # FK órfã deve falhar
        with pytest.raises(sqlite3.IntegrityError):
            conn.execute(
                """
                INSERT INTO fato_vendas
                (data_iso, produto_id, canal_id, quantidade, preco_unitario_brl,
                 custo_unitario_brl, frete_motoboy_brl, forma_pagamento,
                 receita_bruta_brl, lucro_operacional_brl)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                ("2026-01-10", 999, 1, 1, 45.0, 20.0, 0.0, "Pix", 45.0, 25.0),
            )

        # Preço menor que custo deve falhar no CHECK
        with pytest.raises(sqlite3.IntegrityError):
            conn.execute(
                "INSERT INTO dim_produtos VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (2, "SKU-002", "Erro Margem", "Teste", 50.0, 40.0, 10, 5, 3),
            )

        # Custo negativo deve falhar no CHECK
        with pytest.raises(sqlite3.IntegrityError):
            conn.execute(
                "INSERT INTO dim_produtos VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (3, "SKU-003", "Custo Neg", "Teste", -5.0, 10.0, 10, 5, 3),
            )
    finally:
        conn.close()


def test_kpi_engine_curva_abc_ruptura_e_simulador() -> None:
    abc = classificar_curva_abc(
        [
            {"sku": "P1", "receita_brl": 700.0},
            {"sku": "P2", "receita_brl": 150.0},
            {"sku": "P3", "receita_brl": 100.0},
            {"sku": "P4", "receita_brl": 50.0},
        ]
    )
    assert [i["sku"] for i in abc] == ["P1", "P2", "P3", "P4"]
    assert [i["classe_abc"] for i in abc] == ["A", "A", "B", "C"]
    assert abc[-1]["acumulado_pct"] == 100.0

    assert avaliar_risco_ruptura(10, 2.5, 5)["status_ruptura"] == "Crítico"
    assert avaliar_risco_ruptura(20, 2.5, 5)["status_ruptura"] == "Atenção"
    assert avaliar_risco_ruptura(40, 2.5, 5)["status_ruptura"] == "Saudável"
    assert avaliar_risco_ruptura(0, 0.0, 3)["status_ruptura"] == "Crítico"

    base = simular_cenario_operacional(50000.0, 28000.0, 4500.0, 9000.0)
    assert base["lucro_liquido_projetado_brl"] == 8500.0
    assert base["delta_mensal_brl"] == 0.0
    assert base["margem_bruta_pct"] == 35.0
    assert base["status_operacional"] == "Saudável"

    otimista = simular_cenario_operacional(50000.0, 28000.0, 4500.0, 9000.0, 5.0, 20.0, 10.0)
    assert otimista["receita_projetada_brl"] == 57750.0
    assert otimista["frete_projetado_brl"] == 3960.0
    assert otimista["delta_mensal_brl"] > 0

    estresse = simular_cenario_operacional(50000.0, 28000.0, 4500.0, 20000.0, -20.0, 0.0, -20.0)
    assert estresse["status_operacional"] == "Prejuízo"

    with pytest.raises(ValueError):
        simular_cenario_operacional(True, 100.0, 10.0, 50.0)  # type: ignore[arg-type]
    with pytest.raises(ValueError):
        avaliar_risco_ruptura(10, 2.0, True)  # type: ignore[arg-type]
    with pytest.raises(ValueError):
        simular_cenario_operacional(50000.0, 20000.0, 1000.0, 5000.0, variacao_preco_pct=99.0)
    with pytest.raises(ValueError):
        simular_cenario_operacional(
            50000.0, 20000.0, 1000.0, 5000.0, variacao_preco_pct=float("nan")
        )
    with pytest.raises(ValueError):
        simular_cenario_operacional(
            50000.0, 20000.0, 1000.0, 5000.0, ganho_volume_pct=float("inf")
        )


def test_contracts_sanitizacao_e_validadores() -> None:
    assert sanitizar_texto("<script>alert(1)</script><b>Café</b>\x00 Especial") == "Café Especial"
    assert sanitizar_celula_excel("=SUM(A1:A5)") == "'=SUM(A1:A5)"
    assert sanitizar_celula_excel("+10+20") == "'+10+20"

    prod = validar_produto(
        {
            "produto_id": 1,
            "sku": "SKU-01",
            "nome": "<b>Caneca</b>",
            "categoria": "=Formula",
            "custo_unitario_brl": 12.0,
            "preco_venda_brl": 29.9,
            "estoque_atual": 50,
            "estoque_minimo": 10,
            "lead_time_dias": 4,
        }
    )
    assert prod["nome"] == "Caneca"
    assert prod["categoria"] == "'=Formula"

    venda = validar_venda(
        {
            "data_iso": "2026-05-14",
            "produto_id": 1,
            "canal_id": 2,
            "quantidade": 3,
            "preco_unitario_brl": 30.0,
            "custo_unitario_brl": 12.0,
            "frete_motoboy_brl": 8.0,
            "forma_pagamento": "Pix",
        }
    )
    assert venda["receita_bruta_brl"] == 90.0
    assert venda["lucro_operacional_brl"] == 46.0

    desp = validar_despesa_caixa(
        {
            "data_iso": "2026-05-14",
            "tipo": "Saída",
            "categoria": "Motoboy",
            "descricao": "+Entrega Centro",
            "valor_brl": 25.0,
            "origem_venda_id": None,
        }
    )
    assert desp["descricao"] == "'+Entrega Centro"

    with pytest.raises(ValueError):
        validar_produto({**prod, "preco_venda_brl": 10.0})
    with pytest.raises(ValueError):
        validar_venda({**venda, "forma_pagamento": "Boleto"})
    with pytest.raises(ValueError):
        validar_venda({**venda, "data_iso": "2025-12-31"})
    with pytest.raises(ValueError):
        validar_despesa_caixa({**desp, "tipo": "Transferencia"})


def test_higiene_privacidade_no_repositorio() -> None:
    proibidos = (
        "99688",
        "011.383.181",
        "wendellbarbosacosta@gmail",
        "Bacharelado",
        "script.google.com/macros/",
    )
    ignorar = {".git", "__pycache__", ".pytest_cache", ".ruff_cache"}
    for arquivo in ROOT.rglob("*"):
        if not arquivo.is_file() or any(p in ignorar for p in arquivo.parts):
            continue
        if arquivo.name == Path(__file__).name:
            continue
        if arquivo.suffix.lower() in {".png", ".jpg", ".jpeg", ".xlsx", ".db"}:
            continue
        texto = arquivo.read_text(encoding="utf-8", errors="ignore")
        for termo in proibidos:
            assert termo not in texto, f"Dado proibido '{termo}' em {arquivo.relative_to(ROOT)}"
        assert not re.search(r"\b\d{3}\.\d{3}\.\d{3}-\d{2}\b", texto), (
            f"Possível CPF encontrado em {arquivo.relative_to(ROOT)}"
        )

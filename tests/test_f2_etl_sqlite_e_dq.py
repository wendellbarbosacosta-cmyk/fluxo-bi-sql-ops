"""Testes da Fase 2: ETL SQLite, determinismo seed=42, views BI, DQ-01..DQ-07 e JSON/JS."""

from __future__ import annotations

import json
import sqlite3
from pathlib import Path

from src.etl_pipeline import (
    DEFAULT_JS,
    DEFAULT_JSON,
    construir_resumo_bi,
    executar_pipeline,
    popular_banco_sintetico,
)

ROOT = Path(__file__).resolve().parent.parent


def test_determinismo_etl_e_auditoria_dq_7_de_7(tmp_path: Path) -> None:
    res1 = executar_pipeline(
        db_path=tmp_path / "db1.db",
        json_path=tmp_path / "r1.json",
        js_path=tmp_path / "b1.js",
        seed=42,
    )
    res2 = executar_pipeline(
        db_path=tmp_path / "db2.db",
        json_path=tmp_path / "r2.json",
        js_path=tmp_path / "b2.js",
        seed=42,
    )
    assert res1 == res2

    dq = res1["dq_report"]
    assert len(dq) == 7
    assert [r["codigo"] for r in dq] == [f"DQ-0{i}" for i in range(1, 8)]
    assert all(r["status"] == "PASS" for r in dq), f"Falha DQ: {dq}"


def test_views_sqlite_abc_ruptura_e_reconciliacao() -> None:
    conn = sqlite3.connect(":memory:")
    try:
        popular_banco_sintetico(conn, seed=42)
        resumo = construir_resumo_bi(conn, seed=42)

        assert len(resumo["mensal"]) == 12
        assert len(resumo["fluxo_caixa_mensal"]) == 12
        assert len(resumo["canais"]) == 4
        assert len(resumo["produtos_abc"]) == 18

        # Saldo acumulado via Window Function SUM() OVER
        acumulado = 0.0
        for linha in resumo["fluxo_caixa_mensal"]:
            acumulado = round(acumulado + float(linha["saldo_mensal_brl"]), 2)
            assert abs(float(linha["saldo_acumulado_brl"]) - acumulado) < 0.02

        # RANK() ordenado por receita decrescente
        ranks = [int(p["rank_receita"]) for p in resumo["produtos_abc"]]
        assert ranks == sorted(ranks)
        assert ranks[0] == 1

        # Todas as 3 classes ABC e todos os 3 status de ruptura presentes
        classes = {p["classe_abc"] for p in resumo["produtos_abc"]}
        status = {p["status_ruptura"] for p in resumo["produtos_abc"]}
        assert classes == {"A", "B", "C"}
        assert {"Crítico", "Atenção", "Saudável"}.issubset(status)

        # Reconciliação exata vendas <-> entradas de caixa
        soma_vendas = conn.execute(
            "SELECT ROUND(SUM(receita_bruta_brl), 2) FROM fato_vendas"
        ).fetchone()[0]
        soma_entradas = conn.execute(
            "SELECT ROUND(SUM(valor_brl), 2) FROM fato_despesas_caixa "
            "WHERE tipo = 'Entrada' AND origem_venda_id IS NOT NULL"
        ).fetchone()[0]
        assert abs(soma_vendas - soma_entradas) < 0.01
    finally:
        conn.close()


def test_json_e_bi_data_js_sincronizados_com_pipeline(tmp_path: Path) -> None:
    assert DEFAULT_JSON.exists()
    assert DEFAULT_JS.exists()

    json_disco = json.loads(DEFAULT_JSON.read_text(encoding="utf-8"))
    js_texto = DEFAULT_JS.read_text(encoding="utf-8")
    prefixo = "window.VERTICE_BI_DATA = Object.freeze("
    assert prefixo in js_texto
    inicio = js_texto.index(prefixo) + len(prefixo)
    fim = js_texto.rindex(");")
    js_payload = json.loads(js_texto[inicio:fim])
    assert js_payload == json_disco

    fresco = executar_pipeline(
        db_path=tmp_path / "fresh.db",
        json_path=tmp_path / "fresh.json",
        js_path=tmp_path / "fresh.js",
        seed=42,
    )
    assert fresco == json_disco

"""Exporta 4 CSVs auditáveis (UTF-8-SIG, anti-Formula Injection) a partir do SQLite seed=42."""

from __future__ import annotations

import csv
import sqlite3
from pathlib import Path
from typing import Any

from src.contracts import sanitizar_celula_excel
from src.etl_pipeline import ROOT, construir_resumo_bi, popular_banco_sintetico

DEFAULT_CSV_DIR = ROOT / "outputs" / "csv"


def _gravar_csv(destino: Path, colunas: list[str], linhas: list[dict[str, Any]]) -> None:
    destino.parent.mkdir(parents=True, exist_ok=True)
    with destino.open("w", encoding="utf-8-sig", newline="") as arq:
        writer = csv.DictWriter(arq, fieldnames=colunas)
        writer.writeheader()
        for linha in linhas:
            out: dict[str, Any] = {}
            for col in colunas:
                val = linha.get(col)
                out[col] = sanitizar_celula_excel(val, 200) if isinstance(val, str) else val
            writer.writerow(out)


def exportar_csvs_auditaveis(
    output_dir: Path = DEFAULT_CSV_DIR,
    seed: int = 42,
) -> list[Path]:
    """Gera mensal_2026.csv, fluxo_caixa_2026.csv, canais_2026.csv e curva_abc_estoque.csv."""
    conn = sqlite3.connect(":memory:")
    try:
        popular_banco_sintetico(conn, seed=seed)
        resumo = construir_resumo_bi(conn, seed=seed)
    finally:
        conn.close()

    arquivos: list[tuple[str, list[str], list[dict[str, Any]]]] = [
        (
            "mensal_2026.csv",
            [
                "mes",
                "mes_nome",
                "pedidos",
                "unidades",
                "receita_brl",
                "cmv_brl",
                "frete_motoboy_brl",
                "lucro_operacional_brl",
                "margem_operacional_pct",
            ],
            resumo["mensal"],
        ),
        (
            "fluxo_caixa_2026.csv",
            [
                "mes",
                "mes_nome",
                "entradas_brl",
                "saidas_brl",
                "saldo_mensal_brl",
                "saldo_acumulado_brl",
            ],
            resumo["fluxo_caixa_mensal"],
        ),
        (
            "canais_2026.csv",
            [
                "canal_id",
                "codigo",
                "nome",
                "taxa_comissao_pct",
                "pedidos",
                "unidades",
                "receita_brl",
                "cmv_brl",
                "frete_motoboy_brl",
                "lucro_operacional_brl",
                "ticket_medio_brl",
                "margem_operacional_pct",
            ],
            resumo["canais"],
        ),
        (
            "curva_abc_estoque.csv",
            [
                "rank_receita",
                "sku",
                "nome",
                "categoria",
                "custo_unitario_brl",
                "preco_venda_brl",
                "estoque_atual",
                "estoque_minimo",
                "lead_time_dias",
                "unidades_vendidas",
                "receita_brl",
                "participacao_pct",
                "acumulado_pct",
                "classe_abc",
                "cobertura_dias",
                "status_ruptura",
            ],
            resumo["produtos_abc"],
        ),
    ]

    gerados: list[Path] = []
    for nome, cols, rows in arquivos:
        path = output_dir / nome
        _gravar_csv(path, cols, rows)
        gerados.append(path)
    return gerados


def main() -> None:
    paths = exportar_csvs_auditaveis()
    for p in paths:
        print(f"CSV OK: {p.name} ({p.stat().st_size} bytes)")


if __name__ == "__main__":
    main()

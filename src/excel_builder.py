"""Gerador de pasta de trabalho Excel executiva (.xlsx) com fórmulas vivas e gráfico."""

from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import Any

from openpyxl import Workbook
from openpyxl.chart import BarChart, Reference
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

from src.contracts import sanitizar_celula_excel
from src.etl_pipeline import ROOT, construir_resumo_bi, popular_banco_sintetico

DEFAULT_XLSX = ROOT / "outputs" / "vertice_controle_estoque_caixa.xlsx"

COR_GRAFITE = "111827"
COR_COBALTO = "1D4ED8"
COR_ESMERALDA = "059669"
COR_ESMERALDA_CLARO = "ECFDF5"
COR_AMBAR_CLARO = "FEF3C7"
COR_AMBAR_TXT = "92400E"
COR_VERMELHO_CLARO = "FEE2E2"
COR_VERMELHO_TXT = "991B1B"
COR_GELO = "F1F5F9"
COR_BORDA = "CBD5E1"
COR_BRANCO = "FFFFFF"

FMT_BRL = 'R$ #,##0.00'
FMT_PCT = '0.0%'
FMT_INT = '#,##0'
FMT_DEC = '0.00'


def _borda_fina() -> Border:
    lado = Side(style="thin", color=COR_BORDA)
    return Border(left=lado, right=lado, top=lado, bottom=lado)


def _estilo_titulo(ws: Any, celula_ini: str, celula_fim: str, texto: str) -> None:
    ws.merge_cells(f"{celula_ini}:{celula_fim}")
    cell = ws[celula_ini]
    cell.value = sanitizar_celula_excel(texto, 160)
    cell.font = Font(name="Calibri", size=14, bold=True, color=COR_BRANCO)
    cell.fill = PatternFill(start_color=COR_GRAFITE, end_color=COR_GRAFITE, fill_type="solid")
    cell.alignment = Alignment(horizontal="left", vertical="center", indent=1)
    ws.row_dimensions[cell.row].height = 30


def _estilo_subtitulo(ws: Any, celula_ini: str, celula_fim: str, texto: str) -> None:
    ws.merge_cells(f"{celula_ini}:{celula_fim}")
    cell = ws[celula_ini]
    cell.value = sanitizar_celula_excel(texto, 200)
    cell.font = Font(name="Calibri", size=10, italic=True, color="334155")
    cell.fill = PatternFill(start_color=COR_GELO, end_color=COR_GELO, fill_type="solid")
    cell.alignment = Alignment(horizontal="left", vertical="center", indent=1)
    ws.row_dimensions[cell.row].height = 20


def _ajustar_larguras(ws: Any, larguras: dict[int, float]) -> None:
    for col_idx, largura in larguras.items():
        ws.column_dimensions[get_column_letter(col_idx)].width = largura


def _construir_aba_fluxo_caixa(wb: Workbook, resumo: dict[str, Any]) -> Any:
    ws = wb.create_sheet("Fluxo_Caixa")
    ws.views.sheetView[0].showGridLines = False
    _estilo_titulo(ws, "A1", "F1", "VÉRTICE VAREJO & FLUXO — FLUXO DE CAIXA MENSAL (2026)")
    _estilo_subtitulo(
        ws,
        "A2",
        "F2",
        "Dados 100% sintéticos (seed=42). Fórmulas vivas de saldo mensal, acumulado e totais.",
    )

    headers = [
        "Mês",
        "Entradas (R$)",
        "Saídas (R$)",
        "Saldo Mensal (R$)",
        "Saldo Acumulado (R$)",
        "Pedidos",
    ]
    borda = _borda_fina()
    for col_idx, titulo in enumerate(headers, start=1):
        c = ws.cell(row=4, column=col_idx, value=titulo)
        c.font = Font(name="Calibri", size=10, bold=True, color=COR_BRANCO)
        c.fill = PatternFill(start_color=COR_GRAFITE, end_color=COR_GRAFITE, fill_type="solid")
        c.alignment = Alignment(horizontal="center", vertical="center")
        c.border = borda
    ws.row_dimensions[4].height = 24

    mensal_map = {int(m["mes"]): m for m in resumo["mensal"]}
    fluxo = resumo["fluxo_caixa_mensal"]
    for idx, linha in enumerate(fluxo):
        row = 5 + idx
        mes = int(linha["mes"])
        fill_zebra = PatternFill(
            start_color=COR_BRANCO if idx % 2 == 0 else COR_GELO,
            end_color=COR_BRANCO if idx % 2 == 0 else COR_GELO,
            fill_type="solid",
        )
        c_mes = ws.cell(row=row, column=1, value=sanitizar_celula_excel(linha["mes_nome"], 30))
        c_ent = ws.cell(row=row, column=2, value=float(linha["entradas_brl"]))
        c_sai = ws.cell(row=row, column=3, value=float(linha["saidas_brl"]))
        c_sal = ws.cell(row=row, column=4, value=f"=B{row}-C{row}")
        c_acu = ws.cell(row=row, column=5, value=f"=D{row}" if idx == 0 else f"=E{row - 1}+D{row}")
        c_ped = ws.cell(row=row, column=6, value=int(mensal_map[mes]["pedidos"]))

        c_ent.number_format = FMT_BRL
        c_sai.number_format = FMT_BRL
        c_sal.number_format = FMT_BRL
        c_acu.number_format = FMT_BRL
        c_ped.number_format = FMT_INT

        for col_i, cell in enumerate((c_mes, c_ent, c_sai, c_sal, c_acu, c_ped), start=1):
            cell.font = Font(name="Calibri", size=10, bold=(col_i == 5), color="0F172A")
            cell.fill = (
                PatternFill(
                    start_color=COR_ESMERALDA_CLARO,
                    end_color=COR_ESMERALDA_CLARO,
                    fill_type="solid",
                )
                if col_i == 5
                else fill_zebra
            )
            cell.alignment = Alignment(
                horizontal="left" if col_i == 1 else "right", vertical="center"
            )
            cell.border = borda
        ws.row_dimensions[row].height = 20

    # Linha de totais (linha 17)
    ws.cell(row=17, column=1, value="TOTAL ANUAL").alignment = Alignment(horizontal="left")
    ws.cell(row=17, column=2, value="=SUM(B5:B16)").number_format = FMT_BRL
    ws.cell(row=17, column=3, value="=SUM(C5:C16)").number_format = FMT_BRL
    ws.cell(row=17, column=4, value="=SUM(D5:D16)").number_format = FMT_BRL
    ws.cell(row=17, column=5, value="=E16").number_format = FMT_BRL
    ws.cell(row=17, column=6, value="=SUM(F5:F16)").number_format = FMT_INT
    for col_i in range(1, 7):
        cell = ws.cell(row=17, column=col_i)
        cell.font = Font(name="Calibri", size=10, bold=True, color=COR_BRANCO)
        cell.fill = PatternFill(start_color=COR_COBALTO, end_color=COR_COBALTO, fill_type="solid")
        cell.alignment = Alignment(
            horizontal="left" if col_i == 1 else "right", vertical="center"
        )
        cell.border = borda
    ws.row_dimensions[17].height = 24

    ws.freeze_panes = "A5"
    ws.auto_filter.ref = "A4:F16"
    _ajustar_larguras(ws, {1: 16, 2: 18, 3: 18, 4: 18, 5: 22, 6: 12})
    return ws


def _construir_aba_curva_abc(wb: Workbook, resumo: dict[str, Any]) -> Any:
    ws = wb.create_sheet("Curva_ABC_Estoque")
    ws.views.sheetView[0].showGridLines = False
    _estilo_titulo(ws, "A1", "M1", "CURVA ABC & RISCO DE RUPTURA DE ESTOQUE — 18 SKUs")
    _estilo_subtitulo(
        ws,
        "A2",
        "M2",
        "Participação calculada via fórmula viva (=I5/$I$23). Textos sanitizados contra Formula "
        "Injection.",
    )

    headers = [
        "Rank",
        "SKU",
        "Produto",
        "Categoria",
        "Custo Un.",
        "Preço Un.",
        "Estoque",
        "Un. Vendidas",
        "Receita (R$)",
        "% Partic.",
        "Classe ABC",
        "Cobertura (d)",
        "Status Ruptura",
    ]
    borda = _borda_fina()
    for col_idx, titulo in enumerate(headers, start=1):
        c = ws.cell(row=4, column=col_idx, value=titulo)
        c.font = Font(name="Calibri", size=10, bold=True, color=COR_BRANCO)
        c.fill = PatternFill(start_color=COR_GRAFITE, end_color=COR_GRAFITE, fill_type="solid")
        c.alignment = Alignment(horizontal="center", vertical="center")
        c.border = borda
    ws.row_dimensions[4].height = 24

    produtos = resumo["produtos_abc"]
    for idx, p in enumerate(produtos):
        row = 5 + idx
        fill_zebra = PatternFill(
            start_color=COR_BRANCO if idx % 2 == 0 else COR_GELO,
            end_color=COR_BRANCO if idx % 2 == 0 else COR_GELO,
            fill_type="solid",
        )
        valores = [
            int(p["rank_receita"]),
            sanitizar_celula_excel(p["sku"], 32),
            sanitizar_celula_excel(p["nome"], 120),
            sanitizar_celula_excel(p["categoria"], 60),
            float(p["custo_unitario_brl"]),
            float(p["preco_venda_brl"]),
            int(p["estoque_atual"]),
            int(p["unidades_vendidas"]),
            float(p["receita_brl"]),
            f"=I{row}/$I$23",
            sanitizar_celula_excel(p["classe_abc"], 4),
            float(p["cobertura_dias"]) if p["cobertura_dias"] is not None else "—",
            sanitizar_celula_excel(p["status_ruptura"], 20),
        ]
        for col_i, val in enumerate(valores, start=1):
            cell = ws.cell(row=row, column=col_i, value=val)
            cell.border = borda
            cell.fill = fill_zebra
            cell.font = Font(name="Calibri", size=10, color="0F172A")
            if col_i in (5, 6, 9):
                cell.number_format = FMT_BRL
                cell.alignment = Alignment(horizontal="right", vertical="center")
            elif col_i == 10:
                cell.number_format = FMT_PCT
                cell.alignment = Alignment(horizontal="right", vertical="center")
            elif col_i in (1, 7, 8):
                cell.number_format = FMT_INT
                cell.alignment = Alignment(horizontal="right", vertical="center")
            elif col_i == 12:
                if isinstance(val, float):
                    cell.number_format = FMT_DEC
                cell.alignment = Alignment(horizontal="right", vertical="center")
            elif col_i in (2, 11, 13):
                cell.alignment = Alignment(horizontal="center", vertical="center")
            else:
                cell.alignment = Alignment(horizontal="left", vertical="center")

        # Cor condicional para risco de ruptura
        status_cell = ws.cell(row=row, column=13)
        if p["status_ruptura"] == "Crítico":
            status_cell.fill = PatternFill(
                start_color=COR_VERMELHO_CLARO, end_color=COR_VERMELHO_CLARO, fill_type="solid"
            )
            status_cell.font = Font(name="Calibri", size=10, bold=True, color=COR_VERMELHO_TXT)
        elif p["status_ruptura"] == "Atenção":
            status_cell.fill = PatternFill(
                start_color=COR_AMBAR_CLARO, end_color=COR_AMBAR_CLARO, fill_type="solid"
            )
            status_cell.font = Font(name="Calibri", size=10, bold=True, color=COR_AMBAR_TXT)
        else:
            status_cell.fill = PatternFill(
                start_color=COR_ESMERALDA_CLARO, end_color=COR_ESMERALDA_CLARO, fill_type="solid"
            )
            status_cell.font = Font(name="Calibri", size=10, bold=True, color="065F46")
        ws.row_dimensions[row].height = 20

    # Linha de totais (linha 23)
    ws.cell(row=23, column=1, value="TOTAL")
    ws.cell(row=23, column=7, value="=SUM(G5:G22)").number_format = FMT_INT
    ws.cell(row=23, column=8, value="=SUM(H5:H22)").number_format = FMT_INT
    ws.cell(row=23, column=9, value="=SUM(I5:I22)").number_format = FMT_BRL
    ws.cell(row=23, column=10, value="=SUM(J5:J22)").number_format = FMT_PCT
    for col_i in range(1, 14):
        cell = ws.cell(row=23, column=col_i)
        cell.font = Font(name="Calibri", size=10, bold=True, color=COR_BRANCO)
        cell.fill = PatternFill(start_color=COR_COBALTO, end_color=COR_COBALTO, fill_type="solid")
        cell.border = borda
        cell.alignment = Alignment(
            horizontal="center" if col_i in (1, 11, 13) else "right", vertical="center"
        )
    ws.row_dimensions[23].height = 24

    ws.freeze_panes = "A5"
    ws.auto_filter.ref = "A4:M22"
    _ajustar_larguras(
        ws,
        {
            1: 7,
            2: 11,
            3: 28,
            4: 13,
            5: 12,
            6: 12,
            7: 10,
            8: 13,
            9: 16,
            10: 11,
            11: 11,
            12: 13,
            13: 15,
        },
    )
    return ws


def _construir_aba_auditoria_dq(wb: Workbook, resumo: dict[str, Any]) -> Any:
    ws = wb.create_sheet("Auditoria_DQ")
    ws.views.sheetView[0].showGridLines = False
    _estilo_titulo(ws, "A1", "D1", "AUDITORIA DE DATA QUALITY (DQ-01 A DQ-07) — STAR SCHEMA")
    _estilo_subtitulo(
        ws,
        "A2",
        "D2",
        "Validações automatizadas executadas diretamente no SQLite (dim_* + fato_*).",
    )

    borda = _borda_fina()
    for col_idx, titulo in enumerate(("Código", "Regra", "Status", "Detalhe"), start=1):
        c = ws.cell(row=4, column=col_idx, value=titulo)
        c.font = Font(name="Calibri", size=10, bold=True, color=COR_BRANCO)
        c.fill = PatternFill(start_color=COR_GRAFITE, end_color=COR_GRAFITE, fill_type="solid")
        c.alignment = Alignment(horizontal="center", vertical="center")
        c.border = borda
    ws.row_dimensions[4].height = 24

    for idx, r in enumerate(resumo["dq_report"]):
        row = 5 + idx
        c1 = ws.cell(row=row, column=1, value=sanitizar_celula_excel(r["codigo"], 12))
        c2 = ws.cell(row=row, column=2, value=sanitizar_celula_excel(r["regra"], 80))
        c3 = ws.cell(row=row, column=3, value=sanitizar_celula_excel(r["status"], 10))
        c4 = ws.cell(row=row, column=4, value=sanitizar_celula_excel(r["detalhe"], 120))
        for cell in (c1, c2, c3, c4):
            cell.border = borda
            cell.font = Font(name="Calibri", size=10, color="0F172A")
            cell.alignment = Alignment(horizontal="left", vertical="center")
        c1.alignment = Alignment(horizontal="center", vertical="center")
        c3.alignment = Alignment(horizontal="center", vertical="center")
        if r["status"] == "PASS":
            c3.fill = PatternFill(
                start_color=COR_ESMERALDA_CLARO, end_color=COR_ESMERALDA_CLARO, fill_type="solid"
            )
            c3.font = Font(name="Calibri", size=10, bold=True, color="065F46")
        ws.row_dimensions[row].height = 21

    notas_row = 14
    ws.merge_cells(f"A{notas_row}:D{notas_row}")
    nota = ws.cell(
        row=notas_row,
        column=1,
        value=(
            "Autor: Wendell Barbosa Costa · Tecnólogo em Ciência de Dados e Inteligência "
            "Artificial (Instituto Infnet) · Projeto fictício sem dados reais."
        ),
    )
    nota.font = Font(name="Calibri", size=9, italic=True, color="475569")
    _ajustar_larguras(ws, {1: 12, 2: 38, 3: 12, 4: 38})
    return ws


def _construir_aba_resumo(wb: Workbook, resumo: dict[str, Any], ws_fluxo: Any) -> Any:
    ws = wb.active
    ws.title = "Resumo_Executivo"
    ws.views.sheetView[0].showGridLines = False
    _estilo_titulo(ws, "A1", "J1", "VÉRTICE VAREJO & FLUXO — PAINEL EXECUTIVO (2026)")
    _estilo_subtitulo(
        ws,
        "A2",
        "J2",
        "Indicadores conectados por fórmulas vivas às abas Fluxo_Caixa e Curva_ABC_Estoque "
        "(seed=42 · 100% sintético).",
    )

    kpis = resumo["kpis"]
    borda = _borda_fina()
    linhas_kpi = [
        ("Receita Bruta Anual", "=Fluxo_Caixa!B17", FMT_BRL),
        ("Saídas Totais (CMV + Frete + Fixas)", "=Fluxo_Caixa!C17", FMT_BRL),
        ("Saldo / Lucro Líquido", "=Fluxo_Caixa!E17", FMT_BRL),
        ("Margem Líquida (%)", "=IF(B5>0,B7/B5,0)", FMT_PCT),
        ("Total de Pedidos", "=Fluxo_Caixa!F17", FMT_INT),
        ("Ticket Médio", "=IF(B9>0,B5/B9,0)", FMT_BRL),
        ("Unidades Vendidas (ABC)", "=Curva_ABC_Estoque!H23", FMT_INT),
        ("Itens Críticos de Ruptura", int(kpis["itens_criticos"]), FMT_INT),
        ("Itens em Atenção", int(kpis["itens_atencao"]), FMT_INT),
    ]

    ws.cell(row=4, column=1, value="Indicador Executivo").font = Font(
        name="Calibri", size=10, bold=True, color=COR_BRANCO
    )
    ws.cell(row=4, column=2, value="Valor").font = Font(
        name="Calibri", size=10, bold=True, color=COR_BRANCO
    )
    for col_i in (1, 2):
        h = ws.cell(row=4, column=col_i)
        h.fill = PatternFill(start_color=COR_GRAFITE, end_color=COR_GRAFITE, fill_type="solid")
        h.alignment = Alignment(horizontal="center", vertical="center")
        h.border = borda
    ws.row_dimensions[4].height = 24

    for idx, (rotulo, formula_ou_valor, num_fmt) in enumerate(linhas_kpi):
        row = 5 + idx
        c_lbl = ws.cell(row=row, column=1, value=rotulo)
        c_val = ws.cell(row=row, column=2, value=formula_ou_valor)
        c_lbl.font = Font(name="Calibri", size=10, bold=(idx == 2), color="0F172A")
        c_val.font = Font(name="Calibri", size=10, bold=True, color="0F172A")
        c_val.number_format = num_fmt
        bg = COR_ESMERALDA_CLARO if idx == 2 else (COR_BRANCO if idx % 2 == 0 else COR_GELO)
        fill = PatternFill(start_color=bg, end_color=bg, fill_type="solid")
        c_lbl.fill = fill
        c_val.fill = fill
        c_lbl.alignment = Alignment(horizontal="left", vertical="center")
        c_val.alignment = Alignment(horizontal="right", vertical="center")
        c_lbl.border = borda
        c_val.border = borda
        ws.row_dimensions[row].height = 22

    # Gráfico nativo comparando Entradas vs Saídas (Jan–Dez)
    chart = BarChart()
    chart.type = "col"
    chart.grouping = "clustered"
    chart.title = "Entradas x Saídas Mensais (R$) — 2026"
    chart.y_axis.title = "Valor (R$)"
    chart.x_axis.title = "Mês"
    data_ref = Reference(ws_fluxo, min_col=2, max_col=3, min_row=4, max_row=16)
    cats_ref = Reference(ws_fluxo, min_col=1, min_row=5, max_row=16)
    chart.add_data(data_ref, titles_from_data=True)
    chart.set_categories(cats_ref)
    chart.series[0].graphicalProperties.solidFill = COR_COBALTO
    chart.series[1].graphicalProperties.solidFill = "DC2626"
    chart.width = 20
    chart.height = 11
    chart.legend.position = "b"
    ws.add_chart(chart, "D4")

    _ajustar_larguras(
        ws, {1: 34, 2: 20, 3: 4, 4: 14, 5: 14, 6: 14, 7: 14, 8: 14, 9: 14, 10: 14}
    )
    return ws


def gerar_workbook_excel(output_path: Path = DEFAULT_XLSX, seed: int = 42) -> Path:
    """Constrói o banco sintético em memória e gera o arquivo .xlsx executivo."""
    conn = sqlite3.connect(":memory:")
    try:
        popular_banco_sintetico(conn, seed=seed)
        resumo = construir_resumo_bi(conn, seed=seed)
    finally:
        conn.close()

    wb = Workbook()
    ws_resumo_temp = wb.active
    ws_fluxo = _construir_aba_fluxo_caixa(wb, resumo)
    _construir_aba_curva_abc(wb, resumo)
    _construir_aba_auditoria_dq(wb, resumo)
    _construir_aba_resumo(wb, resumo, ws_fluxo)
    _ = ws_resumo_temp

    output_path.parent.mkdir(parents=True, exist_ok=True)
    wb.save(output_path)
    return output_path


def main() -> None:
    destino = gerar_workbook_excel()
    print(f"Excel gerado com sucesso: {destino} ({destino.stat().st_size} bytes)")


if __name__ == "__main__":
    main()

"""Gerador de capa executiva 1280×769 (8-bit RGB PNG) — Vértice Varejo & Fluxo."""

from __future__ import annotations

import shutil
import sqlite3
from pathlib import Path
from typing import Any

from PIL import Image, ImageDraw, ImageFont

from src.etl_pipeline import ROOT, construir_resumo_bi, popular_banco_sintetico

DEFAULT_COVER = ROOT / "outputs" / "capa_fluxo_bi_1280x769.png"
OG_COVER = ROOT / "site" / "assets" / "img" / "og-fluxo-bi.png"
DOWNLOADS_COVER = Path.home() / "Downloads" / "capa_fluxo_bi_1280x769.png"

W, H = 1280, 769
BG = (17, 24, 39)          # #111827 Grafite Profundo
BG_RIGHT = (24, 33, 52)    # Leve profundidade
COBALT = (29, 78, 216)     # #1D4ED8 Azul Cobalto
COBALT_LIGHT = (96, 165, 250)
EMERALD = (5, 150, 105)    # #059669 Esmeralda
EMERALD_SOFT = (209, 250, 229)
AMBER = (217, 119, 6)      # #D97706 Âmbar
DANGER = (220, 38, 38)     # #DC2626 Vermelho
WHITE = (255, 255, 255)
ICE = (248, 250, 252)      # #F8FAFC
SLATE = (203, 213, 225)
MUTED = (148, 163, 184)
INK = (15, 23, 42)
BORDER = (226, 232, 240)
TRACK = (226, 232, 240)


def _load_font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    candidatos = (
        [
            "C:/Windows/Fonts/segoeuib.ttf",
            "C:/Windows/Fonts/arialbd.ttf",
            "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        ]
        if bold
        else [
            "C:/Windows/Fonts/segoeui.ttf",
            "C:/Windows/Fonts/arial.ttf",
            "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        ]
    )
    for caminho in candidatos:
        if Path(caminho).exists():
            return ImageFont.truetype(caminho, size=size)
    return ImageFont.load_default()


def _fmt_brl_curto(valor: float) -> str:
    if valor >= 1_000:
        return f"R$ {valor / 1000:.1f} mil".replace(".", ",")
    return f"R$ {valor:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")


def _draw_cover_art(resumo: dict[str, Any]) -> Image.Image:
    img = Image.new("RGB", (W, H), BG)
    draw = ImageDraw.Draw(img)

    # Fundo com faixa diagonal discreta e grade sutil
    draw.polygon([(700, 0), (W, 0), (W, H), (560, H)], fill=BG_RIGHT)
    for x in range(0, W, 64):
        draw.line([(x, 0), (x, H)], fill=(30, 41, 59), width=1)
    for y in range(0, H, 64):
        draw.line([(0, y), (W, y)], fill=(30, 41, 59), width=1)

    # Acentos geométricos laterais
    draw.rounded_rectangle([64, 56, 360, 94], radius=19, fill=(30, 58, 138), outline=COBALT_LIGHT)
    f_badge = _load_font(15, bold=True)
    f_h1 = _load_font(56, bold=True)
    f_sub = _load_font(21, bold=False)
    f_kpi_lbl = _load_font(13, bold=True)
    f_kpi_val = _load_font(26, bold=True)
    f_tag = _load_font(15, bold=True)
    f_foot = _load_font(15, bold=False)

    draw.text((86, 65), "PORTFÓLIO SQL · EXCEL · BI", font=f_badge, fill=(219, 234, 254))

    # Título principal (lado esquerdo)
    draw.text((64, 138), "Vértice", font=f_h1, fill=WHITE)
    draw.text((64, 204), "Varejo & Fluxo", font=f_h1, fill=COBALT_LIGHT)
    draw.text(
        (64, 290),
        "SQLite Star Schema, 6 views analíticas,\n"
        "Excel com fórmulas vivas, Curva ABC,\n"
        "Simulador What-If e auditoria 7/7 DQ.",
        font=f_sub,
        fill=SLATE,
        spacing=8,
    )

    k = resumo["kpis"]
    # Grid 2x2 de KPIs reais
    cards = [
        ("RECEITA BRUTA 2026", _fmt_brl_curto(float(k["receita_bruta_brl"])), COBALT),
        ("LUCRO LÍQUIDO", _fmt_brl_curto(float(k["lucro_liquido_brl"])), EMERALD),
        ("MARGEM BRUTA", f"{k['margem_bruta_pct']:.1f}%".replace(".", ","), COBALT_LIGHT),
        ("PEDIDOS · DQ PASS", f"{k['pedidos']:,}".replace(",", ".") + " · 7/7", EMERALD),
    ]
    start_x, start_y, cw, ch, gx, gy = 64, 422, 240, 96, 18, 18
    for i, (lbl, val, accent) in enumerate(cards):
        col = i % 2
        row = i // 2
        x0 = start_x + col * (cw + gx)
        y0 = start_y + row * (ch + gy)
        draw.rounded_rectangle([x0, y0, x0 + cw, y0 + ch], radius=14, fill=(30, 41, 59))
        draw.rounded_rectangle([x0, y0, x0 + cw, y0 + 5], radius=3, fill=accent)
        draw.text((x0 + 18, y0 + 20), lbl, font=f_kpi_lbl, fill=MUTED)
        draw.text((x0 + 18, y0 + 44), val, font=f_kpi_val, fill=WHITE)

    # Selos de stack
    tags = ["Python", "SQL", "Excel", "Power BI", "DAX"]
    tx = 64
    for tag in tags:
        tw = int(draw.textlength(tag, font=f_tag)) + 30
        draw.rounded_rectangle(
            [tx, 654, tx + tw, 690],
            radius=18,
            fill=(15, 23, 42),
            outline=(71, 85, 105),
        )
        draw.text((tx + 15, 662), tag, font=f_tag, fill=ICE)
        tx += tw + 10

    draw.text(
        (64, 712),
        "100% dados sintéticos (seed=42) · Zero PII · Wendell Barbosa Costa",
        font=f_foot,
        fill=MUTED,
    )

    # Mockup executivo claro (lado direito)
    mx0, my0, mx1, my1 = 626, 72, 1216, 696
    draw.rounded_rectangle([mx0 + 10, my0 + 12, mx1 + 10, my1 + 12], radius=22, fill=(9, 13, 22))
    draw.rounded_rectangle([mx0, my0, mx1, my1], radius=20, fill=WHITE, outline=BORDER, width=2)

    # Barra superior do mockup
    draw.rounded_rectangle([mx0, my0, mx1, my0 + 56], radius=20, fill=BG)
    draw.rectangle([mx0, my0 + 36, mx1, my0 + 56], fill=BG)
    draw.ellipse([mx0 + 20, my0 + 20, mx0 + 32, my0 + 32], fill=DANGER)
    draw.ellipse([mx0 + 40, my0 + 20, mx0 + 52, my0 + 32], fill=AMBER)
    draw.ellipse([mx0 + 60, my0 + 20, mx0 + 72, my0 + 32], fill=EMERALD)
    draw.text(
        (mx0 + 96, my0 + 18),
        "Dashboard Executivo · Vértice BI",
        font=_load_font(16, bold=True),
        fill=WHITE,
    )

    # Cabeçalho interno mockup
    draw.text(
        (mx0 + 28, my0 + 78),
        "Receita Mensal 2026 (Jan–Dez)",
        font=_load_font(18, bold=True),
        fill=INK,
    )
    draw.text(
        (mx0 + 28, my0 + 104),
        "Fonte: SQLite Star Schema (vw_resumo_mensal)",
        font=_load_font(13, bold=False),
        fill=(100, 116, 139),
    )

    # Barras verticais mensais
    mensal = resumo["mensal"]
    max_rec = max(float(m["receita_brl"]) for m in mensal)
    chart_x, chart_y, chart_w, chart_h = mx0 + 28, my0 + 138, 534, 152
    draw.line(
        [(chart_x, chart_y + chart_h), (chart_x + chart_w, chart_y + chart_h)],
        fill=BORDER,
        width=2,
    )
    meses_abrev = ["J", "F", "M", "A", "M", "J", "J", "A", "S", "O", "N", "D"]
    bar_gap = 12
    bar_w = int((chart_w - bar_gap * 11) / 12)
    f_mes = _load_font(12, bold=True)
    for idx, m in enumerate(mensal):
        val = float(m["receita_brl"])
        bh = max(14, int((val / max_rec) * (chart_h - 14)))
        bx0 = chart_x + idx * (bar_w + bar_gap)
        by0 = chart_y + chart_h - bh
        cor_bar = EMERALD if idx >= 10 else COBALT
        draw.rounded_rectangle([bx0, by0, bx0 + bar_w, chart_y + chart_h], radius=6, fill=cor_bar)
        draw.text(
            (bx0 + bar_w // 2 - 4, chart_y + chart_h + 6),
            meses_abrev[idx],
            font=f_mes,
            fill=INK,
        )

    # Bloco Curva ABC + Risco
    sy = my0 + 332
    draw.text(
        (mx0 + 28, sy),
        "Curva ABC & Estoque (Top SKUs)",
        font=_load_font(17, bold=True),
        fill=INK,
    )
    sy += 32
    f_row = _load_font(13, bold=False)
    f_row_b = _load_font(13, bold=True)
    for idx, prod in enumerate(resumo["produtos_abc"][:5]):
        ry = sy + idx * 36
        bg_row = (248, 250, 252) if idx % 2 == 0 else WHITE
        draw.rounded_rectangle([mx0 + 28, ry, mx1 - 28, ry + 30], radius=8, fill=bg_row)
        nome_curto = str(prod["nome"])[:25]
        draw.text(
            (mx0 + 40, ry + 7),
            f"#{prod['rank_receita']}  {nome_curto}",
            font=f_row_b,
            fill=INK,
        )
        draw.text(
            (mx0 + 298, ry + 7),
            _fmt_brl_curto(float(prod["receita_brl"])),
            font=f_row,
            fill=(51, 65, 85),
        )
        # Badge classe
        draw.rounded_rectangle(
            [mx0 + 402, ry + 4, mx0 + 434, ry + 26],
            radius=10,
            fill=(219, 234, 254),
        )
        draw.text((mx0 + 413, ry + 7), str(prod["classe_abc"]), font=f_row_b, fill=COBALT)
        # Badge risco
        st = str(prod["status_ruptura"])
        if st == "Crítico":
            rbg, rfg = (254, 226, 226), DANGER
        elif st == "Atenção":
            rbg, rfg = (254, 243, 199), AMBER
        else:
            rbg, rfg = EMERALD_SOFT, EMERALD
        draw.rounded_rectangle([mx0 + 448, ry + 4, mx1 - 38, ry + 26], radius=10, fill=rbg)
        draw.text((mx0 + 462, ry + 7), st, font=f_row_b, fill=rfg)

    # Rodapé mockup
    draw.rounded_rectangle([mx0 + 28, my1 - 54, mx1 - 28, my1 - 18], radius=10, fill=EMERALD_SOFT)
    draw.text(
        (mx0 + 44, my1 - 44),
        "Auditoria DQ-01..DQ-07: 7/7 PASS  ·  Conciliação R$ 0,00 diff  ·  Zero PII",
        font=_load_font(13, bold=True),
        fill=(6, 95, 70),
    )

    _ = TRACK
    return img


def gerar_capa(
    output_path: Path = DEFAULT_COVER,
    og_path: Path = OG_COVER,
    copy_downloads: bool = True,
    seed: int = 42,
) -> Path:
    """Gera capa 1280×769 8-bit RGB e replica em site/assets/img/ e Downloads."""
    conn = sqlite3.connect(":memory:")
    try:
        popular_banco_sintetico(conn, seed=seed)
        resumo = construir_resumo_bi(conn, seed=seed)
    finally:
        conn.close()

    img = _draw_cover_art(resumo)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    img.save(output_path, format="PNG", optimize=True)

    og_path.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(output_path, og_path)

    if copy_downloads and DOWNLOADS_COVER.parent.exists():
        shutil.copy2(output_path, DOWNLOADS_COVER)

    return output_path


def main() -> None:
    destino = gerar_capa()
    print(f"Capa gerada: {destino} ({destino.stat().st_size} bytes)")


if __name__ == "__main__":
    main()

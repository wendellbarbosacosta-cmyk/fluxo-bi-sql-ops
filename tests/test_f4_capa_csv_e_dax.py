"""Testes da Fase 4: capa PNG 1280×769 (IHDR stdlib), CSVs auditáveis e guia DAX."""

from __future__ import annotations

import csv
import re
import struct
from pathlib import Path

from src.export_csvs import DEFAULT_CSV_DIR, exportar_csvs_auditaveis

ROOT = Path(__file__).resolve().parent.parent
COVER_PNG = ROOT / "outputs" / "capa_fluxo_bi_1280x769.png"
OG_PNG = ROOT / "site" / "assets" / "img" / "og-fluxo-bi.png"
INDEX_HTML = ROOT / "site" / "index.html"
DAX_DOC = ROOT / "docs" / "MEDIDAS_DAX_POWERBI.md"

_FORMULA_RE = re.compile(r"^[=+\-@\t\r]")


def _ler_ihdr_png(caminho: Path) -> tuple[int, int, int, int]:
    data = caminho.read_bytes()
    assert data[:8] == b"\x89PNG\r\n\x1a\n", f"Assinatura PNG inválida: {caminho}"
    assert data[12:16] == b"IHDR"
    width, height, bit_depth, color_type = struct.unpack(">IIBB", data[16:26])
    return width, height, bit_depth, color_type


def test_capa_e_og_png_1280x769_rgb() -> None:
    for png in (COVER_PNG, OG_PNG):
        assert png.exists(), f"PNG ausente: {png}"
        w, h, bit_depth, color_type = _ler_ihdr_png(png)
        assert (w, h) == (1280, 769)
        assert bit_depth == 8
        assert color_type == 2  # RGB

    assert 'property="og:image" content="assets/img/og-fluxo-bi.png"' in INDEX_HTML.read_text(
        encoding="utf-8"
    )


def test_csvs_auditaveis_linhas_reconciliacao_e_seguranca(tmp_path: Path) -> None:
    esperados = {
        "mensal_2026.csv": 12,
        "fluxo_caixa_2026.csv": 12,
        "canais_2026.csv": 4,
        "curva_abc_estoque.csv": 18,
    }
    gerados = exportar_csvs_auditaveis(output_dir=tmp_path, seed=42)
    assert len(gerados) == 4

    for nome, qtd_linhas in esperados.items():
        arq_commit = DEFAULT_CSV_DIR / nome
        assert arq_commit.exists(), f"CSV ausente: {arq_commit}"
        assert arq_commit.read_text(encoding="utf-8-sig") == (tmp_path / nome).read_text(
            encoding="utf-8-sig"
        )

        with arq_commit.open("r", encoding="utf-8-sig", newline="") as f:
            rows = list(csv.DictReader(f))
        assert len(rows) == qtd_linhas
        for row in rows:
            for val in row.values():
                if val and not re.match(r"^-?\d+(\.\d+)?$", val):
                    assert not _FORMULA_RE.match(val), f"Possível Formula Injection: {val}"

    with (DEFAULT_CSV_DIR / "mensal_2026.csv").open("r", encoding="utf-8-sig", newline="") as f:
        receita_total = round(sum(float(r["receita_brl"]) for r in csv.DictReader(f)), 2)
    assert receita_total == 300856.4


def test_guia_medidas_dax_completo() -> None:
    assert DAX_DOC.exists()
    txt = DAX_DOC.read_text(encoding="utf-8")
    for medida in (
        "Receita Bruta",
        "CMV Total",
        "Frete Motoboy",
        "Lucro Operacional",
        "Margem Bruta %",
        "Saldo Acumulado YTD",
        "Curva ABC %",
        "Classe ABC",
        "Cobertura Estoque (Dias)",
        "300.856,40",
    ):
        assert medida in txt, f"Medida DAX ausente: {medida}"

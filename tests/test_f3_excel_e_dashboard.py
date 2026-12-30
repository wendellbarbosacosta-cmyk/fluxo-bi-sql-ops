"""Testes da Fase 3: Excel executivo (.xlsx), CSP, DOM seguro e paridade Python <-> JS."""

from __future__ import annotations

import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest
from openpyxl import load_workbook

from src.excel_builder import DEFAULT_XLSX, gerar_workbook_excel
from src.kpi_engine import simular_cenario_operacional

ROOT = Path(__file__).resolve().parent.parent
SITE_DIR = ROOT / "site"
INDEX_HTML = SITE_DIR / "index.html"
CSS_FILE = SITE_DIR / "assets" / "css" / "styles.css"
JS_DIR = SITE_DIR / "assets" / "js"


def test_excel_builder_abas_formulas_e_grafico(tmp_path: Path) -> None:
    destino = gerar_workbook_excel(output_path=tmp_path / "teste.xlsx", seed=42)
    assert destino.exists()
    assert DEFAULT_XLSX.exists()

    wb = load_workbook(destino, data_only=False)
    assert wb.sheetnames == [
        "Resumo_Executivo",
        "Fluxo_Caixa",
        "Curva_ABC_Estoque",
        "Auditoria_DQ",
    ]

    ws_fluxo = wb["Fluxo_Caixa"]
    assert ws_fluxo["D5"].value == "=B5-C5"
    assert ws_fluxo["E6"].value == "=E5+D6"
    assert ws_fluxo["B17"].value == "=SUM(B5:B16)"

    ws_abc = wb["Curva_ABC_Estoque"]
    assert ws_abc["J5"].value == "=I5/$I$23"
    assert ws_abc["I23"].value == "=SUM(I5:I22)"

    ws_res = wb["Resumo_Executivo"]
    assert ws_res["B5"].value == "=Fluxo_Caixa!B17"
    assert len(ws_res._charts) == 1

    ws_dq = wb["Auditoria_DQ"]
    statuses = [ws_dq.cell(row=r, column=3).value for r in range(5, 12)]
    assert statuses == ["PASS"] * 7


def test_index_html_csp_secoes_e_seguranca_js() -> None:
    html = INDEX_HTML.read_text(encoding="utf-8")
    assert "Content-Security-Policy" in html
    assert "default-src 'self'" in html
    assert "script-src 'self'" in html
    assert "application/ld+json" in html

    for sec in (
        'id="kpis"',
        'id="evolucao"',
        'id="curva-abc"',
        'id="simulador"',
        'id="qualidade-sql"',
    ):
        assert sec in html, f"Seção ausente: {sec}"

    scripts = re.findall(r'<script\s+src="([^"]+)"\s*></script>', html)
    assert scripts == [
        "assets/js/config.js",
        "assets/js/bi_data.js",
        "assets/js/whatif_simulator.js",
        "assets/js/dashboard.js",
    ]

    # Zero JS inline ou handlers on*=
    assert not re.search(r"\son[a-z]+=", html, re.IGNORECASE)
    assert "style=" not in html

    css = CSS_FILE.read_text(encoding="utf-8")
    assert "@import" not in css
    assert "url(" not in css

    proibidos = (
        ".style.",
        "innerHTML",
        "outerHTML",
        "document.write",
        "insertAdjacentHTML",
        "eval(",
        "new Function",
    )
    for arq in JS_DIR.glob("*.js"):
        txt = arq.read_text(encoding="utf-8")
        for termo in proibidos:
            assert termo not in txt, f"Padrão inseguro '{termo}' em {arq.name}"


def test_paridade_exata_python_vs_js_simulador_whatif() -> None:
    if shutil.which("node") is None:
        pytest.skip("Node.js não disponível")

    cenarios = [
        (25071.37, 10744.75, 1708.49, 8450.0, 0.0, 0.0, 0.0),
        (25071.37, 10744.75, 1708.49, 8450.0, 5.0, 20.0, 8.0),
        (50000.0, 28000.0, 4500.0, 9000.0, 0.0, 35.0, 0.0),
        (25071.37, 10744.75, 1708.49, 8450.0, -10.0, 0.0, -15.0),
        (1000.0, 300.0, 50.0, 200.0, 12.5, 10.0, 5.0),
    ]
    esperados = [simular_cenario_operacional(*c) for c in cenarios]

    node_code = (
        "const fs = require('fs'); const vm = require('vm');\n"
        "const sandbox = { window: {}, document: { addEventListener: () => {} }, "
        "Math, Number, Object, String, Boolean, Error, console };\n"
        "vm.runInNewContext(\n"
        "  fs.readFileSync('site/assets/js/whatif_simulator.js','utf8'), sandbox);\n"
        f"const casos = {json.dumps(cenarios)};\n"
        "const sim = sandbox.window.VerticeWhatIf.simularCenarioOperacional;\n"
        "const out = casos.map((c) => sim(...c));\n"
        "console.log(JSON.stringify(out));"
    )
    res = subprocess.run(
        ["node", "-e", node_code],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=True,
    )
    obtidos = json.loads(res.stdout.strip())
    assert obtidos == esperados

"""Testes da Fase 5: workflow GitHub Pages, README final e E2E completo em Node VM."""

from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
PAGES_YML = ROOT / ".github" / "workflows" / "pages.yml"
README = ROOT / "README.md"


def test_workflow_github_pages_valido() -> None:
    assert PAGES_YML.exists()
    conteudo = PAGES_YML.read_text(encoding="utf-8")
    assert "pages: write" in conteudo
    assert "id-token: write" in conteudo
    assert "actions/upload-pages-artifact@v3" in conteudo
    assert "path: site" in conteudo
    assert "actions/deploy-pages@v4" in conteudo


def test_readme_final_documenta_fases_kpis_e_pages() -> None:
    texto = README.read_text(encoding="utf-8")
    for marcador in (
        "F1:",
        "F2:",
        "F3:",
        "F4:",
        "F5:",
        "2.013",
        "2.628",
        "300.856,40",
        "50.017,52",
        "50,3%",
        "7/7 PASS",
        "https://wendellbarbosacosta-cmyk.github.io/fluxo-bi-sql-ops/",
        "vertice_controle_estoque_caixa.xlsx",
        "MEDIDAS_DAX_POWERBI.md",
        "capa_fluxo_bi_1280x769.png",
    ):
        assert marcador in texto, f"Marcador ausente no README.md: {marcador}"


def test_e2e_dashboard_filtros_e_simulador_node_vm() -> None:
    if shutil.which("node") is None:
        pytest.skip("Node.js não disponível")

    script_node = r"""
const fs = require("fs");
const vm = require("vm");
const assert = require("assert");

function makeElement(tag = "div") {
  const listeners = {};
  return {
    tagName: tag.toUpperCase(),
    className: "",
    textContent: "",
    value: "",
    max: 1,
    children: [],
    get options() { return this.children; },
    get selectedOptions() {
      const sel = this.children.find((o) => o.value === this.value);
      return sel ? [sel] : [];
    },
    get firstChild() { return this.children[0] || null; },
    appendChild(child) { this.children.push(child); return child; },
    removeChild(child) {
      const idx = this.children.indexOf(child);
      if (idx >= 0) this.children.splice(idx, 1);
      return child;
    },
    addEventListener(ev, fn) {
      listeners[ev] = listeners[ev] || [];
      listeners[ev].push(fn);
    },
    dispatch(ev) {
      (listeners[ev] || []).forEach((fn) => fn());
    }
  };
}

const selCanal = Object.assign(makeElement("select"), { value: "todos" });
selCanal.appendChild(
  Object.assign(makeElement("option"), { value: "todos", textContent: "Todos" })
);
const selAbc = Object.assign(makeElement("select"), { value: "todas" });
const selRup = Object.assign(makeElement("select"), { value: "todos" });

const elementsById = {
  "filter-canal": selCanal,
  "filter-abc": selAbc,
  "filter-ruptura": selRup,
  "active-scope-label": makeElement("span"),
  "kpi-receita": makeElement("strong"),
  "kpi-pedidos": makeElement("span"),
  "kpi-cmv": makeElement("strong"),
  "kpi-ticket": makeElement("span"),
  "kpi-frete": makeElement("strong"),
  "kpi-frete-pct": makeElement("span"),
  "kpi-margem": makeElement("strong"),
  "kpi-lucro-op": makeElement("span"),
  "kpi-lucro-liq-label": makeElement("span"),
  "kpi-lucro-liq": makeElement("strong"),
  "kpi-margem-liq": makeElement("span"),
  "kpi-ruptura": makeElement("strong"),
  "kpi-ruptura-sub": makeElement("span"),
  "chart-mensal": makeElement("div"),
  "chart-canais": makeElement("div"),
  "caixa-tbody": makeElement("tbody"),
  "caixa-final-badge": makeElement("span"),
  "abc-count": makeElement("span"),
  "abc-tbody": makeElement("tbody"),
  "dq-grid": makeElement("div"),
  "sim-receita": makeElement("input"),
  "sim-cmv": makeElement("input"),
  "sim-frete": makeElement("input"),
  "sim-fixas": makeElement("input"),
  "sim-var-preco": Object.assign(makeElement("input"), { value: "0" }),
  "sim-red-frete": Object.assign(makeElement("input"), { value: "0" }),
  "sim-vol": Object.assign(makeElement("input"), { value: "0" }),
  "sim-lucro-liq": makeElement("strong"),
  "sim-status": makeElement("span"),
  "sim-receita-proj": makeElement("dd"),
  "sim-margem-proj": makeElement("dd"),
  "sim-frete-proj": makeElement("dd"),
  "sim-delta-mes": makeElement("dd"),
  "sim-delta-ano": makeElement("dd"),
  "sim-feedback": makeElement("p"),
  "btn-simular": makeElement("button"),
  "btn-reset-sim": makeElement("button"),
  "preset-conservador": makeElement("button"),
  "preset-otimizar": makeElement("button"),
  "preset-estresse": makeElement("button")
};

const domListeners = [];
const sandbox = {
  window: {},
  document: {
    addEventListener(ev, fn) { if (ev === "DOMContentLoaded") domListeners.push(fn); },
    getElementById(id) { return elementsById[id] || null; },
    createElement(tag) { return makeElement(tag); }
  },
  Math, Number, Object, Array, Set, String, Boolean, Error, parseFloat, console
};
sandbox.window.window = sandbox.window;
sandbox.window.document = sandbox.document;

for (const file of [
  "site/assets/js/config.js",
  "site/assets/js/bi_data.js",
  "site/assets/js/whatif_simulator.js",
  "site/assets/js/dashboard.js"
]) {
  vm.runInNewContext(fs.readFileSync(file, "utf8"), sandbox);
}

domListeners.forEach((fn) => fn());

const optValues = selCanal.options.map((o) => o.value);
assert.ok(optValues.includes("whatsapp"));
assert.ok(optValues.includes("marketplace"));

const baseReceita = elementsById["kpi-receita"].textContent;
const baseCaixaRows = elementsById["caixa-tbody"].children.length;
const baseAbcRows = elementsById["abc-tbody"].children.length;
const dqCards = elementsById["dq-grid"].children.length;
const baseLucroSim = elementsById["sim-lucro-liq"].textContent;

selCanal.value = "whatsapp";
selCanal.dispatch("change");
const waReceita = elementsById["kpi-receita"].textContent;
const waLucroLabel = elementsById["kpi-lucro-liq-label"].textContent;

selCanal.value = "todos";
selAbc.value = "A";
selRup.value = "Crítico";
selAbc.dispatch("change");
const critCount = elementsById["abc-tbody"].children.length;

elementsById["preset-otimizar"].dispatch("click");
const optDelta = elementsById["sim-delta-ano"].textContent;

elementsById["preset-estresse"].dispatch("click");
const stressDelta = elementsById["sim-delta-ano"].textContent;

elementsById["btn-reset-sim"].dispatch("click");
const resetLucro = elementsById["sim-lucro-liq"].textContent;

console.log(JSON.stringify({
  optValues,
  baseReceita,
  baseCaixaRows,
  baseAbcRows,
  dqCards,
  waReceita,
  waLucroLabel,
  critCount,
  baseLucroSim,
  optDelta,
  stressDelta,
  resetLucro
}));
"""
    res = subprocess.run(
        ["node", "-e", script_node],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=True,
    )
    out = json.loads(res.stdout.strip())
    assert out["baseCaixaRows"] == 13
    assert out["baseAbcRows"] == 18
    assert out["dqCards"] == 7
    assert out["critCount"] == 3
    assert out["waReceita"] != out["baseReceita"]
    assert out["waLucroLabel"] == "Lucro Op. Canal"
    assert out["optDelta"].startswith("+")
    assert out["stressDelta"].startswith("-")
    assert out["resetLucro"] == out["baseLucroSim"]

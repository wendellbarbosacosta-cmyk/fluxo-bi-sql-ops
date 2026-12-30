/* Dashboard Executivo Web BI — Vértice Varejo & Fluxo (F3) — DOM 100% seguro */
(function () {
  "use strict";

  function formatarNumero(v) {
    return Number(v || 0).toLocaleString("pt-BR");
  }

  function formatarBrl(v) {
    return Number(v || 0).toLocaleString("pt-BR", {
      style: "currency",
      currency: "BRL",
      minimumFractionDigits: 2,
      maximumFractionDigits: 2
    });
  }

  function formatarBrlCurto(v) {
    const n = Number(v || 0);
    const abs = Math.abs(n);
    const sinal = n < 0 ? "-" : "";
    if (abs >= 1000000) {
      return sinal + "R$ " + (abs / 1000000).toFixed(2).replace(".", ",") + "M";
    }
    if (abs >= 1000) {
      return sinal + "R$ " + (abs / 1000).toFixed(1).replace(".", ",") + " mil";
    }
    return formatarBrl(n);
  }

  function formatarPct(v) {
    return Number(v || 0).toFixed(1).replace(".", ",") + "%";
  }

  function limpar(el) {
    while (el && el.firstChild) {
      el.removeChild(el.firstChild);
    }
  }

  function criarBarra(rotulo, detalhe, valor, maximo, emerald) {
    const row = document.createElement("div");
    row.className = "bar-row";

    const head = document.createElement("div");
    head.className = "bar-head";

    const lbl = document.createElement("strong");
    lbl.textContent = rotulo;

    const meta = document.createElement("span");
    meta.textContent = detalhe;

    head.appendChild(lbl);
    head.appendChild(meta);

    const progress = document.createElement("progress");
    progress.className = emerald ? "bar-progress bar-progress-emerald" : "bar-progress";
    progress.max = Math.max(1, Number(maximo) || 1);
    progress.value = Math.max(0, Number(valor) || 0);

    row.appendChild(head);
    row.appendChild(progress);
    return row;
  }

  function sincronizarOpcoesCanal(selectEl, canais) {
    if (!selectEl || typeof document.createElement !== "function") return;
    const existentes = new Set(
      Array.from(selectEl.options || []).map(function (o) {
        return o.value;
      })
    );
    (canais || []).forEach(function (c) {
      if (!existentes.has(c.codigo)) {
        const opt = document.createElement("option");
        opt.value = c.codigo;
        opt.textContent = c.nome || c.codigo;
        selectEl.appendChild(opt);
        existentes.add(c.codigo);
      }
    });
  }

  function classificarAbcLista(itens) {
    const total = itens.reduce(function (acc, i) {
      return acc + Number(i.receita_brl || 0);
    }, 0);
    const ordenados = itens.slice().sort(function (a, b) {
      if (b.receita_brl !== a.receita_brl) return b.receita_brl - a.receita_brl;
      return String(a.sku).localeCompare(String(b.sku));
    });
    let acum = 0;
    return ordenados.map(function (item, idx) {
      const part = total > 0 ? (Number(item.receita_brl) / total) * 100 : 0;
      const antes = acum;
      acum += part;
      const classe = antes < 80 ? "A" : antes < 95 ? "B" : "C";
      return Object.assign({}, item, {
        rank_receita: idx + 1,
        participacao_pct: part,
        classe_abc: classe
      });
    });
  }

  function renderizar() {
    const data = window.VERTICE_BI_DATA || {};
    const selCanal = document.getElementById("filter-canal");
    const selAbc = document.getElementById("filter-abc");
    const selRuptura = document.getElementById("filter-ruptura");

    sincronizarOpcoesCanal(selCanal, data.canais || []);
    const canal = selCanal ? selCanal.value : "todos";
    const abcFiltro = selAbc ? selAbc.value : "todas";
    const rupturaFiltro = selRuptura ? selRuptura.value : "todos";

    const fixasAnuais = Number((data.kpis || {}).despesas_fixas_brl || 0);

    // Recorte de séries mensais
    const mensal =
      canal === "todos"
        ? data.mensal || []
        : (data.canal_mensal || []).filter(function (m) {
            return m.canal_codigo === canal;
          });

    const pedidos = mensal.reduce(function (s, m) { return s + Number(m.pedidos || 0); }, 0);
    const unidades = mensal.reduce(function (s, m) { return s + Number(m.unidades || 0); }, 0);
    const receita = mensal.reduce(function (s, m) { return s + Number(m.receita_brl || 0); }, 0);
    const cmv = mensal.reduce(function (s, m) { return s + Number(m.cmv_brl || 0); }, 0);
    const frete = mensal.reduce(function (s, m) { return s + Number(m.frete_motoboy_brl || 0); }, 0);
    const lucroOp = receita - cmv - frete;
    const margemBruta = receita > 0 ? (lucroOp / receita) * 100 : 0;
    const ticket = pedidos > 0 ? receita / pedidos : 0;
    const fretePct = receita > 0 ? (frete / receita) * 100 : 0;
    const lucroLiq = canal === "todos" ? lucroOp - fixasAnuais : lucroOp;
    const margemLiq = receita > 0 ? (lucroLiq / receita) * 100 : 0;

    // Recorte de produtos (mantém status_ruptura global calculado no SQLite)
    const mapaGlobal = {};
    (data.produtos_abc || []).forEach(function (p) {
      mapaGlobal[p.sku] = p;
    });

    let produtosBase = data.produtos_abc || [];
    if (canal !== "todos") {
      const filtrados = (data.canal_produto || [])
        .filter(function (p) { return p.canal_codigo === canal; })
        .map(function (p) {
          const g = mapaGlobal[p.sku] || {};
          return Object.assign({}, g, p, {
            cobertura_dias: g.cobertura_dias,
            status_ruptura: g.status_ruptura || "Saudável"
          });
        });
      produtosBase = classificarAbcLista(filtrados);
    }

    const criticos = produtosBase.filter(function (p) { return p.status_ruptura === "Crítico"; }).length;
    const atencao = produtosBase.filter(function (p) { return p.status_ruptura === "Atenção"; }).length;

    const elScope = document.getElementById("active-scope-label");
    if (elScope) {
      const canalTxt = selCanal && selCanal.selectedOptions && selCanal.selectedOptions[0]
        ? selCanal.selectedOptions[0].textContent
        : canal;
      elScope.textContent = "Recorte: " + canalTxt + " · 2026";
    }

    const setTxt = function (id, txt) {
      const el = document.getElementById(id);
      if (el) el.textContent = txt;
    };

    setTxt("kpi-receita", formatarBrlCurto(receita));
    setTxt("kpi-pedidos", formatarNumero(pedidos) + " pedidos · " + formatarNumero(unidades) + " un");
    setTxt("kpi-cmv", formatarBrlCurto(cmv));
    setTxt("kpi-ticket", "Ticket médio: " + formatarBrl(ticket));
    setTxt("kpi-frete", formatarBrlCurto(frete));
    setTxt("kpi-frete-pct", formatarPct(fretePct) + " da receita");
    setTxt("kpi-margem", formatarPct(margemBruta));
    setTxt("kpi-lucro-op", "Lucro op.: " + formatarBrlCurto(lucroOp));
    setTxt("kpi-lucro-liq-label", canal === "todos" ? "Lucro Líquido" : "Lucro Op. Canal");
    setTxt("kpi-lucro-liq", formatarBrlCurto(lucroLiq));
    setTxt(
      "kpi-margem-liq",
      canal === "todos" ? "Margem líq.: " + formatarPct(margemLiq) : "Margem op. canal: " + formatarPct(margemLiq)
    );
    setTxt("kpi-ruptura", formatarNumero(criticos + atencao));
    setTxt("kpi-ruptura-sub", criticos + " crítico(s) · " + atencao + " atenção");

    // Gráfico mensal
    const chartMensal = document.getElementById("chart-mensal");
    if (chartMensal) {
      limpar(chartMensal);
      const maxRec = Math.max(
        1,
        mensal.reduce(function (m, x) { return Math.max(m, Number(x.receita_brl || 0)); }, 0)
      );
      mensal.forEach(function (m) {
        const detalhe =
          formatarBrlCurto(m.receita_brl) + " · " + formatarNumero(m.pedidos) + " ped.";
        chartMensal.appendChild(criarBarra(m.mes_nome, detalhe, m.receita_brl, maxRec, false));
      });
    }

    // Gráfico canais
    const chartCanais = document.getElementById("chart-canais");
    if (chartCanais) {
      limpar(chartCanais);
      const canais = data.canais || [];
      const maxCan = Math.max(
        1,
        canais.reduce(function (m, c) { return Math.max(m, Number(c.receita_brl || 0)); }, 0)
      );
      canais.forEach(function (c) {
        const detalhe =
          formatarBrlCurto(c.receita_brl) + " · " + formatarPct(c.margem_operacional_pct);
        chartCanais.appendChild(criarBarra(c.nome, detalhe, c.receita_brl, maxCan, true));
      });
    }

    // Tabela Fluxo de Caixa (consolidado anual)
    const caixaTbody = document.getElementById("caixa-tbody");
    const fluxo = data.fluxo_caixa_mensal || [];
    if (caixaTbody) {
      limpar(caixaTbody);
      fluxo.forEach(function (f) {
        const tr = document.createElement("tr");
        [
          f.mes_nome,
          formatarBrl(f.entradas_brl),
          formatarBrl(f.saidas_brl),
          formatarBrl(f.saldo_mensal_brl),
          formatarBrl(f.saldo_acumulado_brl)
        ].forEach(function (txt) {
          const td = document.createElement("td");
          td.textContent = txt;
          tr.appendChild(td);
        });
        caixaTbody.appendChild(tr);
      });
      if (fluxo.length > 0) {
        const totEnt = fluxo.reduce(function (s, f) { return s + Number(f.entradas_brl || 0); }, 0);
        const totSai = fluxo.reduce(function (s, f) { return s + Number(f.saidas_brl || 0); }, 0);
        const totSal = fluxo[fluxo.length - 1].saldo_acumulado_brl;
        const trTot = document.createElement("tr");
        trTot.className = "row-total";
        [
          "TOTAL 2026",
          formatarBrl(totEnt),
          formatarBrl(totSai),
          formatarBrl(totEnt - totSai),
          formatarBrl(totSal)
        ].forEach(function (txt) {
          const td = document.createElement("td");
          td.textContent = txt;
          trTot.appendChild(td);
        });
        caixaTbody.appendChild(trTot);
        setTxt("caixa-final-badge", "Saldo final: " + formatarBrl(totSal));
      }
    }

    // Tabela Curva ABC
    const abcFiltrados = produtosBase.filter(function (p) {
      const okAbc = abcFiltro === "todas" || p.classe_abc === abcFiltro;
      const okRup = rupturaFiltro === "todos" || p.status_ruptura === rupturaFiltro;
      return okAbc && okRup;
    });
    setTxt("abc-count", abcFiltrados.length + " SKU(s) exibido(s)");

    const abcTbody = document.getElementById("abc-tbody");
    if (abcTbody) {
      limpar(abcTbody);
      abcFiltrados.forEach(function (p) {
        const tr = document.createElement("tr");
        [
          "#" + p.rank_receita,
          p.sku,
          p.nome,
          p.categoria,
          formatarNumero(p.unidades_vendidas),
          formatarBrl(p.receita_brl),
          formatarPct(p.participacao_pct)
        ].forEach(function (txt) {
          const td = document.createElement("td");
          td.textContent = txt;
          tr.appendChild(td);
        });

        const tdCls = document.createElement("td");
        const bCls = document.createElement("span");
        bCls.className =
          p.classe_abc === "A"
            ? "abc-badge abc-a"
            : p.classe_abc === "B"
              ? "abc-badge abc-b"
              : "abc-badge abc-c";
        bCls.textContent = p.classe_abc;
        tdCls.appendChild(bCls);
        tr.appendChild(tdCls);

        const tdEst = document.createElement("td");
        tdEst.textContent = formatarNumero(p.estoque_atual) + " un";
        tr.appendChild(tdEst);

        const tdCob = document.createElement("td");
        tdCob.textContent =
          p.cobertura_dias !== null && p.cobertura_dias !== undefined
            ? Number(p.cobertura_dias).toFixed(1).replace(".", ",") + " d"
            : "—";
        tr.appendChild(tdCob);

        const tdRisk = document.createElement("td");
        const bRisk = document.createElement("span");
        bRisk.className =
          p.status_ruptura === "Crítico"
            ? "risk-badge risk-critico"
            : p.status_ruptura === "Atenção"
              ? "risk-badge risk-atencao"
              : "risk-badge risk-saudavel";
        bRisk.textContent = p.status_ruptura;
        tdRisk.appendChild(bRisk);
        tr.appendChild(tdRisk);
        abcTbody.appendChild(tr);
      });
    }

    // Auditoria DQ
    const dqGrid = document.getElementById("dq-grid");
    if (dqGrid) {
      limpar(dqGrid);
      (data.dq_report || []).forEach(function (r) {
        const card = document.createElement("article");
        card.className = "dq-card";

        const head = document.createElement("div");
        head.className = "dq-card-head";

        const cod = document.createElement("strong");
        cod.textContent = r.codigo;

        const st = document.createElement("span");
        st.className = r.status === "PASS" ? "status-pill status-ok" : "status-pill status-danger";
        st.textContent = r.status;

        head.appendChild(cod);
        head.appendChild(st);

        const regra = document.createElement("p");
        regra.textContent = r.regra;

        const det = document.createElement("p");
        det.textContent = r.detalhe;

        card.appendChild(head);
        card.appendChild(regra);
        card.appendChild(det);
        dqGrid.appendChild(card);
      });
    }
  }

  window.VerticeDashboard = Object.freeze({
    renderizar: renderizar,
    classificarAbcLista: classificarAbcLista
  });

  document.addEventListener("DOMContentLoaded", function () {
    ["filter-canal", "filter-abc", "filter-ruptura"].forEach(function (id) {
      const el = document.getElementById(id);
      if (el) el.addEventListener("change", renderizar);
    });
    renderizar();
  });
})();

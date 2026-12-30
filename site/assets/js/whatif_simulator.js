/* Simulador What-If de Margem, Frete & Volume (F3) — paridade com src/kpi_engine.py */
(function () {
  "use strict";

  function roundHalfToEven(n, casas) {
    const fator = Math.pow(10, casas);
    const scaled = n * fator;
    const floor = Math.floor(scaled);
    const diff = scaled - floor;
    if (Math.abs(diff - 0.5) < 1e-12) {
      return (floor % 2 === 0 ? floor : floor + 1) / fator;
    }
    return Math.round(scaled) / fator;
  }

  function validarNumero(valor, nome, minimo, maximo, estritoMin) {
    if (typeof valor === "boolean" || typeof valor !== "number" || !Number.isFinite(valor)) {
      throw new Error(nome + " deve ser numérico.");
    }
    if (estritoMin) {
      if (valor <= minimo || valor > maximo) {
        throw new Error(nome + " deve estar em (" + minimo + ", " + maximo + "].");
      }
    } else if (valor < minimo || valor > maximo) {
      throw new Error(nome + " deve estar entre " + minimo + " e " + maximo + ".");
    }
    return valor;
  }

  function simularCenarioOperacional(
    receitaBaseBrl,
    custoMercadoriaBrl,
    custoFreteMotoboyBrl,
    despesasFixasBrl,
    variacaoPrecoPct,
    reducaoFretePct,
    ganhoVolumePct
  ) {
    const recBase = validarNumero(receitaBaseBrl, "receita_base_brl", 0.0, 100000000.0, true);
    const cmvBase = validarNumero(custoMercadoriaBrl, "custo_mercadoria_brl", 0.0, 100000000.0, false);
    const freteBase = validarNumero(
      custoFreteMotoboyBrl,
      "custo_frete_motoboy_brl",
      0.0,
      50000000.0,
      false
    );
    const fixas = validarNumero(despesasFixasBrl, "despesas_fixas_brl", 0.0, 50000000.0, false);
    const varPreco = validarNumero(
      variacaoPrecoPct === undefined ? 0.0 : variacaoPrecoPct,
      "variacao_preco_pct",
      -25.0,
      40.0,
      false
    );
    const redFrete = validarNumero(
      reducaoFretePct === undefined ? 0.0 : reducaoFretePct,
      "reducao_frete_pct",
      0.0,
      60.0,
      false
    );
    const ganhoVol = validarNumero(
      ganhoVolumePct === undefined ? 0.0 : ganhoVolumePct,
      "ganho_volume_pct",
      -30.0,
      60.0,
      false
    );

    const fatorVol = 1.0 + ganhoVol / 100.0;
    const fatorPreco = 1.0 + varPreco / 100.0;

    const receitaProj = recBase * fatorVol * fatorPreco;
    const cmvProj = cmvBase * fatorVol;
    const freteProj = freteBase * fatorVol * (1.0 - redFrete / 100.0);
    const lucroBrutoProj = receitaProj - cmvProj - freteProj;
    const margemBrutaPct = (lucroBrutoProj / receitaProj) * 100.0;

    const lucroLiqBase = recBase - cmvBase - freteBase - fixas;
    const lucroLiqProj = lucroBrutoProj - fixas;
    const deltaMensal = lucroLiqProj - lucroLiqBase;
    const deltaAnual = deltaMensal * 12.0;

    let status = "Saudável";
    if (lucroLiqProj < 0) {
      status = "Prejuízo";
    } else if (margemBrutaPct < 20.0) {
      status = "Atenção";
    }

    return {
      receita_base_brl: roundHalfToEven(recBase, 2),
      receita_projetada_brl: roundHalfToEven(receitaProj, 2),
      cmv_projetado_brl: roundHalfToEven(cmvProj, 2),
      frete_projetado_brl: roundHalfToEven(freteProj, 2),
      despesas_fixas_brl: roundHalfToEven(fixas, 2),
      margem_bruta_pct: roundHalfToEven(margemBrutaPct, 1),
      lucro_liquido_base_brl: roundHalfToEven(lucroLiqBase, 2),
      lucro_liquido_projetado_brl: roundHalfToEven(lucroLiqProj, 2),
      delta_mensal_brl: roundHalfToEven(deltaMensal, 2),
      delta_anual_brl: roundHalfToEven(deltaAnual, 2),
      status_operacional: status
    };
  }

  function formatarBrl(valor) {
    return Number(valor || 0).toLocaleString("pt-BR", {
      style: "currency",
      currency: "BRL",
      minimumFractionDigits: 2,
      maximumFractionDigits: 2
    });
  }

  function formatarPct(valor) {
    return Number(valor || 0).toFixed(1).replace(".", ",") + "%";
  }

  function getBaseline() {
    const data = window.VERTICE_BI_DATA || {};
    return (
      data.whatif_baseline_mensal || {
        receita_base_brl: 25000,
        custo_mercadoria_brl: 11000,
        custo_frete_motoboy_brl: 1700,
        despesas_fixas_brl: 8450
      }
    );
  }

  function preencherBase() {
    const b = getBaseline();
    const ids = {
      "sim-receita": b.receita_base_brl,
      "sim-cmv": b.custo_mercadoria_brl,
      "sim-frete": b.custo_frete_motoboy_brl,
      "sim-fixas": b.despesas_fixas_brl,
      "sim-var-preco": 0,
      "sim-red-frete": 0,
      "sim-vol": 0
    };
    Object.keys(ids).forEach(function (id) {
      const el = document.getElementById(id);
      if (el) el.value = String(ids[id]);
    });
  }

  function recalcular() {
    const feedback = document.getElementById("sim-feedback");
    const elRec = document.getElementById("sim-receita");
    const elCmv = document.getElementById("sim-cmv");
    const elFrete = document.getElementById("sim-frete");
    const elFixas = document.getElementById("sim-fixas");
    const elVar = document.getElementById("sim-var-preco");
    const elRed = document.getElementById("sim-red-frete");
    const elVol = document.getElementById("sim-vol");
    if (!elRec || !elCmv || !elFrete || !elFixas || !elVar || !elRed || !elVol) {
      return null;
    }

    try {
      const res = simularCenarioOperacional(
        parseFloat(elRec.value),
        parseFloat(elCmv.value),
        parseFloat(elFrete.value),
        parseFloat(elFixas.value),
        parseFloat(elVar.value),
        parseFloat(elRed.value),
        parseFloat(elVol.value)
      );

      const elLucro = document.getElementById("sim-lucro-liq");
      const elStatus = document.getElementById("sim-status");
      const elRecProj = document.getElementById("sim-receita-proj");
      const elMargem = document.getElementById("sim-margem-proj");
      const elFreteProj = document.getElementById("sim-frete-proj");
      const elDeltaMes = document.getElementById("sim-delta-mes");
      const elDeltaAno = document.getElementById("sim-delta-ano");

      if (elLucro) elLucro.textContent = formatarBrl(res.lucro_liquido_projetado_brl);
      if (elRecProj) elRecProj.textContent = formatarBrl(res.receita_projetada_brl);
      if (elMargem) elMargem.textContent = formatarPct(res.margem_bruta_pct);
      if (elFreteProj) elFreteProj.textContent = formatarBrl(res.frete_projetado_brl);
      if (elDeltaMes) {
        const sinal = res.delta_mensal_brl > 0 ? "+" : "";
        elDeltaMes.textContent = sinal + formatarBrl(res.delta_mensal_brl);
      }
      if (elDeltaAno) {
        const sinalA = res.delta_anual_brl > 0 ? "+" : "";
        elDeltaAno.textContent = sinalA + formatarBrl(res.delta_anual_brl);
      }
      if (elStatus) {
        elStatus.textContent = res.status_operacional;
        elStatus.className =
          res.status_operacional === "Prejuízo"
            ? "status-pill status-danger"
            : res.status_operacional === "Atenção"
              ? "status-pill status-warn"
              : "status-pill status-ok";
      }
      if (feedback) {
        feedback.textContent = "";
        feedback.className = "sim-feedback";
      }
      return res;
    } catch (err) {
      if (feedback) {
        feedback.textContent = err.message || "Verifique os valores informados.";
        feedback.className = "sim-feedback is-error";
      }
      return null;
    }
  }

  function aplicarPreset(varPreco, redFrete, ganhoVol) {
    const elVar = document.getElementById("sim-var-preco");
    const elRed = document.getElementById("sim-red-frete");
    const elVol = document.getElementById("sim-vol");
    if (elVar) elVar.value = String(varPreco);
    if (elRed) elRed.value = String(redFrete);
    if (elVol) elVol.value = String(ganhoVol);
    return recalcular();
  }

  window.VerticeWhatIf = Object.freeze({
    simularCenarioOperacional: simularCenarioOperacional,
    roundHalfToEven: roundHalfToEven,
    recalcular: recalcular,
    aplicarPreset: aplicarPreset
  });

  document.addEventListener("DOMContentLoaded", function () {
    preencherBase();
    recalcular();

    const btnSim = document.getElementById("btn-simular");
    const btnReset = document.getElementById("btn-reset-sim");
    const btnCons = document.getElementById("preset-conservador");
    const btnOtim = document.getElementById("preset-otimizar");
    const btnStress = document.getElementById("preset-estresse");

    if (btnSim) btnSim.addEventListener("click", recalcular);
    if (btnReset) {
      btnReset.addEventListener("click", function () {
        preencherBase();
        recalcular();
      });
    }
    if (btnCons) {
      btnCons.addEventListener("click", function () {
        preencherBase();
        aplicarPreset(0, 0, 0);
      });
    }
    if (btnOtim) {
      btnOtim.addEventListener("click", function () {
        preencherBase();
        aplicarPreset(5, 20, 8);
      });
    }
    if (btnStress) {
      btnStress.addEventListener("click", function () {
        preencherBase();
        aplicarPreset(-10, 0, -15);
      });
    }
  });
})();

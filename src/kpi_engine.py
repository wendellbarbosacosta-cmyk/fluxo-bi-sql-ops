"""Motor determinístico de KPIs, Curva ABC, ruptura e Simulador What-If."""

from __future__ import annotations

import math
from collections.abc import Iterable
from decimal import ROUND_HALF_EVEN, Decimal
from typing import Any


def _round_half_even(valor: float, casas: int) -> float:
    """Arredondamento decimal half-to-even (paridade exata com whatif_simulator.js)."""
    exp = Decimal("1").scaleb(-casas)
    return float(Decimal(f"{valor:.10f}").quantize(exp, rounding=ROUND_HALF_EVEN))


def _validar_numero(
    valor: Any,
    nome: str,
    minimo: float,
    maximo: float,
    *,
    estrito_min: bool = False,
    inteiro: bool = False,
) -> float | int:
    if isinstance(valor, bool) or not isinstance(valor, (int, float)):
        raise ValueError(f"{nome} deve ser numérico.")
    if not math.isfinite(valor):
        raise ValueError(f"{nome} deve ser finito.")
    if inteiro and not isinstance(valor, int):
        raise ValueError(f"{nome} deve ser inteiro.")
    if estrito_min:
        if valor <= minimo or valor > maximo:
            raise ValueError(f"{nome} deve estar em ({minimo}, {maximo}].")
    elif valor < minimo or valor > maximo:
        raise ValueError(f"{nome} deve estar entre {minimo} e {maximo}.")
    return int(valor) if inteiro else float(valor)


def classificar_curva_abc(itens_receita: Iterable[dict[str, Any]]) -> list[dict[str, Any]]:
    """Classifica itens por receita decrescente nas classes A (<=80%), B (<=95%) e C (>95%)."""
    registros: list[dict[str, Any]] = []
    for item in itens_receita:
        if not isinstance(item, dict):
            raise ValueError("Cada item da Curva ABC deve ser um dicionário.")
        chave = str(item.get("sku") or item.get("nome") or "").strip()
        if not chave:
            raise ValueError("Cada item da Curva ABC precisa de 'sku' ou 'nome'.")
        receita = _validar_numero(
            item.get("receita_brl"),
            f"receita_brl ({chave})",
            0.0,
            1_000_000_000.0,
        )
        registros.append({**item, "chave": chave, "receita_brl": float(receita)})

    if not registros:
        return []

    total = sum(r["receita_brl"] for r in registros)
    if total <= 0:
        raise ValueError("A receita total para Curva ABC deve ser maior que zero.")

    ordenados = sorted(registros, key=lambda r: (-r["receita_brl"], r["chave"]))
    acumulado_pct = 0.0
    resultado: list[dict[str, Any]] = []
    for reg in ordenados:
        participacao = (reg["receita_brl"] / total) * 100.0
        acumulado_antes = acumulado_pct
        acumulado_pct += participacao

        if acumulado_antes < 80.0:
            classe = "A"
        elif acumulado_antes < 95.0:
            classe = "B"
        else:
            classe = "C"

        resultado.append(
            {
                **{k: v for k, v in reg.items() if k != "chave"},
                "participacao_pct": round(participacao, 2),
                "acumulado_pct": round(min(acumulado_pct, 100.0), 2),
                "classe_abc": classe,
            }
        )
    return resultado


def avaliar_risco_ruptura(
    estoque_atual: int,
    giro_diario_medio: float,
    lead_time_dias: int,
) -> dict[str, Any]:
    """Avalia dias de cobertura de estoque e risco de ruptura frente ao lead time."""
    estoque = _validar_numero(estoque_atual, "estoque_atual", 0, 1_000_000, inteiro=True)
    giro = _validar_numero(giro_diario_medio, "giro_diario_medio", 0.0, 100_000.0)
    lead = _validar_numero(lead_time_dias, "lead_time_dias", 1, 365, inteiro=True)

    if giro == 0.0:
        return {
            "estoque_atual": estoque,
            "giro_diario_medio": 0.0,
            "lead_time_dias": lead,
            "cobertura_dias": None,
            "status_ruptura": "Sem Giro" if estoque > 0 else "Crítico",
        }

    cobertura = estoque / giro
    if estoque == 0 or cobertura <= lead:
        status = "Crítico"
    elif cobertura <= lead * 2.0:
        status = "Atenção"
    else:
        status = "Saudável"

    return {
        "estoque_atual": estoque,
        "giro_diario_medio": round(giro, 2),
        "lead_time_dias": lead,
        "cobertura_dias": round(cobertura, 1),
        "status_ruptura": status,
    }


def simular_cenario_operacional(
    receita_base_brl: float,
    custo_mercadoria_brl: float,
    custo_frete_motoboy_brl: float,
    despesas_fixas_brl: float,
    variacao_preco_pct: float = 0.0,
    reducao_frete_pct: float = 0.0,
    ganho_volume_pct: float = 0.0,
) -> dict[str, Any]:
    """Simula impacto mensal e anual de ajustes de preço, frete/motoboy e volume."""
    rec_base = float(
        _validar_numero(receita_base_brl, "receita_base_brl", 0.0, 100_000_000.0, estrito_min=True)
    )
    cmv_base = float(
        _validar_numero(custo_mercadoria_brl, "custo_mercadoria_brl", 0.0, 100_000_000.0)
    )
    frete_base = float(
        _validar_numero(custo_frete_motoboy_brl, "custo_frete_motoboy_brl", 0.0, 50_000_000.0)
    )
    fixas = float(_validar_numero(despesas_fixas_brl, "despesas_fixas_brl", 0.0, 50_000_000.0))
    var_preco = float(_validar_numero(variacao_preco_pct, "variacao_preco_pct", -25.0, 40.0))
    red_frete = float(_validar_numero(reducao_frete_pct, "reducao_frete_pct", 0.0, 60.0))
    ganho_vol = float(_validar_numero(ganho_volume_pct, "ganho_volume_pct", -30.0, 60.0))

    fator_vol = 1.0 + ganho_vol / 100.0
    fator_preco = 1.0 + var_preco / 100.0

    receita_proj = rec_base * fator_vol * fator_preco
    cmv_proj = cmv_base * fator_vol
    frete_proj = frete_base * fator_vol * (1.0 - red_frete / 100.0)
    lucro_bruto_proj = receita_proj - cmv_proj - frete_proj
    margem_bruta_pct = (lucro_bruto_proj / receita_proj) * 100.0

    lucro_liq_base = rec_base - cmv_base - frete_base - fixas
    lucro_liq_proj = lucro_bruto_proj - fixas
    delta_mensal = lucro_liq_proj - lucro_liq_base
    delta_anual = delta_mensal * 12.0

    if lucro_liq_proj < 0:
        status = "Prejuízo"
    elif margem_bruta_pct < 20.0:
        status = "Atenção"
    else:
        status = "Saudável"

    return {
        "receita_base_brl": _round_half_even(rec_base, 2),
        "receita_projetada_brl": _round_half_even(receita_proj, 2),
        "cmv_projetado_brl": _round_half_even(cmv_proj, 2),
        "frete_projetado_brl": _round_half_even(frete_proj, 2),
        "despesas_fixas_brl": _round_half_even(fixas, 2),
        "margem_bruta_pct": _round_half_even(margem_bruta_pct, 1),
        "lucro_liquido_base_brl": _round_half_even(lucro_liq_base, 2),
        "lucro_liquido_projetado_brl": _round_half_even(lucro_liq_proj, 2),
        "delta_mensal_brl": _round_half_even(delta_mensal, 2),
        "delta_anual_brl": _round_half_even(delta_anual, 2),
        "status_operacional": status,
    }

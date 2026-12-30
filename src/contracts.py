"""Contratos de dados, sanitização anti-XSS/Formula Injection e validadores Star Schema."""

from __future__ import annotations

import html
import re
from typing import Any

_SCRIPT_STYLE_RE = re.compile(r"<(script|style)\b[^>]*>.*?</\1>", re.IGNORECASE | re.DOTALL)
_TAG_RE = re.compile(r"<[^>]+>")
_CTRL_RE = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")
_WS_RE = re.compile(r"\s+")
_FORMULA_PREFIX_RE = re.compile(r"^[=+\-@\t\r]")
_DATA_2026_RE = re.compile(r"^2026-(0[1-9]|1[0-2])-(0[1-9]|[12]\d|3[01])$")

FORMAS_PAGAMENTO_VALIDAS = frozenset({"Pix", "Crédito", "Débito", "Dinheiro"})
TIPOS_CAIXA_VALIDOS = frozenset({"Entrada", "Saída"})


def sanitizar_texto(valor: Any, max_len: int = 300) -> str:
    """Remove HTML, scripts/styles, caracteres de controle e normaliza espaços."""
    if not isinstance(valor, str):
        return ""
    texto = html.unescape(valor)
    texto = _SCRIPT_STYLE_RE.sub(" ", texto)
    texto = _TAG_RE.sub(" ", texto)
    texto = _CTRL_RE.sub("", texto)
    texto = _WS_RE.sub(" ", texto).strip()
    return texto[:max_len]


def sanitizar_celula_excel(valor: Any, max_len: int = 300) -> str:
    """Sanitiza texto e neutraliza Formula Injection para exportações Excel/Sheets."""
    limpo = sanitizar_texto(valor, max_len=max_len)
    if limpo and _FORMULA_PREFIX_RE.match(limpo):
        return "'" + limpo
    return limpo


def _validar_int(valor: Any, nome: str, minimo: int, maximo: int | None = None) -> int:
    if isinstance(valor, bool) or not isinstance(valor, int):
        raise ValueError(f"{nome} deve ser um inteiro.")
    if valor < minimo or (maximo is not None and valor > maximo):
        raise ValueError(f"{nome} fora da faixa permitida.")
    return valor


def _validar_float(valor: Any, nome: str, minimo: float, *, estrito_min: bool = False) -> float:
    if isinstance(valor, bool) or not isinstance(valor, (int, float)):
        raise ValueError(f"{nome} deve ser numérico.")
    num = float(valor)
    if (estrito_min and num <= minimo) or (not estrito_min and num < minimo):
        raise ValueError(f"{nome} inválido: {num}.")
    return round(num, 2)


def _validar_data_2026(valor: Any) -> str:
    if not isinstance(valor, str) or not _DATA_2026_RE.match(valor.strip()):
        raise ValueError("data_iso deve estar no formato YYYY-MM-DD dentro de 2026.")
    return valor.strip()


def validar_produto(registro: dict[str, Any]) -> dict[str, Any]:
    """Valida e sanitiza um registro destinado a dim_produtos."""
    if not isinstance(registro, dict):
        raise ValueError("Produto deve ser um dicionário.")
    produto_id = _validar_int(registro.get("produto_id"), "produto_id", 1)
    sku = sanitizar_celula_excel(registro.get("sku", ""), 32)
    nome = sanitizar_celula_excel(registro.get("nome", ""), 120)
    categoria = sanitizar_celula_excel(registro.get("categoria", ""), 60)
    if not sku or len(nome) < 2 or len(categoria) < 2:
        raise ValueError("sku, nome e categoria são obrigatórios em dim_produtos.")

    custo = _validar_float(
        registro.get("custo_unitario_brl"), "custo_unitario_brl", 0.0, estrito_min=True
    )
    preco = _validar_float(
        registro.get("preco_venda_brl"), "preco_venda_brl", 0.0, estrito_min=True
    )
    if preco <= custo:
        raise ValueError("preco_venda_brl deve ser maior que custo_unitario_brl.")

    estoque_atual = _validar_int(registro.get("estoque_atual"), "estoque_atual", 0)
    estoque_minimo = _validar_int(registro.get("estoque_minimo"), "estoque_minimo", 0)
    lead_time = _validar_int(registro.get("lead_time_dias"), "lead_time_dias", 1, 365)

    return {
        "produto_id": produto_id,
        "sku": sku,
        "nome": nome,
        "categoria": categoria,
        "custo_unitario_brl": custo,
        "preco_venda_brl": preco,
        "estoque_atual": estoque_atual,
        "estoque_minimo": estoque_minimo,
        "lead_time_dias": lead_time,
    }


def validar_venda(registro: dict[str, Any]) -> dict[str, Any]:
    """Valida e calcula receita/lucro operacional para um registro de fato_vendas."""
    if not isinstance(registro, dict):
        raise ValueError("Venda deve ser um dicionário.")
    data_iso = _validar_data_2026(registro.get("data_iso"))
    produto_id = _validar_int(registro.get("produto_id"), "produto_id", 1)
    canal_id = _validar_int(registro.get("canal_id"), "canal_id", 1)
    quantidade = _validar_int(registro.get("quantidade"), "quantidade", 1)
    preco = _validar_float(
        registro.get("preco_unitario_brl"), "preco_unitario_brl", 0.0, estrito_min=True
    )
    custo = _validar_float(
        registro.get("custo_unitario_brl"), "custo_unitario_brl", 0.0, estrito_min=True
    )
    frete = _validar_float(registro.get("frete_motoboy_brl"), "frete_motoboy_brl", 0.0)
    pagamento = sanitizar_texto(registro.get("forma_pagamento", ""), 20)
    if pagamento not in FORMAS_PAGAMENTO_VALIDAS:
        raise ValueError(f"forma_pagamento inválida: {pagamento}.")

    receita_bruta = round(quantidade * preco, 2)
    lucro_op = round(receita_bruta - (quantidade * custo) - frete, 2)

    return {
        "data_iso": data_iso,
        "produto_id": produto_id,
        "canal_id": canal_id,
        "quantidade": quantidade,
        "preco_unitario_brl": preco,
        "custo_unitario_brl": custo,
        "frete_motoboy_brl": frete,
        "forma_pagamento": pagamento,
        "receita_bruta_brl": receita_bruta,
        "lucro_operacional_brl": lucro_op,
    }


def validar_despesa_caixa(registro: dict[str, Any]) -> dict[str, Any]:
    """Valida e sanitiza um lançamento de fato_despesas_caixa."""
    if not isinstance(registro, dict):
        raise ValueError("Lançamento de caixa deve ser um dicionário.")
    data_iso = _validar_data_2026(registro.get("data_iso"))
    tipo = sanitizar_texto(registro.get("tipo", ""), 20)
    if tipo not in TIPOS_CAIXA_VALIDOS:
        raise ValueError(f"tipo de caixa inválido: {tipo}.")
    categoria = sanitizar_celula_excel(registro.get("categoria", ""), 60)
    descricao = sanitizar_celula_excel(registro.get("descricao", ""), 200)
    if len(categoria) < 2 or len(descricao) < 2:
        raise ValueError("categoria e descricao são obrigatórias.")
    valor = _validar_float(registro.get("valor_brl"), "valor_brl", 0.0, estrito_min=True)

    origem = registro.get("origem_venda_id")
    if origem is not None:
        origem = _validar_int(origem, "origem_venda_id", 1)

    return {
        "data_iso": data_iso,
        "tipo": tipo,
        "categoria": categoria,
        "descricao": descricao,
        "valor_brl": valor,
        "origem_venda_id": origem,
    }

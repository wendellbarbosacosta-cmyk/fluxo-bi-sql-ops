# Medidas DAX & Modelo Power BI — Vértice Varejo & Fluxo

Guia pronto para conectar o banco Star Schema **`data/vertice_varejo.db`** (via ODBC/SQLite) ao **Power BI Desktop**. *(As planilhas `outputs/vertice_controle_estoque_caixa.xlsx` e `outputs/csv/*.csv` trazem as visões já agregadas das 6 views SQL para consumo rápido.)*

---

## 1. Relacionamentos Star Schema (evitando caminho ambíguo)

```text
dim_calendario[data_iso] (1) ──→ (N) fato_vendas[data_iso]                  [ATIVO]
dim_calendario[data_iso] (1) ──→ (N) fato_despesas_caixa[data_iso]          [ATIVO]
dim_produtos[produto_id] (1) ──→ (N) fato_vendas[produto_id]                [ATIVO]
dim_canais[canal_id]     (1) ──→ (N) fato_vendas[canal_id]                  [ATIVO]
fato_vendas[venda_id]    (1) ──→ (0..1) fato_despesas_caixa[origem_venda_id] [INATIVO — usar USERELATIONSHIP]
```

> Manter `fato_vendas → fato_despesas_caixa` **inativo** evita o ciclo ambíguo `dim_calendario → fato_vendas → fato_despesas_caixa` no Power BI.

---

## 2. Medidas DAX Executivas (paridade exata com Python / JS)

```dax
Receita Bruta =
SUM(fato_vendas[receita_bruta_brl])

CMV Total =
SUMX(
    fato_vendas,
    fato_vendas[quantidade] * fato_vendas[custo_unitario_brl]
)

Frete Motoboy =
SUM(fato_vendas[frete_motoboy_brl])

Lucro Operacional =
[Receita Bruta] - [CMV Total] - [Frete Motoboy]

Margem Bruta % =
DIVIDE([Lucro Operacional], [Receita Bruta], 0)

Ticket Medio =
DIVIDE([Receita Bruta], COUNTROWS(fato_vendas), 0)

Entradas Caixa =
CALCULATE(
    SUM(fato_despesas_caixa[valor_brl]),
    fato_despesas_caixa[tipo] = "Entrada"
)

Saidas Caixa =
CALCULATE(
    SUM(fato_despesas_caixa[valor_brl]),
    fato_despesas_caixa[tipo] = "Saída"
)

Saldo Mensal Caixa =
[Entradas Caixa] - [Saidas Caixa]

Saldo Acumulado YTD =
TOTALYTD([Saldo Mensal Caixa], dim_calendario[data_iso])

Curva ABC Acumulada Antes % =
VAR ReceitaProduto = [Receita Bruta]
VAR SkuAtual = SELECTEDVALUE(dim_produtos[sku])
VAR ReceitaTotal =
    CALCULATE([Receita Bruta], ALLSELECTED(dim_produtos))
VAR ReceitaAnterior =
    SUMX(
        FILTER(
            ALLSELECTED(dim_produtos),
            [Receita Bruta] > ReceitaProduto
                || ([Receita Bruta] = ReceitaProduto && dim_produtos[sku] < SkuAtual)
        ),
        [Receita Bruta]
    )
RETURN
    DIVIDE(ReceitaAnterior, ReceitaTotal, 0)

Curva ABC % =
VAR ReceitaProduto = [Receita Bruta]
VAR ReceitaTotal =
    CALCULATE([Receita Bruta], ALLSELECTED(dim_produtos))
RETURN
    [Curva ABC Acumulada Antes %] + DIVIDE(ReceitaProduto, ReceitaTotal, 0)

Classe ABC =
VAR AcumAntes = [Curva ABC Acumulada Antes %]
RETURN
    SWITCH(
        TRUE(),
        AcumAntes < 0.80, "A",
        AcumAntes < 0.95, "B",
        "C"
    )

Cobertura Estoque (Dias) =
IF(
    HASONEVALUE(dim_produtos[produto_id]),
    VAR EstoqueAtual = SELECTEDVALUE(dim_produtos[estoque_atual])
    VAR GiroDiario = DIVIDE(SUM(fato_vendas[quantidade]), 365, 0)
    RETURN
        IF(GiroDiario = 0, BLANK(), DIVIDE(EstoqueAtual, GiroDiario)),
    BLANK()
)
```

---

## 3. Regras de Visualização e Conferência

- **Cores do tema:** Grafite `#111827`, Azul Cobalto `#1D4ED8`, Esmeralda `#059669`, Âmbar `#D97706`, Vermelho `#DC2626`.
- **Formatação condicional de risco:** `Crítico` (vermelho `#DC2626`), `Atenção` (âmbar `#D97706`), `Saudável` (esmeralda `#059669`).
- **Validação rápida (`seed=42`):** `[Receita Bruta]` = **`R$ 300.856,40`** e distribuição **`Classe ABC`** = **`A: 7 · B: 5 · C: 6`** (exata paridade com Python, JS, CSV e Excel).

# Medidas DAX & Modelo Power BI — Vértice Varejo & Fluxo

Guia pronto para conectar o workbook `outputs/vertice_controle_estoque_caixa.xlsx` ou os CSVs em `outputs/csv/` ao **Power BI Desktop**.

---

## 1. Relacionamentos Star Schema (1 → N, filtro único)

```text
dim_calendario[data_iso] (1) ──→ (N) fato_vendas[data_iso]
dim_calendario[data_iso] (1) ──→ (N) fato_despesas_caixa[data_iso]
dim_produtos[produto_id] (1) ──→ (N) fato_vendas[produto_id]
dim_canais[canal_id]     (1) ──→ (N) fato_vendas[canal_id]
fato_vendas[venda_id]    (1) ──→ (0..1) fato_despesas_caixa[origem_venda_id]
```

---

## 2. Medidas DAX Executivas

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

Curva ABC % =
VAR ReceitaProduto = [Receita Bruta]
VAR ReceitaTotal =
    CALCULATE([Receita Bruta], ALLSELECTED(dim_produtos))
VAR ReceitaAcumulada =
    SUMX(
        FILTER(
            ALLSELECTED(dim_produtos),
            [Receita Bruta] >= ReceitaProduto
        ),
        [Receita Bruta]
    )
RETURN
    DIVIDE(ReceitaAcumulada, ReceitaTotal, 0)

Classe ABC =
VAR Acum = [Curva ABC %]
RETURN
    SWITCH(
        TRUE(),
        Acum <= 0.80, "A",
        Acum <= 0.95, "B",
        "C"
    )

Cobertura Estoque (Dias) =
VAR EstoqueAtual = MAX(dim_produtos[estoque_atual])
VAR GiroDiario =
    DIVIDE(SUM(fato_vendas[quantidade]), 365, 0)
RETURN
    IF(GiroDiario = 0, BLANK(), DIVIDE(EstoqueAtual, GiroDiario))
```

---

## 3. Regras de Visualização Recomendadas

- **Cores do tema:** Grafite `#111827`, Azul Cobalto `#1D4ED8`, Esmeralda `#059669`, Âmbar `#D97706`, Vermelho `#DC2626`.
- **Formatação condicional de risco:** `Crítico` (vermelho `#DC2626`), `Atenção` (âmbar `#D97706`), `Saudável` (esmeralda `#059669`).
- **Validação rápida:** `[Receita Bruta]` deve fechar exatamente em **`R$ 300.856,40`** para a base `seed=42`.

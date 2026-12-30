# F1 — Contratos de Dados, Star Schema & Data Quality

Projeto: **`fluxo-bi-sql-ops`** (*Vértice Varejo & Fluxo*)

---

## 1. Modelo Star Schema (`sql/01_schema.sql`)

O banco SQLite opera com `PRAGMA foreign_keys = ON;` e integridade referencial rígida:

### Dimensões
1. **`dim_produtos`**
   - `produto_id` (`INTEGER PRIMARY KEY`)
   - `sku` (`TEXT NOT NULL UNIQUE`)
   - `nome` (`TEXT NOT NULL`)
   - `categoria` (`TEXT NOT NULL`)
   - `custo_unitario_brl` (`REAL NOT NULL CHECK (custo_unitario_brl > 0)`)
   - `preco_venda_brl` (`REAL NOT NULL CHECK (preco_venda_brl > custo_unitario_brl)`)
   - `estoque_atual` (`INTEGER NOT NULL CHECK (estoque_atual >= 0)`)
   - `estoque_minimo` (`INTEGER NOT NULL CHECK (estoque_minimo >= 0)`)
   - `lead_time_dias` (`INTEGER NOT NULL CHECK (lead_time_dias >= 1)`)

2. **`dim_canais`**
   - `canal_id` (`INTEGER PRIMARY KEY`)
   - `codigo` (`TEXT NOT NULL UNIQUE`) — ex.: `balcao`, `whatsapp`, `instagram`, `marketplace`
   - `nome` (`TEXT NOT NULL`)
   - `taxa_comissao_pct` (`REAL NOT NULL CHECK (taxa_comissao_pct >= 0 AND taxa_comissao_pct <= 40)`)

3. **`dim_calendario`**
   - `data_iso` (`TEXT PRIMARY KEY`) — formato `YYYY-MM-DD`
   - `ano` (`INTEGER NOT NULL CHECK (ano = 2026)`)
   - `mes` (`INTEGER NOT NULL CHECK (mes BETWEEN 1 AND 12)`)
   - `mes_nome` (`TEXT NOT NULL`)
   - `trimestre` (`INTEGER NOT NULL CHECK (trimestre BETWEEN 1 AND 4)`)
   - `dia_semana` (`TEXT NOT NULL`)
   - `eh_fim_de_semana` (`INTEGER NOT NULL CHECK (eh_fim_de_semana IN (0, 1))`)

### Fatos
4. **`fato_vendas`**
   - `venda_id` (`INTEGER PRIMARY KEY AUTOINCREMENT`)
   - `data_iso` (`TEXT NOT NULL REFERENCES dim_calendario(data_iso)`)
   - `produto_id` (`INTEGER NOT NULL REFERENCES dim_produtos(produto_id)`)
   - `canal_id` (`INTEGER NOT NULL REFERENCES dim_canais(canal_id)`)
   - `quantidade` (`INTEGER NOT NULL CHECK (quantidade > 0)`)
   - `preco_unitario_brl` (`REAL NOT NULL CHECK (preco_unitario_brl > 0)`)
   - `custo_unitario_brl` (`REAL NOT NULL CHECK (custo_unitario_brl > 0)`)
   - `frete_motoboy_brl` (`REAL NOT NULL CHECK (frete_motoboy_brl >= 0)`)
   - `forma_pagamento` (`TEXT NOT NULL CHECK (forma_pagamento IN ('Pix', 'Crédito', 'Débito', 'Dinheiro'))`)
   - `receita_bruta_brl` (`REAL NOT NULL CHECK (receita_bruta_brl > 0)`)
   - `lucro_operacional_brl` (`REAL NOT NULL`)

5. **`fato_despesas_caixa`**
   - `lancamento_id` (`INTEGER PRIMARY KEY AUTOINCREMENT`)
   - `data_iso` (`TEXT NOT NULL REFERENCES dim_calendario(data_iso)`)
   - `tipo` (`TEXT NOT NULL CHECK (tipo IN ('Entrada', 'Saída'))`)
   - `categoria` (`TEXT NOT NULL`)
   - `descricao` (`TEXT NOT NULL`)
   - `valor_brl` (`REAL NOT NULL CHECK (valor_brl > 0)`)
   - `origem_venda_id` (`INTEGER NULL REFERENCES fato_vendas(venda_id)`)

---

## 2. As 7 Regras de Data Quality (`DQ-01` a `DQ-07`)

| Código | Regra | Critério de Aprovação |
|---|---|---|
| **DQ-01** | Sanidade de custo, preço e margem | `custo_unitario_brl > 0` e `preco_venda_brl > custo_unitario_brl` em 100% dos produtos |
| **DQ-02** | Integridade referencial | **0** chaves estrangeiras órfãs em `fato_vendas` e `fato_despesas_caixa` |
| **DQ-03** | Reconciliação vendas ↔ caixa | Soma das entradas de venda em `fato_despesas_caixa` bate **100%** com `SUM(receita_bruta_brl)` em `fato_vendas` |
| **DQ-04** | Cobertura temporal 2026 | Todas as datas no intervalo `2026-01-01` a `2026-12-31` |
| **DQ-05** | Completude de meses e canais | **12** meses e **4** canais ativos presentes em `fato_vendas` |
| **DQ-06** | Curva ABC determinística | Classificação ordenada por receita decrescente: `A <= 80%`, `B <= 95%`, `C > 95%` (o item que cruza o limite pertence à faixa do ponto acumulado anterior quando > 0, garantindo estabilidade) |
| **DQ-07** | Segurança de planilha e privacidade | Sanitização anti-Formula Injection (`'=`/`'+`/`'-`/`'@`/`'\t`/`'\r`), strip de HTML/controles e **0** PII real |

---

## 3. Especificação Matemática do Simulador What-If (`simular_cenario_operacional`)

Entradas validadas (rejeitando `bool` e valores fora de faixa):
- `receita_base_brl`: `(0, 100_000_000]`
- `custo_mercadoria_brl`: `[0, 100_000_000]`
- `custo_frete_motoboy_brl`: `[0, 50_000_000]`
- `despesas_fixas_brl`: `[0, 50_000_000]`
- `variacao_preco_pct`: `[-25.0, 40.0]`
- `reducao_frete_pct`: `[0.0, 60.0]`
- `ganho_volume_pct`: `[-30.0, 60.0]`

Fórmulas (arredondamento `round` padrão Python / *round half to even* para paridade exata com JS na F3):
- `fator_volume = 1 + ganho_volume_pct / 100`
- `fator_preco = 1 + variacao_preco_pct / 100`
- `receita_proj = receita_base_brl * fator_volume * fator_preco`
- `cmv_proj = custo_mercadoria_brl * fator_volume`
- `frete_proj = custo_frete_motoboy_brl * fator_volume * (1 - reducao_frete_pct / 100)`
- `lucro_bruto_proj = receita_proj - cmv_proj - frete_proj`
- `margem_bruta_pct = (lucro_bruto_proj / receita_proj) * 100`
- `lucro_liquido_base = receita_base_brl - custo_mercadoria_brl - custo_frete_motoboy_brl - despesas_fixas_brl`
- `lucro_liquido_proj = lucro_bruto_proj - despesas_fixas_brl`
- `delta_mensal_brl = lucro_liquido_proj - lucro_liquido_base`
- `delta_anual_brl = delta_mensal_brl * 12`
- Status operacional:
  - `lucro_liquido_proj < 0` → `"Prejuízo"`
  - `margem_bruta_pct < 20.0` → `"Atenção"`
  - caso contrário → `"Saudável"`

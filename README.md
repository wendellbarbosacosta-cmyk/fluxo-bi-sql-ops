# Vértice Varejo & Fluxo — Engenharia de Dados, SQL Star Schema, Excel & BI

> Projeto autoral de portfólio **100% com dados sintéticos** para a operação fictícia **Vértice Varejo & Fluxo** — focado em **SQL (Star Schema), Python/ETL, Excel automático (`openpyxl`), Data Quality e Dashboard Executivo de BI**.

## Objetivo

Demonstrar um pipeline analítico completo de varejo e fluxo de caixa diário/mensal (com controle de estoque, custo de motoboy/frete, Curva ABC e margem líquida):

1. **Modelagem SQL Star Schema (`sql/01_schema.sql`):** 3 dimensões (`dim_produtos`, `dim_canais`, `dim_calendario`) e 2 fatos (`fato_vendas`, `fato_despesas_caixa`) com `FOREIGN KEY`, `CHECK` constraints e índices analíticos.
2. **Motor de KPIs & Data Quality (`src/kpi_engine.py`, `src/contracts.py`):** classificação determinística de Curva ABC (`A/B/C`), risco de ruptura de estoque, simulador What-If de margem/frete/volume e sanitização anti-XSS/Formula Injection.
3. **Excel Automático & Dashboard Web BI (F2–F5):** workbook `.xlsx` formatado com fórmulas reais + dashboard executivo responsivo publicado via GitHub Pages (com paridade matemática Python ↔ JavaScript).

## Roadmap em Fases (F1–F5)

- **F1: (Em andamento)** Arquitetura em grafos (Mermaid em texto), Design System Executivo BI, contratos Star Schema + 7 regras de DQ (`DQ-01`–`DQ-07`), DDL SQLite executável, `src/kpi_engine.py`, `src/contracts.py`, testes e CI.
- **F2: (Planejada)** Gerador sintético determinístico (`seed=42`), carga ETL para SQLite (`data/vertice_varejo.db`), views/consultas analíticas SQL (`sql/02_views_bi.sql`) e validações `DQ-01`–`DQ-07`.
- **F3: (Planejada)** Gerador de pasta Excel executiva (`.xlsx` via `openpyxl` com fórmulas vivas e gráficos) + Dashboard Web BI interativo com Simulador What-If (paridade Python ↔ JS).
- **F4: (Planejada)** Capa de portfólio `1280×769`, exportações JSON/CSV auditáveis e suíte visual desktop/mobile.
- **F5: (Planejada)** Testes E2E (Node VM + navegador real), auditoria independente, deploy GitHub Pages e publicação nos portfólios (incluindo LinkedIn Projetos).

## Documentação da F1

- [Arquitetura e Engenharia de Grafos](docs/F1_ARQUITETURA_E_GRAFO.md)
- [Contratos de Dados, Star Schema & Data Quality](docs/F1_CONTRATOS_DADOS_E_DQ.md)

## Como executar lint e testes

```bash
ruff check src tests
python -m pytest -v
```

## Privacidade & Uso de Dados

- Nenhum dado pessoal real ou empresa real é utilizado neste repositório.
- Todos os registros são 100% sintéticos e determinísticos (`DATA_SEED=42`).
- Zero PII e proteção contra Formula Injection em exportações de planilhas.

---

**Autor:** Wendell Barbosa Costa · Tecnólogo em Ciência de Dados e Inteligência Artificial (Instituto Infnet)

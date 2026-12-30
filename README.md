# Vértice Varejo & Fluxo — Engenharia de Dados, SQL Star Schema, Excel & BI

> Projeto autoral de portfólio **100% com dados sintéticos** para a operação fictícia **Vértice Varejo & Fluxo** — focado em **SQL (Star Schema), Python/ETL, Excel automático (`openpyxl`), Power BI DAX, Data Quality e Dashboard Executivo de BI**.

## Links & Entregáveis Principais

- **Dashboard Executivo BI (GitHub Pages):** https://wendellbarbosacosta-cmyk.github.io/fluxo-bi-sql-ops/
- **Workbook Excel com fórmulas vivas e gráfico:** [outputs/vertice_controle_estoque_caixa.xlsx](outputs/vertice_controle_estoque_caixa.xlsx)
- **CSVs auditáveis (UTF-8-SIG, anti-Formula Injection):** `outputs/csv/` (`mensal_2026.csv`, `fluxo_caixa_2026.csv`, `canais_2026.csv`, `curva_abc_estoque.csv`)
- **Guia Power BI DAX:** [docs/MEDIDAS_DAX_POWERBI.md](docs/MEDIDAS_DAX_POWERBI.md)
- **Capa executiva `1280×769`:** [outputs/capa_fluxo_bi_1280x769.png](outputs/capa_fluxo_bi_1280x769.png)

## KPIs da Base Sintética (`seed=42`, ano `2026`)

| Indicador | Valor |
|---|---|
| Pedidos / Unidades | **2.013** pedidos · **2.628** unidades (`18` SKUs) |
| Receita Bruta | **R$ 300.856,40** (ticket médio **R$ 149,46**) |
| CMV / Frete Motoboy / Fixas | **R$ 128.937,00** · **R$ 20.501,88** · **R$ 101.400,00** |
| Lucro Operacional / Líquido | **R$ 151.417,52** (`50,3%`) · **R$ 50.017,52** (`16,6%`) |
| Saldo de Caixa Final | **R$ 50.017,52** (conciliação **R$ 0,00** diff) |
| Curva ABC / Ruptura | `A: 7 · B: 5 · C: 6` · `Crítico: 3 · Atenção: 1 · Saudável: 14` |
| Data Quality (`DQ-01`–`DQ-07`) | **7/7 PASS** |

## Fases Entregues (F1–F5)

- **F1: (Concluída)** Arquitetura em grafos (Mermaid em texto), Design System Executivo BI, contratos Star Schema + 7 regras de DQ (`DQ-01`–`DQ-07`), DDL SQLite executável, `src/kpi_engine.py`, `src/contracts.py`, testes e CI.
- **F2: (Concluída)** Gerador sintético determinístico (`seed=42`), carga ETL para SQLite (`data/vertice_varejo.db`), 6 views analíticas SQL (`sql/02_views_bi.sql` com CTEs e Window Functions), auditoria `DQ-01`–`DQ-07` e exportação JSON/JS (`outputs/vertice_bi_resumo.json`, `site/assets/js/bi_data.js`).
- **F3: (Concluída)** Gerador de pasta Excel executiva ([outputs/vertice_controle_estoque_caixa.xlsx](outputs/vertice_controle_estoque_caixa.xlsx) via `openpyxl`, 4 abas, fórmulas vivas e gráfico nativo) + Dashboard Executivo Web BI (`site/index.html`, CSP estrita, `<progress>`, filtros dinâmicos e Simulador What-If com paridade decimal Python ↔ JS).
- **F4: (Concluída)** Capa executiva `1280×769` ([outputs/capa_fluxo_bi_1280x769.png](outputs/capa_fluxo_bi_1280x769.png) + `og:image`), 4 CSVs auditáveis UTF-8-SIG em `outputs/csv/` (anti-Formula Injection) e guia Power BI DAX ([docs/MEDIDAS_DAX_POWERBI.md](docs/MEDIDAS_DAX_POWERBI.md)).
- **F5: (Concluída)** Testes E2E em Node VM e navegador real, auditoria independente de código/segurança/dados, workflow GitHub Pages (`.github/workflows/pages.yml`) e publicação nos canais de portfólio (Workana, Softdex e LinkedIn Projetos).

## Documentação

- [Arquitetura e Engenharia de Grafos](docs/F1_ARQUITETURA_E_GRAFO.md)
- [Contratos de Dados, Star Schema & Data Quality](docs/F1_CONTRATOS_DADOS_E_DQ.md)
- [Medidas DAX & Modelo Power BI](docs/MEDIDAS_DAX_POWERBI.md)
- [Schema DDL SQLite](sql/01_schema.sql) · [Views Analíticas BI](sql/02_views_bi.sql)

## Como executar pipeline, Excel, CSVs, lint e testes

```bash
python -m src.etl_pipeline
python -m src.excel_builder
python -m src.export_csvs
python -m src.generate_cover
ruff check src tests
python -m pytest -v
```

## Privacidade & Uso de Dados

- Nenhum dado pessoal real ou empresa real é utilizado neste repositório.
- Todos os registros são 100% sintéticos e determinísticos (`DATA_SEED=42`).
- Zero PII e proteção contra Formula Injection em exportações `.xlsx` e `.csv`.

---

**Autor:** Wendell Barbosa Costa · Tecnólogo em Ciência de Dados e Inteligência Artificial (Instituto Infnet)

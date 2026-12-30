# F1 — Arquitetura, Engenharia de Grafos & Design System Executivo BI

Projeto: **`fluxo-bi-sql-ops`** (*Operação fictícia **Vértice Varejo & Fluxo** — Engenharia de Dados, SQL Star Schema, Excel Automático & Dashboard Executivo BI*)

A arquitetura foi desenhada em **grafos textuais (Mermaid)** com direção de arestas consistente e contratos determinísticos antes da implementação visual.

---

## 1. Grafo de Pipeline Analítico, SQL Star Schema & BI

```mermaid
flowchart LR
    GEN["Gerador Sintético (seed=42, Python)"] --> DQ["Camada de Contratos & Data Quality (DQ-01..DQ-07)"]
    DQ --> DB["SQLite Star Schema (dim_* + fato_*)"]
    DB --> VIEWS["Views & Consultas Analíticas SQL"]
    VIEWS --> KPI["Motor de KPIs & Simulador What-If (kpi_engine.py)"]
    VIEWS --> XLSX["Workbook Excel Automático (.xlsx via openpyxl)"]
    KPI --> JSON["Resumo JSON / JS Determinístico"]
    JSON --> DASH["Dashboard Executivo Web BI (CSP estrita + What-If JS)"]
```

---

## 2. Grafo de Módulos e Dependências de Arquivos (F1–F5)

```mermaid
flowchart TD
    SCHEMA["sql/01_schema.sql"] --> T1["tests/test_f1_arquitetura_sql_e_contratos.py"]
    KPI_PY["src/kpi_engine.py"] --> T1
    CON_PY["src/contracts.py"] --> T1
    ENV[".env.example"] --> T1
    DOC_ARQ["docs/F1_ARQUITETURA_E_GRAFO.md"] --> T1
    DOC_DQ["docs/F1_CONTRATOS_DADOS_E_DQ.md"] --> T1
    VIEWS["sql/02_views_bi.sql"] --> ETL["src/etl_pipeline.py"]
    SCHEMA --> ETL
    CON_PY --> ETL
    KPI_PY --> ETL
    ETL --> XLS["src/excel_builder.py"]
    XLS --> OUT_XLSX["outputs/vertice_controle_estoque_caixa.xlsx"]
    ETL --> OUT_JSON["outputs/vertice_bi_resumo.json"]
    OUT_JSON --> SITE_JS["site/assets/js/bi_data.js"]
    INDEX["site/index.html"] --> CSS["site/assets/css/styles.css"]
    INDEX --> SIM_JS["site/assets/js/whatif_simulator.js"]
    INDEX --> DASH_JS["site/assets/js/dashboard.js"]
    DASH_JS --> SITE_JS
    COV["src/generate_cover.py"] --> OUT_CAPA["outputs/capa_fluxo_bi_1280x769.png"]
```

---

## 3. Wireframe das 7 Seções do Dashboard Executivo Web BI (F3)

| # | Seção | Objetivo | Elementos Principais |
|---|-------|----------|----------------------|
| 1 | **Header Executivo** | Navegação e contexto | Marca `Vértice Varejo & Fluxo`, selo `100% Dados Sintéticos · SQLite Star Schema`, âncoras (`KPIs`, `Curva ABC`, `Fluxo de Caixa`, `Simulador`, `Qualidade SQL`) |
| 2 | **Filtros & Resumo Hero** | Corte analítico rápido | Filtro por canal (`Todos`, `Balcão Loja`, `WhatsApp`, `Instagram`, `Marketplace`), recorte de período (`2026`), CTA para baixar resumo técnico |
| 3 | **Cards de KPIs Executivos** | Saúde operacional em 5 s | Receita Bruta, Custo de Mercadoria (CMV), Gasto Motoboy/Frete, Margem Bruta (`%`), Lucro Líquido e Itens em Risco de Ruptura |
| 4 | **Evolução Mensal (Caixa & Lucro)** | Entradas × Saídas × Saldo | Barras nativas `<progress>` / SVG seguro sem `.style.` nem `innerHTML`, destacando sazonalidade de `Jan`–`Dez` 2026 |
| 5 | **Curva ABC & Ruptura de Estoque** | Priorização de compra | Tabela ordenada por receita acumulada (`A <= 80%`, `B <= 95%`, `C > 95%`), cobertura em dias e badge de risco (`Crítico`, `Atenção`, `Saudável`) |
| 6 | **Simulador What-If (Margem & Frete)** | Tomada de decisão | Sliders/inputs de variação de preço (`%`), redução de frete/motoboy (`%`) e ganho de volume (`%`) com paridade exata `src/kpi_engine.py` ↔ `whatif_simulator.js` |
| 7 | **Auditoria SQL, DQ & Footer** | Transparência técnica | Status das 7 regras `DQ-01`–`DQ-07`, aviso de projeto fictício, link para workbook `.xlsx` e assinatura do autor |

---

## 4. Design System Executivo BI

Paleta sóbria inspirada em dashboards corporativos de varejo e finanças:

- **Grafite Profundo (`--color-primary`):** `#111827`
- **Azul Cobalto (`--color-accent`):** `#1D4ED8`
- **Esmeralda Lucro (`--color-success`):** `#059669`
- **Âmbar Alerta (`--color-warn`):** `#D97706`
- **Vermelho Ruptura (`--color-danger`):** `#DC2626`
- **Gelo Analítico (`--color-bg`):** `#F8FAFC`
- **Branco Superfície (`--color-surface`):** `#FFFFFF`
- **Tinta Primária (`--color-ink`):** `#0F172A`
- **Tipografia:** sans geométrica/sistema + `tabular-nums` em todos os valores monetários e percentuais.
- **Breakpoints:** `375px` (mobile), `768px` (tablet), `1280px`/`1440px` (desktop).

---

## 5. Variáveis de Configuração (`.env.example`)

- `SITE_ENV`
- `BRAND_NAME`
- `SQLITE_DB_PATH`
- `EXCEL_OUTPUT_PATH`
- `DATA_SEED`
- `GA4_MEASUREMENT_ID`
- `PRIVACY_SALT`

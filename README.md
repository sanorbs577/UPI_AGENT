# UPI Pulse: AI Analyst for India's Digital Payments

An end-to-end data engineering and AI project on **Databricks Free Edition**: raw UPI data goes through a governed medallion pipeline, a Genie space, a custom LangGraph agent and a chat app.

> Independent learning project. Not affiliated with or endorsed by Databricks, NPCI, PhonePe, RBI or Kaggle. Not financial advice. AI answers may contain errors.

**Demo video:** <YouTube link>

---

## What it does

Ask questions in plain English, such as:

- "Which category had the most transactions in 2024?"
- "What was volume growth between 2024-01-01 and 2025-01-01?"
- "How has average ticket size changed over time?"

The agent answers from governed gold tables, names the tool it used and refuses out-of-scope requests such as investment advice.

## Architecture

```text
Raw Parquet files (UC volume)
        |
   Bronze (streaming tables, Auto Loader)
        |
   Silver (typed, deduplicated, expectations)
        |
   Gold (marts) -> Metric views
        |
   Genie space + AI/BI dashboard
        |
   LangGraph agent (tools: Genie, UC function volume_growth)
        |
   Model Serving endpoint -> Streamlit chat app (Databricks Apps)
```

## Stages

| Stage | What was built |
|---|---|
| S1 Ingest | Parquet files uploaded to a Unity Catalog volume |
| S2 Bronze | Streaming tables with load metadata; no business logic |
| S3 Silver | Cleaning, deduplication, fiscal-year logic, data quality expectations |
| S4 Gold | Quarterly category mart, monthly trend, fiscal-year summary, two metric views |
| S5 Govern | Tags, grants, lineage, column comments and business definitions |
| S6 Analyze | Genie space with instructions, example queries and benchmarks, plus a dashboard |
| S7 AI layer | `<ai_query narrative table, or note that it was skipped>` |
| S8 Agent + App | LangGraph agent, MLflow tracing, 20-question evaluation, Streamlit app |

## Data

- **Source:** Kaggle, *India UPI Ecosystem 2018-2025*, combining PhonePe Pulse, NPCI and RBI data.
- **Licence:** CDLA-Permissive-2.0 (confirm on the dataset page).
- **Files used:** `agg_transactions` (quarterly by category) and `monthly_volumes` (NPCI monthly).
- The data is public and aggregated, with no personal information, so no column masks or row filters were needed.

Data files are **not** included in this repo. Download them from Kaggle.

## Repo structure

```text
upi-pulse-databricks/
├── README.md
├── LICENSE
├── sql/
│   ├── 00_setup.sql            # catalog, schema, volume
│   ├── 01_bronze.sql
│   ├── 02_silver.sql
│   ├── 03_gold.sql
│   ├── 04_metric_views.sql
│   ├── 05_comments.sql
│   ├── 06_governance.sql       # tags and grants
│   ├── 07_uc_function.sql      # volume_growth
│   └── 08_ai_narrative.sql     # optional
├── agent/
│   ├── agent.py
│   ├── log_and_deploy.py       # logging + agents.deploy
│   ├── eval_data.json
│   └── run_eval.py
├── app/
│   ├── app.py
│   ├── app.yaml
│   └── requirements.txt
├── docs/
│   ├── architecture.png
│   ├── lineage.png
│   └── writeup.md              # decisions and limitations
└── .gitignore
```

## How to reproduce

**Prerequisites:** a Databricks Free Edition account and a Kaggle login.

1. **Data:** download the two Parquet files and upload them to `/Volumes/workspace/upi/raw/agg_transactions/` and `/Volumes/workspace/upi/raw/monthly_volumes/`.
2. **Setup:** run `sql/00_setup.sql` in the SQL editor.
3. **Pipeline:** create a new ETL pipeline (SQL, default catalog `workspace`, schema `upi`), add `01_bronze.sql`, `02_silver.sql` and `03_gold.sql`, and run it. If you hit a Delta feature error on the `date` column, the bronze file already casts it to `TIMESTAMP`.
4. **Metric views, comments and governance:** run `04` to `06`.
5. **Function:** run `07_uc_function.sql`.
6. **Genie space:** create it from the five gold objects, add the instructions, example queries and benchmarks from `docs/`.
7. **Agent:** open a notebook, install the pinned packages, run `agent/agent.py`, then log and deploy it with `log_and_deploy.py`.
8. **App:** create a Databricks App from the `app/` folder, add the serving endpoint and SQL warehouse as resources, grant the app's service principal read access, and deploy.

### Pinned packages (important)

Unpinned LangGraph versions can break with an `ExecutionInfo` import error, so pin them:

```text
langgraph==1.1.3
langgraph-prebuilt==1.0.8
```

## Governance

- Tags: `layer` and `domain` on bronze, silver and gold objects
- Reviewer access: `SELECT` on gold tables and metric views only
- Lineage verified from volume to gold
- Definitions for volume, value and average ticket size in column comments

## Results

| Check | Result |
|---|---|
| Genie benchmarks (first run to final) | `<x>/5` to `<y>/5` |
| Agent evaluation (20 questions) | `<n>/20` (`<n/20>`%) |
| Pipeline re-runs cleanly from empty | `<yes/no>` |

## Agent design

- **Tools:** `ask_genie` (all numbers and trends) and `volume_growth` (UC function)
- **Guardrails:** system-prompt rules, `recursion_limit=10`, refusal of investment advice, units always stated
- **Tracing:** MLflow traces for every request
- **Authentication:** resources (endpoint, Genie space, warehouse, function, tables) are declared at logging time so the endpoint can read them

## Limitations

- Databricks Free Edition: quota-limited compute, a small number of serving endpoints, and apps stop after 24 hours.
- Small public aggregate dataset; some fiscal years are partial and flagged with `is_complete_year`.
- The AI can still produce wrong answers; the evaluation covers only 20 questions.
- No long-term memory in this version.

## Lessons learned

- Delta may reject `timestamp_ntz` columns until the type is cast.
- Pin LangGraph and `langgraph-prebuilt` together.
- If an agent reports "permission issues", declare every table the Genie space reads as a resource when logging the model.
- Add `httpx` to the app's `requirements.txt`.

## Credits

Data: PhonePe Pulse, NPCI, RBI via Kaggle. Built with Databricks, MLflow, LangGraph and Streamlit.

## Licence

Code released under the MIT licence (see `LICENSE`). Data remains under its original licence.

## Author

<Your name> · [LinkedIn](<link>) · [YouTube](<link>)

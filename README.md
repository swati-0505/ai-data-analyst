# AI Data Analyst

Upload one or more CSV files and chat with your data in plain English. The app answers questions, writes SQL, draws charts, flags anomalies (and explains why), checks data quality, and shows its reasoning.

![Architecture](docs/architecture.png)

## Demo
- Live app: _add link here_
- Demo video (10-30 s): _add link here_
- Screenshots: _add to `docs/screenshots/` and link here_

## Features
| Requirement | How it is done |
|---|---|
| Upload + validate multiple CSVs | `src/data_loader.py`: empty file, header-only, size limit, encoding fallback, duplicate columns, date parsing |
| Natural-language Q&A | LLM tool-calling agent (`src/agent.py`) |
| Insights and summaries | System prompt forces a direct answer + business insight on every reply |
| Charts | Bar, line, pie, scatter, histogram via Plotly |
| SQL / Pandas code | DuckDB SQL is shown for every query; Pandas equivalent on request |
| Anomalies + explanation | IQR rule + z-score; each flagged row states its value, z-score and normal range |
| Reasoning | Answer has a "Reasoning" section; every tool call is visible in an expander |
| Conversation context | Message history is sent on every turn (last 40 messages) |
| Bonus | Multi-file joins, data quality report, tool calling / agentic loop, logging, Markdown report export, Docker, automated tests |

## How it works
1. CSVs are validated and loaded as pandas DataFrames, registered as DuckDB tables.
2. The LLM receives only the **schema and 3 sample rows**, never the full data.
3. It calls tools (`run_sql`, `create_chart`, `detect_anomalies`, `data_quality`). Code runs locally and the result goes back to the LLM.
4. If a tool fails (bad SQL, wrong column) the error is fed back so the LLM corrects itself. Maximum 6 steps per question.
5. The LLM writes the final answer from real tool results, so numbers are not guessed.

## Project structure
```
app.py                Streamlit UI (thin)
src/
  data_loader.py      upload + validation + schema summary
  tools.py            ToolBox: SQL, charts, anomalies, quality + SQL safety guard
  agent.py            LLM loop, memory, retries
  report.py           Markdown report export
  logger.py           console + logs/app.log
  ui_style.py         theme and hero banner
tests/                pytest suite (loader, tools, agent with a fake LLM, report)
data/                 sales.csv (2 planted anomalies), customers.csv
docs/architecture.png
```

## Setup
```bash
python -m venv venv
venv\Scripts\activate         
pip install -r requirements.txt
cp .env.example .env          
streamlit run app.py
```
Free Gemini key: https://aistudio.google.com/apikey. Any OpenAI-compatible provider works by changing `LLM_BASE_URL` and `LLM_MODEL` in `.env`.

### Docker
```bash
docker build -t ai-data-analyst .
docker run -p 8501:8501 --env-file .env ai-data-analyst
```

### Tests
```bash
pytest
```
The agent tests use a fake LLM client, so they need no API key or network.

## Example questions
- Which region generated the highest revenue?
- Show monthly sales trends
- Which products are underperforming?
- What are the top five customers? (joins `sales` and `customers`)
- Generate SQL for this analysis
- Detect anomalies in revenue

## Assumptions and notes
- Only read-only SQL is allowed: one `SELECT`/`WITH` statement, with writes, file-reading functions (`read_csv`, etc.) and multiple statements blocked.
- Data lives in memory per session; nothing is stored on disk. Files are limited to 50 MB.
- Date-like columns (name contains date/time/month/day) are converted when at least 80% of values parse.
- Anomaly detection runs on one numeric column at a time and needs at least 8 values.
- LLM answers depend on the model chosen; the tools guarantee the numbers, the model writes the wording.
- Logs are written to `logs/app.log` (not committed).
-
# AI Data Analyst

An AI-powered data analyst that lets you upload one or more CSV files and explore them through natural-language conversation. It answers questions, generates SQL, creates charts, detects anomalies and explains its reasoning, using an LLM that is grounded in real query results rather than guesses.

**Live app:** https://ai-data-analyst-prtyp.streamlit.app

## Features

| Capability | Implementation |
|---|---|
| Upload and validate multiple CSVs | Checks for empty files, header-only files, size limit (50 MB), encoding fallback, duplicate columns; cleans column names and parses date columns |
| Natural-language Q&A | LLM agent with tool calling over the uploaded tables |
| Business insights and summaries | Every answer includes the direct result, a short business insight and a reasoning section |
| Charts | Bar, line, pie, scatter and histogram (Plotly) |
| SQL and Pandas code | DuckDB SQL is shown for each analysis; an equivalent Pandas snippet is provided on request |
| Anomaly detection | IQR rule combined with z-score; each flagged row states its value, deviation and the normal range |
| Explainable reasoning | Reasoning section in each answer, plus an expander showing every tool call made |
| Conversation context | Message history is carried across turns, so follow-up questions work |
| Multi-file analysis | Tables can be joined across uploaded files |
| Data quality checks | Null counts, duplicate rows and data types per table |
| Report export | Download the full session as a Markdown report |
| Observability | Structured logging of tool calls, latency and failures to console and `logs/app.log` |

## Tech Stack

| Layer | Technology | Purpose |
|---|---|---|
| Language | Python 3.10+ | Application code |
| Interface | Streamlit | Chat UI, file upload, report download |
| Data processing | Pandas, NumPy | CSV loading, validation, statistics |
| Query engine | DuckDB | SQL over in-memory DataFrames, including joins |
| Visualization | Plotly | Interactive charts |
| LLM | Google Gemini via the OpenAI-compatible API | Reasoning, SQL generation, tool calling |
| LLM client | OpenAI Python SDK | Works with any OpenAI-compatible provider |
| Configuration | python-dotenv | API key and model settings from `.env` |
| Testing | pytest | Unit and agent-loop tests |
| Logging | Python `logging` | Rotating log file and console output |

## How It Works

1. Uploaded CSVs are validated and loaded as pandas DataFrames, then exposed to DuckDB as tables.
2. The LLM receives only the schema and three sample rows per table. The full data never leaves the application.
3. The LLM selects tools (`run_sql`, `create_chart`, `detect_anomalies`, `data_quality`). The code runs locally and returns the results to the model.
4. When a tool fails (for example, invalid SQL), the error is returned to the model so it can correct itself. Each question is limited to six steps.
5. The final answer is written from real tool output, so figures are computed, not generated.

## Project Structure

```
app.py                Streamlit interface
src/
  data_loader.py      CSV upload, validation, schema summary
  tools.py            Tool implementations and SQL safety guard
  agent.py            LLM loop, conversation memory, retries, error handling
  report.py           Markdown report export
  logger.py           Console and file logging
  ui_style.py         Theme and layout styling
tests/                pytest suite (loader, tools, agent, report)
data/                 Sample datasets: sales.csv, customers.csv
.streamlit/           Streamlit theme configuration
```

## Getting Started

### Prerequisites
- Python 3.10 or newer
- An API key for an OpenAI-compatible LLM provider (a free Gemini key is available at https://aistudio.google.com/apikey)

### Installation
```bash
git clone https://github.com/swati-0505/ai-data-analyst.git
cd ai-data-analyst
python -m venv venv
venv\Scripts\activate            # macOS/Linux: source venv/bin/activate
pip install -r requirements.txt
```

### Configuration
Copy `.env.example` to `.env` and set your values:
```
LLM_API_KEY=your_key_here
LLM_BASE_URL=https://generativelanguage.googleapis.com/v1beta/openai/
LLM_MODEL=gemini-3.6-flash
```
Any OpenAI-compatible provider can be used by changing `LLM_BASE_URL` and `LLM_MODEL`. Model names change over time, so check your provider's documentation for current ones.

### Run
```bash
streamlit run app.py
```
Open http://localhost:8501, upload the files from `data/`, and start asking questions.

## Testing
```bash
pytest
```
The agent tests use a fake LLM client, so they run without an API key or network access.

## Example Questions
- Which region generated the highest revenue?
- Show monthly sales trends.
- Which products are underperforming?
- What are the top five customers by revenue?
- Generate SQL for this analysis.
- Detect anomalies in revenue.
- Check the data quality of the sales table.

## Design Notes and Assumptions
- **Read-only SQL.** Only a single `SELECT` or `WITH` statement is accepted. Write operations, multiple statements and file-reading functions such as `read_csv` are blocked.
- **Privacy.** Data is held in memory for the session and is not written to disk. Only the schema and sample rows are sent to the LLM.
- **Date detection.** Columns whose names suggest dates are converted when at least 80% of values parse successfully.
- **Anomaly detection** runs on one numeric column at a time and requires at least eight values.
- **Model dependence.** The tools guarantee the figures; the wording and chart choices depend on the selected LLM.

## Deployment
The app is deployed on Streamlit Community Cloud. To deploy your own copy, connect the repository at https://share.streamlit.io, set `app.py` as the main file, and add `LLM_API_KEY`, `LLM_BASE_URL` and `LLM_MODEL` under **Advanced settings → Secrets**. Secrets are exposed to the app as environment variables.

## Future Work
- **Containerization:** Docker image and Compose setup for one-command local and cloud deployment.
- **Pandas execution:** sandboxed execution of generated Pandas code alongside SQL.
- **Forecasting:** time-series forecasts for sales and revenue trends.
- **Streaming responses:** token-by-token output for faster perceived response time.
- **Caching:** reuse results for repeated queries to reduce latency and API cost.
- **Authentication:** user accounts and per-user sessions.
- **Evaluation framework:** a benchmark of questions with expected answers to measure accuracy across models.
- **Semantic search:** natural-language lookup over column descriptions and large categorical values.
-
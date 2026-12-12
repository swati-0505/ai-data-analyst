import json
import re
import time
import pandas as pd
from .logger import get_logger

log = get_logger("tools")

CHART_COLORS = ["#14b8a6", "#5eead4", "#2dd4bf", "#67e8f9", "#99f6e4", "#0f766e"]
CHART_TYPES = ("bar", "line", "pie", "scatter", "histogram")

BLOCKED = re.compile(
    r"(?i)\b(insert|update|delete|drop|alter|create|attach|detach|copy|pragma|"
    r"install|load|export|import|set)\b|\bread_\w+|\bwrite_\w+|\bglob\b")


def validate_sql(query: str) -> str:
    """Allow a single read-only SELECT/WITH statement. Returns the cleaned query."""
    if not query or not query.strip():
        raise ValueError("empty query")
    q = query.strip().rstrip(";").strip()
    bare = re.sub(r"'(?:[^']|'')*'", "''", q)   # ignore string literals
    bare = re.sub(r'"[^"]*"', '""', bare)       # ignore quoted identifiers
    if ";" in bare:
        raise ValueError("only a single SQL statement is allowed")
    if not re.match(r"(?is)^\s*(select|with)\b", bare):
        raise ValueError("only SELECT queries are allowed")
    if BLOCKED.search(bare):
        raise ValueError("query contains a blocked keyword or function")
    return q

def _spec(name, desc, props, required):
    return {"type": "function", "function": {
        "name": name, "description": desc,
        "parameters": {"type": "object", "properties": props, "required": required}}}

_S = {"type": "string"}
TOOL_SPECS = [
    _spec("run_sql", "Run a read-only DuckDB SELECT query over the uploaded tables.",
          {"query": _S}, ["query"]),
    _spec("create_chart", "Plot the result of a SQL query. chart_type: bar, line, pie, scatter, histogram.",
          {"sql": _S, "chart_type": _S, "x": _S, "y": _S, "title": _S}, ["sql", "chart_type", "x"]),
    _spec("detect_anomalies", "Find outliers in a numeric column and explain why they were flagged.",
          {"table": _S, "column": _S}, ["table", "column"]),
    _spec("data_quality", "Report nulls, duplicates and data types of a table.",
          {"table": _S}, ["table"]),
]
TOOL_NAMES = {s["function"]["name"] for s in TOOL_SPECS}

class ToolBox:
    """Holds the uploaded tables and runs tools against them."""

    def __init__(self, tables: dict):
        self.tables = tables
        self.figs = []

    def _table(self, name: str) -> pd.DataFrame:
        if name not in self.tables:
            raise ValueError(f"Unknown table '{name}'. Available: {list(self.tables)}")
        return self.tables[name]

    def _query(self, sql: str) -> pd.DataFrame:
        query = validate_sql(sql)          # safety check first
        import duckdb
        con = duckdb.connect()
        for name, df in self.tables.items():
            con.register(name, df)
        return con.execute(query).df()

    def run_sql(self, query: str, limit: int = 50) -> str:
        df = self._query(query)
        text = df.head(limit).to_string(index=False)
        return f"{len(df)} row(s)" + (f" (showing first {limit})" if len(df) > limit else "") + f"\n{text}"

    def create_chart(self, sql: str, chart_type: str, x: str, y: str = None, title: str = "") -> str:
        if chart_type not in CHART_TYPES:
            raise ValueError(f"chart_type must be one of {CHART_TYPES}")
        import plotly.express as px
        df = self._query(sql)
        for col in (x, y):
            if col and col not in df.columns:
                raise ValueError(f"Column '{col}' not in query result. Columns: {list(df.columns)}")
        if chart_type == "pie":
            fig = px.pie(df, names=x, values=y, title=title)
        elif chart_type == "histogram":
            fig = px.histogram(df, x=x, title=title)
        else:
            fig = {"bar": px.bar, "line": px.line, "scatter": px.scatter}[chart_type](
                df, x=x, y=y, title=title)
        fig.update_layout(template="plotly_dark", colorway=CHART_COLORS,
                          paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)")
        self.figs.append(fig)
        return f"Chart created ({chart_type}, {len(df)} points) and shown to the user."

    def detect_anomalies(self, table: str, column: str) -> str:
        df = self._table(table)
        if column not in df.columns:
            raise ValueError(f"Column '{column}' not found. Columns: {list(df.columns)}")
        s = pd.to_numeric(df[column], errors="coerce")
        if s.notna().sum() < 8:
            raise ValueError(f"'{column}' needs at least 8 numeric values for anomaly detection")

        q1, q3 = s.quantile([0.25, 0.75])
        iqr = q3 - q1
        low, high = q1 - 1.5 * iqr, q3 + 1.5 * iqr
        mean, std = s.mean(), s.std()
        z = (s - mean) / std if std and pd.notna(std) else pd.Series(0.0, index=s.index)
        mask = (s < low) | (s > high) | (z.abs() > 3)

        n = int(mask.sum())
        if n == 0:
            return (f"No anomalies in {table}.{column}. Normal range (IQR rule): "
                    f"{low:,.2f} to {high:,.2f}; mean {mean:,.2f}.")
        worst = z.abs()[mask].sort_values(ascending=False).head(10).index
        lines = [f"{n} anomalies found in {table}.{column} ({n / len(s):.1%} of rows). "
                 f"Method: IQR rule (normal range {low:,.2f} to {high:,.2f}) plus z-score > 3. "
                 f"Top {len(worst)}:"]
        for i in worst:
            lines.append(f"- row {i}: value {s[i]:,.2f} is {z[i]:+.1f} std devs from the mean "
                         f"({mean:,.2f}) and outside the normal range")
        return "\n".join(lines)

    def data_quality(self, table: str) -> str:
        df = self._table(table)
        nulls = df.isna().sum()
        return json.dumps({
            "rows": len(df), "columns": len(df.columns),
            "duplicate_rows": int(df.duplicated().sum()),
            "null_counts": {c: int(v) for c, v in nulls[nulls > 0].items()},
            "dtypes": df.dtypes.astype(str).to_dict(),
        })

    def call(self, name: str, args: dict) -> str:
        """Run a tool by name. Never raises: errors go back to the LLM so it can self-correct."""
        if name not in TOOL_NAMES:
            return f"Error: unknown tool '{name}'. Available: {sorted(TOOL_NAMES)}"
        start = time.time()
        try:
            result = getattr(self, name)(**args)
            log.info("tool=%s ok %.2fs args=%s", name, time.time() - start, str(args)[:200])
            return result
        except TypeError as e:
            log.warning("tool=%s bad arguments: %s", name, e)
            return f"Error: bad arguments ({e})."
        except Exception as e:
            log.warning("tool=%s failed: %s", name, e)
            return f"Error: {e}. Fix the query or arguments and try again."
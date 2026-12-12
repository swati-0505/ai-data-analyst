from datetime import datetime

def build_report(ui: list, tables: dict, now: datetime = None) -> str:
    now = now or datetime.now()
    lines = ["# AI Data Analyst Report", f"_Generated {now:%Y-%m-%d %H:%M}_", "",
             "## Datasets", "", "| Table | Rows | Columns |", "|---|---|---|"]
    for name, df in tables.items():
        lines.append(f"| {name} | {len(df)} | {len(df.columns)} |")
    lines += ["", "## Analysis", ""]

    q = 0
    for m in ui:
        if m["role"] == "user":
            q += 1
            lines += [f"### Q{q}. {m['content']}", ""]
            continue
        lines += [m["content"], ""]
        queries = [a.get("query") or a.get("sql") for name, a, _ in m.get("steps", [])
                   if name in ("run_sql", "create_chart")]
        for query in filter(None, queries):
            lines += ["**SQL used**", "", "```sql", query, "```", ""]
        if m.get("figs"):
            lines += [f"_{len(m['figs'])} chart(s) were shown in the app._", ""]
    return "\n".join(lines)
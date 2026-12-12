import streamlit as st
from src.agent import Agent
from src.data_loader import DataValidationError, load_csv, table_name
from src.logger import get_logger
from src.report import build_report
from src.ui_style import apply_style, render_hero

log = get_logger("app")
st.set_page_config(page_title="AI Data Analyst", page_icon="📊", layout="wide")
apply_style()
render_hero()

S = st.session_state
S.setdefault("tables", {})    
S.setdefault("sizes", {})     
S.setdefault("llm_msgs", []) 
S.setdefault("ui", [])        

@st.cache_resource
def get_agent() -> Agent:
    return Agent()

with st.sidebar:
    st.header("Upload CSVs")
    files = st.file_uploader("CSV files", type="csv", accept_multiple_files=True)
    current = {}
    for f in files or []:
        name = table_name(f.name)
        if name in S.tables and S.sizes.get(name) == f.size:
            current[name] = S.tables[name]
            continue
        try:
            current[name] = load_csv(f)
            S.sizes[name] = f.size
            log.info("loaded %s (%d rows)", name, len(current[name]))
        except DataValidationError as e:
            st.error(f"{f.name}: {e}")
    S.tables = current

    for name, df in S.tables.items():
        st.success(f"{name}: {len(df)} rows, {len(df.columns)} cols")
    if S.tables:
        with st.expander("Preview data"):
            for name, df in S.tables.items():
                st.caption(name)
                st.dataframe(df.head(5), use_container_width=True)

    if S.ui:
        st.download_button("Download report (.md)", build_report(S.ui, S.tables),
                           file_name="analysis_report.md", mime="text/markdown")
    if st.button("Clear chat"):
        S.llm_msgs, S.ui = [], []
        st.rerun()
    st.caption("Try: 'Which region has the highest revenue?', 'Show monthly sales trend', "
               "'Detect anomalies in revenue', 'Top 5 customers by revenue'")

for m in S.ui:
    with st.chat_message(m["role"]):
        st.markdown(m["content"])
        for fig in m.get("figs", []):
            st.plotly_chart(fig, use_container_width=True)
        if m.get("steps"):
            with st.expander("How I got this (tool calls)"):
                for name, args, result in m["steps"]:
                    st.code(f"{name}({args})", language="python")
                    st.text(str(result)[:1500])

if question := st.chat_input("Ask about your data..."):
    if not S.tables:
        st.warning("Upload at least one CSV first.")
    else:
        S.ui.append({"role": "user", "content": question})
        try:
            with st.spinner("Analysing..."):
                res = get_agent().ask(question, S.tables, S.llm_msgs)
            S.ui.append({"role": "assistant", "content": res.text,
                         "steps": res.steps, "figs": res.figs})
        except RuntimeError as e:      # e.g. missing API key
            S.ui.append({"role": "assistant", "content": f"⚠️ {e}"})
        except Exception as e:
            log.exception("question failed")
            S.ui.append({"role": "assistant", "content": f"⚠️ Something went wrong: {e}"})
        st.rerun()
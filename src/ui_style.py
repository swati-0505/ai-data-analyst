import streamlit as st

CSS = r"""
<style>
[data-testid="stAppViewContainer"] {
  background-color: #071a22;
  background-image:
    radial-gradient(circle at 20% 0%, rgba(20,184,166,.18), transparent 45%),
    linear-gradient(rgba(20,184,166,.06) 1px, transparent 1px),
    linear-gradient(90deg, rgba(20,184,166,.06) 1px, transparent 1px);
  background-size: auto, 38px 38px, 38px 38px;
}
[data-testid="stHeader"] { background: transparent; }
[data-testid="stBottom"], [data-testid="stBottom"] > div { background: transparent; }
[data-testid="stSidebar"] { background: #0b252e; border-right: 1px solid #17424d; }
h1, h2, h3 { color: #f0fbfa; }
p, label, li { color: #c3dde2; }

.badge {
  display: inline-block; padding: 5px 14px; border-radius: 999px; font-size: .8rem; font-weight: 600;
  color: #5eead4; background: rgba(20,184,166,.15); border: 1px solid rgba(20,184,166,.45);
}
.hero { display: flex; flex-wrap: wrap; gap: 28px; align-items: center; padding: 18px 8px 8px; }
.hero-left { flex: 1 1 340px; }
.hero h1 { font-size: 2.9rem; line-height: 1.1; margin: 14px 0 12px; font-weight: 800; color: #f0fbfa; }
.hero h1 span { background: linear-gradient(90deg, #14b8a6, #5eead4); -webkit-background-clip: text;
  -webkit-text-fill-color: transparent; }
.hero p { color: #9fbfc6; font-size: 1.02rem; max-width: 520px; }
.small { font-size: .72rem; letter-spacing: .08em; color: #7fa3ab; font-weight: 700; margin: 18px 0 8px; }
.chip {
  display: inline-block; padding: 6px 14px; margin: 0 6px 8px 0; border-radius: 10px; font-size: .82rem;
  background: #0f2f3a; border: 1px solid #1b4a57; color: #cfe9ee;
}
.hero-right { flex: 1 1 300px; display: grid; grid-template-columns: 1fr 1fr; gap: 14px; }
.fcard {
  background: linear-gradient(160deg, #123846, #0d2a35); border-radius: 16px; padding: 16px;
  border: 1px solid #1b4a57; box-shadow: 0 10px 28px rgba(0,0,0,.35); transition: all .25s;
}
.fcard:hover { transform: translateY(-4px); border-color: #14b8a6; box-shadow: 0 0 26px rgba(20,184,166,.3); }
.fcard:nth-child(even) { margin-top: 18px; }
.fcard .ic { width: 38px; height: 38px; border-radius: 10px; background: rgba(20,184,166,.16);
  display: flex; align-items: center; justify-content: center; font-size: 1.2rem; }
.fcard b { display: block; margin-top: 10px; color: #f0fbfa; font-size: 1.15rem; }
.fcard span { color: #7fa3ab; font-size: .72rem; letter-spacing: .06em; font-weight: 600; }

[data-testid="stChatMessage"] {
  background: #0f2f3a; border: 1px solid #1b4a57; border-radius: 16px; padding: 12px 16px;
  box-shadow: 0 6px 18px rgba(0,0,0,.25);
}
[data-testid="stChatInput"] { border: 1px solid #14b8a6; border-radius: 14px; background: #0f2f3a; }
[data-testid="stChatInput"] textarea { color: #e6f7f5; }
[data-testid="stExpander"] { border: 1px solid #1b4a57; border-radius: 12px; background: #0b252e; }

.stButton button, [data-testid="stDownloadButton"] button, [data-testid="stFileUploader"] button {
  background: #14b8a6; color: #04141a; border: none; border-radius: 10px; font-weight: 700;
}
.stButton button:hover, [data-testid="stDownloadButton"] button:hover, [data-testid="stFileUploader"] button:hover {
  background: #2dd4bf; color: #04141a; box-shadow: 0 0 18px rgba(20,184,166,.55);
}
[data-testid="stFileUploader"] section {
  border: 1.5px dashed #14b8a6; border-radius: 14px; background: rgba(20,184,166,.08);
}
</style>
"""
HERO = r"""
<div class="hero">
  <div class="hero-left">
    <span class="badge">● AI-Powered Analytics</span>
    <h1>Talk to Your Data<br>with <span>AI</span></h1>
    <p>Upload your CSV files and turn complex data into actionable insights, charts, SQL and anomaly alerts, just by asking.</p>
    <div class="small">WHAT YOU CAN DO</div>
    <span class="chip">Multi-file CSV</span><span class="chip">SQL</span><span class="chip">Charts</span>
    <span class="chip">Anomalies</span><span class="chip">Data Quality</span>
  </div>
  <div class="hero-right">
    <div class="fcard"><div class="ic">💬</div><b>Ask Anything</b><span>PLAIN ENGLISH</span></div>
    <div class="fcard"><div class="ic">📈</div><b>Smart Charts</b><span>BAR, LINE, PIE</span></div>
    <div class="fcard"><div class="ic">🧮</div><b>SQL Generated</b><span>SEE THE QUERY</span></div>
    <div class="fcard"><div class="ic">🚨</div><b>Anomaly Alerts</b><span>WITH REASONS</span></div>
  </div>
</div>
"""
def apply_style() -> None:
    st.markdown(CSS, unsafe_allow_html=True)

def render_hero() -> None:
    st.markdown(HERO, unsafe_allow_html=True)
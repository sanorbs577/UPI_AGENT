import os
import time
import pandas as pd
import streamlit as st
from databricks.sdk import WorkspaceClient

ENDPOINT = os.environ.get("ENDPOINT_NAME", "upi-pulse-agent")
WAREHOUSE_ID = os.environ.get("WAREHOUSE_ID", "")

st.set_page_config(page_title="UPI Pulse", page_icon="💳", layout="wide")

# ---------- Styling ----------
st.markdown("""
<style>
.block-container {padding-top: 1.2rem; max-width: 1200px;}
.hero {background: linear-gradient(120deg, #0F4C5C 0%, #1B7F8E 60%, #2FB5A4 100%);
       padding: 26px 30px; border-radius: 16px; color: #fff; margin-bottom: 18px;}
.hero h1 {margin: 0; font-size: 2rem; color: #fff;}
.hero p {margin: 6px 0 0 0; opacity: .9; font-size: 1rem;}
.kpi {background: rgba(27,127,142,.08); border: 1px solid rgba(27,127,142,.25);
      border-radius: 14px; padding: 14px 18px;}
.kpi .label {font-size: .78rem; text-transform: uppercase; letter-spacing: .06em; opacity: .7;}
.kpi .value {font-size: 1.7rem; font-weight: 700; line-height: 1.2;}
.kpi .delta {font-size: .85rem; color: #1a9e6b;}
.kpi .delta.neg {color: #d6455d;}
.footer {text-align: center; opacity: .6; font-size: .8rem; margin-top: 28px;}
div[data-testid="stChatMessage"] {border-radius: 14px; padding: 10px 14px;}
section[data-testid="stSidebar"] .stButton button {text-align: left; border-radius: 10px;}
#MainMenu, footer {visibility: hidden;}
</style>
""", unsafe_allow_html=True)

st.markdown("""
<div class="hero">
  <h1>💳 UPI Pulse</h1>
  <p>AI analyst for India's digital payments. Ask in plain English; answers come from governed data.</p>
</div>
""", unsafe_allow_html=True)


# ---------- Clients ----------
@st.cache_resource
def get_ws():
    return WorkspaceClient()


@st.cache_resource
def get_client():
    return get_ws().serving_endpoints.get_open_ai_client()


@st.cache_data(ttl=600, show_spinner=False)
def run_sql(sql: str) -> pd.DataFrame:
    if not WAREHOUSE_ID:
        return pd.DataFrame()
    r = get_ws().statement_execution.execute_statement(
        warehouse_id=WAREHOUSE_ID, statement=sql, wait_timeout="30s")
    if not r.result or not r.result.data_array:
        return pd.DataFrame()
    cols = [c.name for c in r.manifest.schema.columns]
    return pd.DataFrame(r.result.data_array, columns=cols)


client = get_client()

# ---------- Data for KPIs / charts ----------
monthly = pd.DataFrame()
try:
    monthly = run_sql("""SELECT month_start, volume_billions, value_trillions_inr,
        avg_ticket_size_inr, volume_yoy FROM workspace.upi.gold_monthly_upi
        ORDER BY month_start""")
    for c in monthly.columns[1:]:
        monthly[c] = pd.to_numeric(monthly[c], errors="coerce")
    if not monthly.empty:
        monthly["month_start"] = pd.to_datetime(monthly["month_start"])
except Exception:
    monthly = pd.DataFrame()


def kpi(label, value, delta=None):
    cls = "delta neg" if (delta is not None and delta < 0) else "delta"
    d = "" if delta is None or pd.isna(delta) else f'<div class="{cls}">{delta:+.1%} YoY</div>'
    return f'<div class="kpi"><div class="label">{label}</div><div class="value">{value}</div>{d}</div>'


if not monthly.empty:
    last = monthly.iloc[-1]
    month_label = last["month_start"].strftime("%b %Y")
    c1, c2, c3, c4 = st.columns(4)
    c1.markdown(kpi(f"Volume · {month_label}", f"{last['volume_billions']:.2f} B", last["volume_yoy"]), unsafe_allow_html=True)
    c2.markdown(kpi("Value (INR trillions)", f"₹{last['value_trillions_inr']:.2f} T"), unsafe_allow_html=True)
    c3.markdown(kpi("Avg ticket size", f"₹{last['avg_ticket_size_inr']:.0f}"), unsafe_allow_html=True)
    c4.markdown(kpi("Months of data", f"{len(monthly)}"), unsafe_allow_html=True)
    st.write("")

# ---------- State ----------
EXAMPLES = [
    "Which category had the most transactions in 2024?",
    "What was UPI volume in the latest month?",
    "What was volume growth between 2024-01-01 and 2025-01-01?",
    "How has average ticket size changed over time?",
    "Should I buy a fintech stock?",
]
if "messages" not in st.session_state:
    st.session_state.messages = []
if "pending" not in st.session_state:
    st.session_state.pending = None

with st.sidebar:
    st.subheader("Try asking")
    for q in EXAMPLES:
        if st.button(q, use_container_width=True):
            st.session_state.pending = q
    st.divider()
    if st.button("🧹 Clear chat", use_container_width=True):
        st.session_state.messages = []
        st.session_state.pending = None
        st.rerun()
    st.caption(f"Agent endpoint: `{ENDPOINT}`")
    st.caption("Data: PhonePe Pulse, NPCI, RBI (via Kaggle, CDLA-Permissive-2.0).")


def parse_response(resp):
    text, tools = "", []
    try:
        text = resp.output_text or ""
    except Exception:
        pass
    for item in getattr(resp, "output", []) or []:
        d = item.model_dump() if hasattr(item, "model_dump") else dict(item)
        t = d.get("type", "")
        if t == "function_call":
            tools.append(d.get("name", "tool"))
        elif t == "message" and not text:
            for c in d.get("content", []) or []:
                text += c.get("text", "") or ""
    return text.strip() or "No answer returned.", tools


def ask(history):
    payload = [{"role": m["role"], "content": m["content"]} for m in history]
    t0 = time.time()
    resp = client.responses.create(model=ENDPOINT, input=payload)
    answer, tools = parse_response(resp)
    return answer, tools, round(time.time() - t0, 1)


def show_msg(m):
    with st.chat_message(m["role"], avatar="🧑‍💻" if m["role"] == "user" else "🤖"):
        st.markdown(m["content"])
        if m["role"] == "assistant":
            if m.get("tools"):
                st.caption("🔧 Tools: " + ", ".join(m["tools"]))
            if m.get("secs") is not None:
                st.caption(f"⏱ {m['secs']}s")


# ---------- Layout ----------
tab_chat, tab_trends = st.tabs(["💬 Ask the analyst", "📈 Trends"])

with tab_trends:
    if monthly.empty:
        st.info("Charts need a SQL warehouse. Add the WAREHOUSE_ID resource to enable them.")
    else:
        a, b = st.columns(2)
        with a:
            st.markdown("**Monthly volume (billions)**")
            st.line_chart(monthly.set_index("month_start")["volume_billions"])
        with b:
            st.markdown("**Average ticket size (INR)**")
            st.line_chart(monthly.set_index("month_start")["avg_ticket_size_inr"])
        try:
            cat = run_sql("""SELECT category, SUM(txn_count) AS txns
                FROM workspace.upi.gold_quarterly_category
                WHERE year = (SELECT MAX(year) FROM workspace.upi.gold_quarterly_category)
                GROUP BY category ORDER BY txns DESC""")
            if not cat.empty:
                cat["txns"] = pd.to_numeric(cat["txns"])
                st.markdown("**Transactions by category (latest year)**")
                st.bar_chart(cat.set_index("category")["txns"])
        except Exception:
            pass

with tab_chat:
    if not st.session_state.messages:
        st.info("Ask a question below or pick an example from the sidebar.")
    for m in st.session_state.messages:
        show_msg(m)

prompt = st.chat_input("Ask about UPI volumes, categories or growth...")
if st.session_state.pending:
    prompt = st.session_state.pending
    st.session_state.pending = None

if prompt:
    st.session_state.messages.append({"role": "user", "content": prompt})
    with tab_chat:
        show_msg(st.session_state.messages[-1])
        with st.chat_message("assistant", avatar="🤖"):
            with st.spinner("Analysing the data..."):
                try:
                    answer, tools, secs = ask(st.session_state.messages)
                except Exception as e:
                    answer, tools, secs = f"Sorry, the agent could not answer. Details: {e}", [], None
        msg = {"role": "assistant", "content": answer, "tools": tools, "secs": secs}
        st.session_state.messages.append(msg)
        show_msg(msg)

st.markdown(
    '<div class="footer">Independent learning project. Not affiliated with Databricks, NPCI, PhonePe or RBI. '
    'Not financial advice. AI answers may contain errors.</div>', unsafe_allow_html=True)
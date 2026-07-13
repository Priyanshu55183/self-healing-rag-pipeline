"""
Self-Healing RAG Pipeline — Premium Streamlit Dashboard.

A stunning, resume-worthy interactive UI featuring:
- Glassmorphism dark theme with gradient accents
- Animated pipeline flow visualizer
- Radial confidence gauges
- Document funnel visualization
- Healing timeline with event cards
- Step-level performance profiling
- Interactive chat with source citations
"""

import sys
import time
import math
from pathlib import Path

import streamlit as st

# Add project root to path
PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from src.pipeline.graph import SelfHealingRAGPipeline
from src.vectorstore.store_manager import VectorStoreManager


# ─────────────────────────────────────────
# Page Configuration
# ─────────────────────────────────────────
st.set_page_config(
    page_title="Self-Healing RAG Pipeline",
    page_icon="🩺",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ─────────────────────────────────────────
# Premium CSS — Glassmorphism Dark Theme
# ─────────────────────────────────────────
st.markdown("""
<style>
    /* ── Import Google Font ── */
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700;800;900&display=swap');

    /* ── Global Theme ── */
    .stApp {
        background: #0a0a1a;
        font-family: 'Inter', sans-serif;
    }

    /* ── Hide default Streamlit elements ── */
    #MainMenu {visibility: hidden;}
    footer {visibility: hidden;}
    header {visibility: hidden;}

    /* ── Sidebar Styling ── */
    section[data-testid="stSidebar"] {
        background: linear-gradient(180deg, #0d0d26 0%, #12122e 100%);
        border-right: 1px solid rgba(99, 102, 241, 0.15);
    }
    section[data-testid="stSidebar"] .stMarkdown h2 {
        color: #c4b5fd;
        font-weight: 700;
        font-size: 1.1rem;
        letter-spacing: 0.5px;
    }
    section[data-testid="stSidebar"] .stMarkdown h3 {
        color: #a5b4fc;
        font-weight: 600;
        font-size: 0.95rem;
    }

    /* ── Hero Header ── */
    .hero-container {
        text-align: center;
        padding: 2rem 1rem 1rem;
        margin-bottom: 0.5rem;
    }
    .hero-title {
        font-size: 2.6rem;
        font-weight: 900;
        letter-spacing: -1px;
        background: linear-gradient(135deg, #818cf8 0%, #c084fc 40%, #f472b6 80%, #fb923c 100%);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        background-clip: text;
        margin-bottom: 0.3rem;
        line-height: 1.2;
    }
    .hero-subtitle {
        font-size: 1.05rem;
        color: #94a3b8;
        font-weight: 400;
        letter-spacing: 0.3px;
    }
    .hero-tagline {
        display: inline-flex;
        align-items: center;
        gap: 8px;
        margin-top: 1rem;
        padding: 6px 16px;
        background: rgba(99, 102, 241, 0.1);
        border: 1px solid rgba(99, 102, 241, 0.25);
        border-radius: 999px;
        color: #a5b4fc;
        font-size: 0.8rem;
        font-weight: 500;
        letter-spacing: 0.5px;
    }

    /* ── Glass Card Base ── */
    .glass-card {
        background: rgba(15, 15, 35, 0.7);
        backdrop-filter: blur(20px);
        -webkit-backdrop-filter: blur(20px);
        border: 1px solid rgba(99, 102, 241, 0.12);
        border-radius: 16px;
        padding: 1.5rem;
        margin-bottom: 1rem;
        transition: border-color 0.3s ease, box-shadow 0.3s ease;
    }
    .glass-card:hover {
        border-color: rgba(99, 102, 241, 0.3);
        box-shadow: 0 0 30px rgba(99, 102, 241, 0.06);
    }

    /* ── Section Headers ── */
    .section-header {
        display: flex;
        align-items: center;
        gap: 10px;
        margin-bottom: 1.2rem;
    }
    .section-icon {
        width: 36px;
        height: 36px;
        border-radius: 10px;
        display: flex;
        align-items: center;
        justify-content: center;
        font-size: 1.1rem;
        flex-shrink: 0;
    }
    .section-title {
        font-size: 1rem;
        font-weight: 700;
        color: #e2e8f0;
        letter-spacing: 0.3px;
    }
    .section-subtitle {
        font-size: 0.75rem;
        color: #64748b;
        font-weight: 400;
    }

    /* ── Confidence Gauges ── */
    .gauge-container {
        display: flex;
        justify-content: center;
        gap: 2.5rem;
        flex-wrap: wrap;
        padding: 0.5rem 0;
    }
    .gauge-item {
        text-align: center;
        min-width: 120px;
    }
    .gauge-ring {
        position: relative;
        width: 100px;
        height: 100px;
        margin: 0 auto 10px;
    }
    .gauge-ring svg {
        transform: rotate(-90deg);
    }
    .gauge-ring .bg-circle {
        fill: none;
        stroke: rgba(255,255,255,0.06);
        stroke-width: 8;
    }
    .gauge-ring .fg-circle {
        fill: none;
        stroke-width: 8;
        stroke-linecap: round;
        transition: stroke-dashoffset 1s ease;
    }
    .gauge-value {
        position: absolute;
        top: 50%;
        left: 50%;
        transform: translate(-50%, -50%);
        font-size: 1.3rem;
        font-weight: 800;
        color: #f1f5f9;
    }
    .gauge-label {
        font-size: 0.78rem;
        font-weight: 600;
        color: #94a3b8;
        letter-spacing: 0.3px;
    }
    .gauge-sub {
        font-size: 0.68rem;
        color: #475569;
        margin-top: 2px;
    }

    /* ── Metric Mini Cards ── */
    .metric-row {
        display: grid;
        grid-template-columns: repeat(auto-fit, minmax(130px, 1fr));
        gap: 0.75rem;
        margin-top: 1rem;
    }
    .metric-mini {
        background: rgba(255,255,255,0.03);
        border: 1px solid rgba(255,255,255,0.06);
        border-radius: 12px;
        padding: 0.85rem 1rem;
        text-align: center;
        transition: all 0.25s ease;
    }
    .metric-mini:hover {
        background: rgba(255,255,255,0.05);
        border-color: rgba(255,255,255,0.12);
        transform: translateY(-1px);
    }
    .metric-mini-value {
        font-size: 1.5rem;
        font-weight: 800;
        color: #f1f5f9;
        line-height: 1;
    }
    .metric-mini-label {
        font-size: 0.7rem;
        font-weight: 500;
        color: #64748b;
        margin-top: 5px;
        text-transform: uppercase;
        letter-spacing: 0.8px;
    }

    /* ── Pipeline Flow Visualizer ── */
    .pipeline-flow {
        display: flex;
        align-items: center;
        justify-content: center;
        gap: 0;
        padding: 1rem 0;
        overflow-x: auto;
        flex-wrap: wrap;
    }
    .flow-step {
        display: flex;
        flex-direction: column;
        align-items: center;
        gap: 6px;
        min-width: 80px;
        position: relative;
    }
    .flow-node {
        width: 44px;
        height: 44px;
        border-radius: 12px;
        display: flex;
        align-items: center;
        justify-content: center;
        font-size: 1.2rem;
        transition: all 0.3s ease;
        position: relative;
    }
    .flow-node-active {
        box-shadow: 0 0 20px rgba(34, 197, 94, 0.3);
    }
    .flow-node-healed {
        box-shadow: 0 0 20px rgba(251, 146, 60, 0.3);
    }
    .flow-label {
        font-size: 0.6rem;
        color: #64748b;
        font-weight: 600;
        text-transform: uppercase;
        letter-spacing: 0.5px;
        text-align: center;
        max-width: 70px;
    }
    .flow-arrow {
        color: #334155;
        font-size: 1rem;
        margin: 0 2px;
        align-self: center;
        margin-bottom: 18px;
    }
    .flow-timing {
        font-size: 0.55rem;
        color: #475569;
        font-weight: 500;
    }

    /* ── Document Funnel ── */
    .funnel-container {
        padding: 0.5rem 0;
    }
    .funnel-step {
        display: flex;
        align-items: center;
        gap: 12px;
        margin-bottom: 8px;
    }
    .funnel-bar-bg {
        flex: 1;
        height: 28px;
        background: rgba(255,255,255,0.03);
        border-radius: 8px;
        overflow: hidden;
        position: relative;
    }
    .funnel-bar-fill {
        height: 100%;
        border-radius: 8px;
        display: flex;
        align-items: center;
        padding: 0 12px;
        transition: width 0.8s ease;
    }
    .funnel-bar-text {
        font-size: 0.72rem;
        font-weight: 600;
        color: #fff;
        white-space: nowrap;
    }
    .funnel-count {
        font-size: 1.1rem;
        font-weight: 800;
        color: #f1f5f9;
        min-width: 28px;
        text-align: right;
    }
    .funnel-label {
        font-size: 0.72rem;
        color: #94a3b8;
        font-weight: 500;
        min-width: 75px;
    }

    /* ── Healing Timeline ── */
    .timeline {
        position: relative;
        padding-left: 24px;
    }
    .timeline::before {
        content: '';
        position: absolute;
        left: 8px;
        top: 0;
        bottom: 0;
        width: 2px;
        background: linear-gradient(180deg, rgba(251, 146, 60, 0.5), rgba(99, 102, 241, 0.2));
        border-radius: 2px;
    }
    .timeline-event {
        position: relative;
        margin-bottom: 1rem;
        padding: 0.85rem 1rem;
        background: rgba(251, 146, 60, 0.05);
        border: 1px solid rgba(251, 146, 60, 0.15);
        border-radius: 12px;
        transition: all 0.25s ease;
    }
    .timeline-event:hover {
        background: rgba(251, 146, 60, 0.08);
        border-color: rgba(251, 146, 60, 0.3);
    }
    .timeline-event::before {
        content: '';
        position: absolute;
        left: -20px;
        top: 16px;
        width: 10px;
        height: 10px;
        border-radius: 50%;
        background: #fb923c;
        box-shadow: 0 0 10px rgba(251, 146, 60, 0.5);
    }
    .timeline-event-type {
        font-size: 0.78rem;
        font-weight: 700;
        color: #fb923c;
        text-transform: uppercase;
        letter-spacing: 0.5px;
    }
    .timeline-event-detail {
        font-size: 0.75rem;
        color: #94a3b8;
        margin-top: 4px;
        line-height: 1.5;
    }

    /* ── Status Badges ── */
    .status-badge {
        display: inline-flex;
        align-items: center;
        gap: 6px;
        padding: 5px 14px;
        border-radius: 999px;
        font-size: 0.78rem;
        font-weight: 600;
        letter-spacing: 0.3px;
    }
    .badge-pass {
        background: rgba(34, 197, 94, 0.1);
        color: #4ade80;
        border: 1px solid rgba(34, 197, 94, 0.2);
    }
    .badge-heal {
        background: rgba(251, 146, 60, 0.1);
        color: #fb923c;
        border: 1px solid rgba(251, 146, 60, 0.2);
    }
    .badge-web {
        background: rgba(56, 189, 248, 0.1);
        color: #38bdf8;
        border: 1px solid rgba(56, 189, 248, 0.2);
    }

    /* ── Step Timing Bars ── */
    .timing-step {
        display: flex;
        align-items: center;
        gap: 10px;
        margin-bottom: 6px;
    }
    .timing-label {
        font-size: 0.72rem;
        color: #94a3b8;
        font-weight: 500;
        min-width: 120px;
        text-align: right;
    }
    .timing-bar-bg {
        flex: 1;
        height: 18px;
        background: rgba(255,255,255,0.03);
        border-radius: 6px;
        overflow: hidden;
    }
    .timing-bar-fill {
        height: 100%;
        border-radius: 6px;
        display: flex;
        align-items: center;
        padding-left: 8px;
        transition: width 0.6s ease;
    }
    .timing-value {
        font-size: 0.65rem;
        font-weight: 600;
        color: rgba(255,255,255,0.8);
        white-space: nowrap;
    }

    /* ── Source Cards ── */
    .source-card {
        background: rgba(255,255,255,0.02);
        border: 1px solid rgba(255,255,255,0.06);
        border-radius: 12px;
        padding: 1rem;
        margin-bottom: 0.75rem;
        transition: all 0.25s ease;
    }
    .source-card:hover {
        border-color: rgba(99, 102, 241, 0.2);
        background: rgba(255,255,255,0.04);
    }
    .source-header {
        display: flex;
        align-items: center;
        justify-content: space-between;
        margin-bottom: 8px;
    }
    .source-name {
        font-size: 0.8rem;
        font-weight: 600;
        color: #a5b4fc;
    }
    .source-badge {
        font-size: 0.65rem;
        padding: 2px 8px;
        border-radius: 6px;
        background: rgba(99, 102, 241, 0.1);
        color: #818cf8;
        font-weight: 600;
    }
    .source-content {
        font-size: 0.78rem;
        color: #64748b;
        line-height: 1.6;
        border-left: 2px solid rgba(99, 102, 241, 0.2);
        padding-left: 12px;
    }

    /* ── Empty State ── */
    .empty-state {
        text-align: center;
        padding: 3rem 2rem;
    }
    .empty-icon {
        font-size: 3rem;
        margin-bottom: 1rem;
        opacity: 0.4;
    }
    .empty-title {
        font-size: 1.1rem;
        font-weight: 600;
        color: #475569;
        margin-bottom: 0.5rem;
    }
    .empty-text {
        font-size: 0.85rem;
        color: #334155;
        line-height: 1.6;
    }

    /* ── Sidebar Stats ── */
    .stat-pill {
        display: inline-flex;
        align-items: center;
        gap: 6px;
        padding: 6px 12px;
        background: rgba(99, 102, 241, 0.08);
        border: 1px solid rgba(99, 102, 241, 0.15);
        border-radius: 10px;
        margin: 4px 4px 4px 0;
    }
    .stat-pill-value {
        font-size: 0.85rem;
        font-weight: 700;
        color: #c4b5fd;
    }
    .stat-pill-label {
        font-size: 0.7rem;
        color: #64748b;
        font-weight: 500;
    }

    /* ── Chat overrides ── */
    .stChatMessage {
        background: rgba(15, 15, 35, 0.5) !important;
        border: 1px solid rgba(99, 102, 241, 0.08) !important;
        border-radius: 14px !important;
    }

    /* ── Tech stack pills ── */
    .tech-stack {
        display: flex;
        flex-wrap: wrap;
        gap: 6px;
        justify-content: center;
        margin-top: 0.5rem;
    }
    .tech-pill {
        padding: 3px 10px;
        border-radius: 6px;
        font-size: 0.65rem;
        font-weight: 600;
        letter-spacing: 0.3px;
    }
</style>
""", unsafe_allow_html=True)


# ─────────────────────────────────────────
# Helper Functions
# ─────────────────────────────────────────
def build_gauge_svg(value: float, color: str, size: int = 100) -> str:
    """Build an SVG radial gauge."""
    radius = 40
    circumference = 2 * math.pi * radius
    offset = circumference * (1 - value)
    return f"""
    <div class="gauge-ring" style="width:{size}px;height:{size}px;">
        <svg width="{size}" height="{size}" viewBox="0 0 100 100">
            <circle class="bg-circle" cx="50" cy="50" r="{radius}"/>
            <circle class="fg-circle" cx="50" cy="50" r="{radius}"
                stroke="{color}"
                stroke-dasharray="{circumference}"
                stroke-dashoffset="{offset}"/>
        </svg>
        <div class="gauge-value">{value:.0%}</div>
    </div>
    """


def build_pipeline_flow(metrics: dict) -> str:
    """Build the pipeline flow visualizer HTML."""
    timings = metrics.get("step_timings", {})
    healing_events = metrics.get("healing_events", [])
    event_types = [e.get("type", "") for e in healing_events]

    steps = [
        ("🔍", "Query\nEnhance", "enhance_query", "#818cf8", False),
        ("📥", "Retrieve", "retrieve", "#38bdf8", False),
        ("📋", "CRAG\nGrade", "grade_documents", "#a78bfa", "web_fallback" in event_types),
        ("🏆", "Rerank", "rerank", "#34d399", False),
        ("🤖", "Generate", "generate_0", "#f472b6", "hallucination_detected" in event_types),
        ("🛡️", "Halluc.\nCheck", "hallucination_check_0", "#fb923c", "hallucination_detected" in event_types),
        ("✅", "Validate", "validate_answer", "#4ade80", "answer_not_relevant" in event_types),
    ]

    html = '<div class="pipeline-flow">'
    for i, (icon, label, key, color, healed) in enumerate(steps):
        timing = timings.get(key, 0)
        node_class = "flow-node-healed" if healed else "flow-node-active"
        bg = f"rgba(251, 146, 60, 0.15)" if healed else f"rgba(255,255,255,0.05)"
        border = f"rgba(251, 146, 60, 0.4)" if healed else f"{color}33"

        html += f"""
        <div class="flow-step">
            <div class="flow-node {node_class}"
                 style="background:{bg}; border: 1.5px solid {border};">
                {icon}
            </div>
            <div class="flow-label">{label.replace(chr(10), '<br>')}</div>
            <div class="flow-timing">{timing:.0f}ms</div>
        </div>
        """
        if i < len(steps) - 1:
            html += '<div class="flow-arrow">→</div>'

    html += '</div>'
    return html


def build_funnel(metrics: dict) -> str:
    """Build the document funnel visualization."""
    retrieved = metrics.get("docs_retrieved", 0)
    relevant = metrics.get("docs_relevant", 0)
    reranked = metrics.get("docs_reranked", 0)
    max_docs = max(retrieved, 1)

    rows = [
        ("Retrieved", retrieved, f"linear-gradient(90deg, #818cf8, #6366f1)", max_docs),
        ("After CRAG", relevant, f"linear-gradient(90deg, #a78bfa, #8b5cf6)", max_docs),
        ("After Rerank", reranked, f"linear-gradient(90deg, #34d399, #059669)", max_docs),
    ]

    html = '<div class="funnel-container">'
    for label, count, gradient, max_val in rows:
        pct = (count / max_val * 100) if max_val > 0 else 0
        html += f"""
        <div class="funnel-step">
            <div class="funnel-label">{label}</div>
            <div class="funnel-bar-bg">
                <div class="funnel-bar-fill" style="width:{max(pct, 8)}%; background:{gradient};">
                    <span class="funnel-bar-text">{count} docs</span>
                </div>
            </div>
            <div class="funnel-count">{count}</div>
        </div>
        """
    html += '</div>'
    return html


def build_timing_bars(timings: dict) -> str:
    """Build step timing horizontal bar chart."""
    if not timings:
        return "<p style='color:#475569;font-size:0.8rem;'>No timing data yet</p>"

    # Clean up timing names
    name_map = {
        "enhance_query": "Query Enhancement",
        "retrieve": "Retrieval",
        "grade_documents": "CRAG Grading",
        "web_search": "Web Fallback",
        "rerank": "Reranking",
        "validate_answer": "Validation",
    }

    max_time = max(timings.values()) if timings else 1
    colors = ["#818cf8", "#38bdf8", "#a78bfa", "#22d3ee", "#34d399", "#f472b6", "#fb923c", "#fbbf24"]

    html = ""
    for i, (key, ms) in enumerate(timings.items()):
        # Clean up names
        if key in name_map:
            display = name_map[key]
        elif key.startswith("generate_"):
            attempt = key.split("_")[1]
            display = f"Generation #{int(attempt)+1}"
        elif key.startswith("hallucination_check_"):
            attempt = key.split("_")[-1]
            display = f"Halluc. Check #{int(attempt)+1}"
        elif key.startswith("rewrite_"):
            display = f"Query Rewrite"
        else:
            display = key.replace("_", " ").title()

        pct = (ms / max_time * 100) if max_time > 0 else 0
        color = colors[i % len(colors)]

        html += f"""
        <div class="timing-step">
            <div class="timing-label">{display}</div>
            <div class="timing-bar-bg">
                <div class="timing-bar-fill" style="width:{max(pct, 5)}%; background:{color}44; border-left: 3px solid {color};">
                    <span class="timing-value">{ms:.0f}ms</span>
                </div>
            </div>
        </div>
        """
    return html


def build_healing_timeline(events: list) -> str:
    """Build the healing events timeline."""
    if not events:
        return ""

    type_labels = {
        "web_fallback": ("🌐 Web Search Fallback", "Local documents were insufficient — fetched fresh results from the web"),
        "hallucination_detected": ("🛡️ Hallucination Detected", ""),
        "answer_not_relevant": ("🎯 Answer Off-Topic", ""),
        "query_rewrite": ("🔄 Query Rewritten", ""),
        "doc_filter": ("📋 Document Filtered", ""),
    }

    html = '<div class="timeline">'
    for event in events:
        etype = event.get("type", "unknown")
        label, default_detail = type_labels.get(etype, (f"🩺 {etype}", ""))

        details = []
        if etype == "hallucination_detected":
            conf = event.get("confidence", 0)
            claims = event.get("claims", [])
            details.append(f"Confidence: {conf:.2f}")
            if claims:
                details.append("Ungrounded: " + "; ".join(claims[:3]))
            details.append(f"Attempt #{event.get('attempt', '?')}")
        elif etype == "web_fallback":
            details.append(default_detail)
            details.append(f"{event.get('web_results', 0)} results fetched")
        elif etype == "query_rewrite":
            details.append(f"New query: \"{event.get('new_query', '...')}\"")
        elif etype == "answer_not_relevant":
            details.append(event.get("reason", "Answer didn't address the question"))
        else:
            details.append(str(event))

        detail_html = "<br>".join(details)
        html += f"""
        <div class="timeline-event">
            <div class="timeline-event-type">{label}</div>
            <div class="timeline-event-detail">{detail_html}</div>
        </div>
        """
    html += '</div>'
    return html


# ─────────────────────────────────────────
# Initialize Session State
# ─────────────────────────────────────────
if "messages" not in st.session_state:
    st.session_state.messages = []
if "pipeline" not in st.session_state:
    st.session_state.pipeline = None
if "store_manager" not in st.session_state:
    st.session_state.store_manager = None
if "pipeline_results" not in st.session_state:
    st.session_state.pipeline_results = []


def init_pipeline():
    """Initialize the pipeline and store manager."""
    if st.session_state.store_manager is None:
        st.session_state.store_manager = VectorStoreManager()
    if st.session_state.pipeline is None:
        st.session_state.pipeline = SelfHealingRAGPipeline(
            store=st.session_state.store_manager.store
        )


# ─────────────────────────────────────────
# Sidebar — Document Management
# ─────────────────────────────────────────
with st.sidebar:
    st.markdown("""
    <div style="text-align:center; padding: 1rem 0 0.5rem;">
        <div style="font-size:2rem;">🩺</div>
        <div style="font-size:0.85rem; font-weight:700; color:#c4b5fd; letter-spacing:1px; margin-top:4px;">
            SELF-HEALING RAG
        </div>
    </div>
    """, unsafe_allow_html=True)

    st.markdown("---")
    st.markdown("## 📚 Knowledge Base")

    # File uploader
    uploaded_files = st.file_uploader(
        "Upload documents",
        type=["pdf", "txt", "md", "docx"],
        accept_multiple_files=True,
        help="Upload PDFs, text files, markdown, or Word documents",
    )

    if uploaded_files and st.button("📥 Ingest Documents", type="primary", use_container_width=True):
        init_pipeline()
        with st.spinner("Processing documents..."):
            for uploaded_file in uploaded_files:
                temp_path = PROJECT_ROOT / "data" / "raw" / uploaded_file.name
                temp_path.parent.mkdir(parents=True, exist_ok=True)
                temp_path.write_bytes(uploaded_file.getvalue())
                chunks = st.session_state.store_manager.ingest_file(str(temp_path))
                st.success(f"✅ {uploaded_file.name} → {chunks} chunks")

    # Manual text input
    st.markdown("---")
    st.markdown("### ✏️ Paste Text")
    manual_text = st.text_area("Paste knowledge text:", height=120, label_visibility="collapsed", placeholder="Paste your knowledge text here...")
    if manual_text and st.button("📥 Ingest Text", use_container_width=True):
        init_pipeline()
        with st.spinner("Processing text..."):
            chunks = st.session_state.store_manager.ingest_text(manual_text)
            st.success(f"✅ Ingested {chunks} chunks")

    # Store Stats
    st.markdown("---")
    st.markdown("### 📊 Store Status")

    col_stat, col_reset = st.columns(2)
    with col_stat:
        if st.button("🔄 Refresh", use_container_width=True):
            init_pipeline()
            stats = st.session_state.store_manager.get_stats()
            st.session_state["store_stats"] = stats

    with col_reset:
        if st.button("🗑️ Reset", use_container_width=True, type="secondary"):
            if st.session_state.store_manager:
                st.session_state.store_manager.reset()
                st.session_state.pipeline = None
                st.session_state.pipeline_results = []
                st.session_state.messages = []
                st.warning("Knowledge base reset!")

    if "store_stats" in st.session_state:
        stats = st.session_state["store_stats"]
        st.markdown(f"""
        <div class="stat-pill">
            <span class="stat-pill-value">{stats.get('total_documents', 0)}</span>
            <span class="stat-pill-label">documents</span>
        </div>
        <div class="stat-pill">
            <span class="stat-pill-value">{stats.get('collection_name', 'N/A')}</span>
            <span class="stat-pill-label">collection</span>
        </div>
        """, unsafe_allow_html=True)

    # Tech stack footer
    st.markdown("---")
    st.markdown("""
    <div style="text-align:center; padding: 0.5rem 0;">
        <div style="font-size:0.65rem; color:#475569; font-weight:600; letter-spacing:0.5px; margin-bottom:8px;">
            POWERED BY
        </div>
        <div class="tech-stack">
            <span class="tech-pill" style="background:rgba(34,197,94,0.1);color:#4ade80;">LangChain</span>
            <span class="tech-pill" style="background:rgba(99,102,241,0.1);color:#818cf8;">LangGraph</span>
            <span class="tech-pill" style="background:rgba(251,146,60,0.1);color:#fb923c;">Groq</span>
            <span class="tech-pill" style="background:rgba(56,189,248,0.1);color:#38bdf8;">ChromaDB</span>
            <span class="tech-pill" style="background:rgba(244,114,182,0.1);color:#f472b6;">RAGAS</span>
        </div>
    </div>
    """, unsafe_allow_html=True)


# ─────────────────────────────────────────
# Hero Header
# ─────────────────────────────────────────
st.markdown("""
<div class="hero-container">
    <div class="hero-title">Self-Healing RAG Pipeline</div>
    <div class="hero-subtitle">An AI system that detects and corrects its own mistakes automatically</div>
    <div class="hero-tagline">
        <span>⚡</span> HyDE &nbsp;→&nbsp; CRAG &nbsp;→&nbsp; Rerank &nbsp;→&nbsp; LLM-as-Judge &nbsp;→&nbsp; Self-Heal
    </div>
</div>
""", unsafe_allow_html=True)


# ─────────────────────────────────────────
# Main Layout — Chat + Analytics
# ─────────────────────────────────────────
col_chat, col_analytics = st.columns([3, 2], gap="large")

with col_chat:
    # Section header
    st.markdown("""
    <div class="section-header">
        <div class="section-icon" style="background:rgba(99,102,241,0.1); border: 1px solid rgba(99,102,241,0.2);">💬</div>
        <div>
            <div class="section-title">Ask Your Knowledge Base</div>
            <div class="section-subtitle">Questions are enhanced, graded, and self-healed automatically</div>
        </div>
    </div>
    """, unsafe_allow_html=True)

    # Display chat history
    for msg in st.session_state.messages:
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])
            if msg["role"] == "assistant" and msg.get("badges"):
                st.markdown(msg["badges"], unsafe_allow_html=True)
            if msg["role"] == "assistant" and msg.get("sources_html"):
                with st.expander("📄 View Source Documents"):
                    st.markdown(msg["sources_html"], unsafe_allow_html=True)

    # Chat input
    if question := st.chat_input("Ask anything about your documents..."):
        init_pipeline()

        # Add user message
        st.session_state.messages.append({"role": "user", "content": question})
        with st.chat_message("user"):
            st.markdown(question)

        # Run pipeline
        with st.chat_message("assistant"):
            with st.spinner("🔍 Retrieving → 📋 Grading → 🏆 Reranking → 🤖 Generating → 🛡️ Validating..."):
                start = time.time()
                result = st.session_state.pipeline.run(question)
                elapsed = time.time() - start

            # Display answer
            st.markdown(result["answer"])

            # Build badges
            metrics = result.get("metrics", {})
            healing_events = metrics.get("healing_events", [])
            badges_html = '<div style="display:flex;gap:8px;flex-wrap:wrap;margin-top:8px;">'
            if healing_events:
                badges_html += '<span class="status-badge badge-heal">🔧 Self-Healed</span>'
            else:
                badges_html += '<span class="status-badge badge-pass">✅ Clean Pass</span>'
            if metrics.get("used_web_fallback"):
                badges_html += '<span class="status-badge badge-web">🌐 Web Fallback</span>'
            total_ms = result.get("total_time_ms", 0)
            badges_html += f'<span class="status-badge" style="background:rgba(255,255,255,0.03);color:#64748b;border:1px solid rgba(255,255,255,0.08);">⏱️ {total_ms:.0f}ms</span>'
            badges_html += '</div>'
            st.markdown(badges_html, unsafe_allow_html=True)

            # Build sources HTML
            sources_html = ""
            for i, source in enumerate(result.get("sources", []), 1):
                sources_html += f"""
                <div class="source-card">
                    <div class="source-header">
                        <span class="source-name">📄 {source.get('source', 'Unknown')}</span>
                        <span class="source-badge">Source {i}</span>
                    </div>
                    <div class="source-content">{source.get('content', '')[:300]}...</div>
                </div>
                """

            # Show sources
            with st.expander("📄 View Source Documents"):
                st.markdown(sources_html, unsafe_allow_html=True)

        # Save to session
        st.session_state.messages.append({
            "role": "assistant",
            "content": result["answer"],
            "badges": badges_html,
            "sources_html": sources_html,
        })
        st.session_state.pipeline_results.append(result)

# ─────────────────────────────────────────
# Right Column — Analytics Dashboard
# ─────────────────────────────────────────
with col_analytics:
    if st.session_state.pipeline_results:
        latest = st.session_state.pipeline_results[-1]
        metrics = latest.get("metrics", {})
        timings = metrics.get("step_timings", {})
        healing_events = metrics.get("healing_events", [])

        # ── Pipeline Flow Visualizer ──
        st.markdown("""
        <div class="glass-card">
            <div class="section-header">
                <div class="section-icon" style="background:rgba(129,140,248,0.1); border: 1px solid rgba(129,140,248,0.2);">⚡</div>
                <div>
                    <div class="section-title">Pipeline Flow</div>
                    <div class="section-subtitle">Step-by-step execution with timing</div>
                </div>
            </div>
        """ + build_pipeline_flow(metrics) + "</div>", unsafe_allow_html=True)

        # ── Confidence Gauges ──
        h_score = metrics.get("hallucination_score", 0) or 0
        r_score = metrics.get("answer_relevancy_score", 0) or 0
        h_color = "#4ade80" if h_score >= 0.8 else "#fbbf24" if h_score >= 0.5 else "#f87171"
        r_color = "#4ade80" if r_score >= 0.8 else "#fbbf24" if r_score >= 0.5 else "#f87171"

        st.markdown(f"""
        <div class="glass-card">
            <div class="section-header">
                <div class="section-icon" style="background:rgba(52,211,153,0.1); border: 1px solid rgba(52,211,153,0.2);">🎯</div>
                <div>
                    <div class="section-title">Quality Scores</div>
                    <div class="section-subtitle">LLM-as-Judge confidence assessments</div>
                </div>
            </div>
            <div class="gauge-container">
                <div class="gauge-item">
                    {build_gauge_svg(h_score, h_color)}
                    <div class="gauge-label">Groundedness</div>
                    <div class="gauge-sub">Hallucination Check</div>
                </div>
                <div class="gauge-item">
                    {build_gauge_svg(r_score, r_color)}
                    <div class="gauge-label">Relevancy</div>
                    <div class="gauge-sub">Answer Validation</div>
                </div>
            </div>
        </div>
        """, unsafe_allow_html=True)

        # ── Metric Mini Cards ──
        total_ms = latest.get("total_time_ms", 0)
        retries = metrics.get("generation_retries", 0)
        rewrites = metrics.get("query_rewrites", 0)

        st.markdown(f"""
        <div class="glass-card">
            <div class="metric-row">
                <div class="metric-mini">
                    <div class="metric-mini-value">{total_ms:.0f}</div>
                    <div class="metric-mini-label">Time (ms)</div>
                </div>
                <div class="metric-mini">
                    <div class="metric-mini-value">{retries}</div>
                    <div class="metric-mini-label">Retries</div>
                </div>
                <div class="metric-mini">
                    <div class="metric-mini-value">{rewrites}</div>
                    <div class="metric-mini-label">Rewrites</div>
                </div>
                <div class="metric-mini">
                    <div class="metric-mini-value">{len(healing_events)}</div>
                    <div class="metric-mini-label">Heals</div>
                </div>
            </div>
        </div>
        """, unsafe_allow_html=True)

        # ── Document Funnel ──
        st.markdown(f"""
        <div class="glass-card">
            <div class="section-header">
                <div class="section-icon" style="background:rgba(129,140,248,0.1); border: 1px solid rgba(129,140,248,0.2);">📊</div>
                <div>
                    <div class="section-title">Document Funnel</div>
                    <div class="section-subtitle">Retrieval → CRAG → Reranking pipeline</div>
                </div>
            </div>
            {build_funnel(metrics)}
        </div>
        """, unsafe_allow_html=True)

        # ── Step Timings ──
        st.markdown(f"""
        <div class="glass-card">
            <div class="section-header">
                <div class="section-icon" style="background:rgba(56,189,248,0.1); border: 1px solid rgba(56,189,248,0.2);">⏱️</div>
                <div>
                    <div class="section-title">Performance Breakdown</div>
                    <div class="section-subtitle">Time spent in each pipeline step</div>
                </div>
            </div>
            {build_timing_bars(timings)}
        </div>
        """, unsafe_allow_html=True)

        # ── Healing Timeline (only if events exist) ──
        if healing_events:
            st.markdown(f"""
            <div class="glass-card" style="border-color: rgba(251, 146, 60, 0.15);">
                <div class="section-header">
                    <div class="section-icon" style="background:rgba(251,146,60,0.1); border: 1px solid rgba(251,146,60,0.2);">🩺</div>
                    <div>
                        <div class="section-title">Healing Timeline</div>
                        <div class="section-subtitle">{len(healing_events)} corrective action(s) taken</div>
                    </div>
                </div>
                {build_healing_timeline(healing_events)}
            </div>
            """, unsafe_allow_html=True)

    else:
        # Empty state
        st.markdown("""
        <div class="glass-card">
            <div class="empty-state">
                <div class="empty-icon">📊</div>
                <div class="empty-title">Analytics Dashboard</div>
                <div class="empty-text">
                    Ask a question to see real-time pipeline metrics,<br>
                    confidence gauges, document funnel, and healing traces.
                </div>
            </div>
        </div>
        """, unsafe_allow_html=True)


# ─────────────────────────────────────────
# Footer
# ─────────────────────────────────────────
st.markdown("""
<div style="text-align:center; padding: 2rem 0 1rem; border-top: 1px solid rgba(255,255,255,0.04); margin-top: 2rem;">
    <div style="font-size:0.75rem; color:#334155; font-weight:500;">
        Built with LangChain · LangGraph · Groq · ChromaDB · Sentence-Transformers · RAGAS
    </div>
    <div style="font-size:0.65rem; color:#1e293b; margin-top:4px;">
        Self-Healing RAG Pipeline — Closed-loop AI with 4 healing layers
    </div>
</div>
""", unsafe_allow_html=True)

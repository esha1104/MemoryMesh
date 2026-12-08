import html

import streamlit as st
import pandas as pd
import plotly.graph_objects as go

from database.db import (
    initialize_database,
    get_all_memories,
    get_memory_relations,
    get_decision_history,
    resolve_disputed_memory
)

from core.llm_memory_extractor import extract_memories_with_llm as extract_memories
from core.memory_manager import process_memory
from services.retrieval import answer_question
from services.llm_answer_service import generate_grounded_answer
from services.graph_builder import create_memory_graph_figure

# ==========================================
# PAGE CONFIGURATION
# ==========================================

st.set_page_config(
    page_title="MemoryMesh",
    page_icon="🧠",
    layout="wide"
)

initialize_database()


# ==========================================
# DESIGN TOKENS
# ==========================================

BG = "#0a0f1e"
SURFACE = "#111a2f"
SURFACE_2 = "#17223c"
LINE = "#25314f"
TEXT = "#e8ecf6"
MUTED = "#8f9bb8"
ACCENT = "#7c9cff"

STATUS_COLORS = {
    "current": "#3ddc97",
    "historical": "#8f9bb8",
    "disputed": "#ffb454",
    "rejected": "#ff6b81",
}

DECISION_COLORS = {
    "NEW": "#3ddc97",
    "UPDATE": "#7c9cff",
    "DUPLICATE": "#8f9bb8",
    "CONTRADICTION": "#ff6b81",
    "COEXIST": "#5eead4",
    "DEPENDENCY": "#c4a7ff",
}

PLOT_FONT = dict(
    family="Plus Jakarta Sans, sans-serif",
    color=TEXT
)


# ==========================================
# CUSTOM STYLING
# ==========================================

st.markdown(f"""
<style>
    @import url('https://fonts.googleapis.com/css2?family=Bricolage+Grotesque:opsz,wght@12..96,500;12..96,700&family=Plus+Jakarta+Sans:wght@400;500;600&display=swap');

    :root {{
        --bg: {BG};
        --surface: {SURFACE};
        --surface-2: {SURFACE_2};
        --line: {LINE};
        --text: {TEXT};
        --muted: {MUTED};
        --accent: {ACCENT};
        --current: {STATUS_COLORS['current']};
        --historical: {STATUS_COLORS['historical']};
        --disputed: {STATUS_COLORS['disputed']};
        --rejected: {STATUS_COLORS['rejected']};
    }}

    html, body, [class*="css"], .stApp {{
        font-family: 'Plus Jakarta Sans', sans-serif;
    }}

    .stApp, .main {{
        background-color: var(--bg);
    }}

    #MainMenu, footer {{
        visibility: hidden;
    }}

    header[data-testid="stHeader"] {{
        background: transparent;
    }}

    .block-container {{
        padding-top: 2rem;
        padding-bottom: 3rem;
        max-width: 1240px;
    }}

    h1, h2, h3, h4 {{
        font-family: 'Bricolage Grotesque', sans-serif;
        letter-spacing: -0.01em;
        color: var(--text);
    }}

    hr {{
        border-color: var(--line) !important;
        opacity: 0.7;
    }}

    /* ---------- Hero ---------- */
    .hero {{
        position: relative;
        overflow: hidden;
        padding: 40px 44px;
        margin-bottom: 26px;
        border-radius: 22px;
        border: 1px solid var(--line);
        background-color: var(--surface);
        background-image:
            radial-gradient(circle at 88% 22%, rgba(124,156,255,0.28) 0, rgba(124,156,255,0) 34%),
            radial-gradient(circle at 1px 1px, rgba(143,155,184,0.22) 1.2px, transparent 1.6px);
        background-size: auto, 22px 22px;
    }}

    .hero-title {{
        font-family: 'Bricolage Grotesque', sans-serif;
        font-weight: 700;
        font-size: 46px;
        line-height: 1.05;
        margin: 0 0 6px 0;
        color: var(--text);
    }}

    .hero-tagline {{
        font-family: 'Bricolage Grotesque', sans-serif;
        font-weight: 500;
        font-size: 20px;
        color: var(--accent);
        margin: 0 0 14px 0;
    }}

    .subtitle {{
        color: var(--muted);
        font-size: 15px;
        line-height: 1.65;
        max-width: 640px;
        margin: 0;
    }}

    /* ---------- Section headings ---------- */
    .section-head {{
        margin: 6px 0 14px 0;
    }}

    .section-head h3 {{
        margin: 0;
        font-size: 24px;
    }}

    .section-head p {{
        margin: 4px 0 0 0;
        color: var(--muted);
        font-size: 14px;
        line-height: 1.6;
        max-width: 720px;
    }}

    /* ---------- Cards ---------- */
    .memory-card {{
        padding: 16px 18px;
        border-radius: 14px;
        background-color: var(--surface);
        border: 1px solid var(--line);
        margin-bottom: 12px;
        color: var(--text);
        line-height: 1.6;
    }}

    .mc-top {{
        display: flex;
        justify-content: space-between;
        align-items: center;
        gap: 10px;
        margin-bottom: 6px;
    }}

    .mc-entity {{
        font-family: 'Bricolage Grotesque', sans-serif;
        font-weight: 700;
        font-size: 16px;
    }}

    .mc-attr {{
        color: var(--muted);
        font-size: 13px;
    }}

    .mc-val {{
        font-weight: 600;
        font-size: 15px;
    }}

    .answer-card {{
        padding: 20px 22px;
        border-radius: 16px;
        background-color: var(--surface);
        border: 1px solid var(--line);
        border-left: 4px solid var(--accent);
        color: var(--text);
        line-height: 1.7;
        margin-bottom: 12px;
    }}

    .compare-card {{
        padding: 18px 20px;
        border-radius: 14px;
        background-color: var(--surface);
        border: 1px solid var(--line);
        margin-bottom: 10px;
    }}

    .compare-card.current {{
        border-left: 4px solid var(--current);
    }}

    .compare-card.disputed {{
        border-left: 4px solid var(--disputed);
    }}

    .compare-card .cc-entity {{
        font-family: 'Bricolage Grotesque', sans-serif;
        font-weight: 700;
        font-size: 17px;
        margin-bottom: 4px;
    }}

    .compare-card .cc-line {{
        color: var(--muted);
        font-size: 14px;
    }}

    .compare-card .cc-line b {{
        color: var(--text);
        font-size: 16px;
    }}

    .feature-card {{
        padding: 18px 20px;
        border-radius: 14px;
        background-color: var(--surface);
        border: 1px solid var(--line);
        height: 100%;
    }}

    .feature-card .fc-icon {{
        font-size: 22px;
        margin-bottom: 8px;
    }}

    .feature-card .fc-title {{
        font-family: 'Bricolage Grotesque', sans-serif;
        font-weight: 700;
        font-size: 16px;
        margin-bottom: 4px;
    }}

    .feature-card .fc-text {{
        color: var(--muted);
        font-size: 13.5px;
        line-height: 1.55;
    }}

    .chip-row {{
        display: flex;
        flex-wrap: wrap;
        gap: 10px;
        margin-top: 6px;
    }}

    .chip {{
        padding: 8px 14px;
        border-radius: 999px;
        border: 1px solid var(--line);
        background-color: var(--surface);
        color: var(--muted);
        font-size: 13px;
    }}

    /* ---------- Status badges ---------- */
    .badge {{
        display: inline-block;
        padding: 3px 10px;
        border-radius: 999px;
        font-size: 12px;
        font-weight: 600;
        border: 1px solid var(--line);
        color: var(--muted);
    }}

    .badge-current {{
        color: var(--current);
        border-color: rgba(61,220,151,0.4);
        background: rgba(61,220,151,0.10);
    }}

    .badge-historical {{
        color: var(--historical);
        border-color: rgba(143,155,184,0.4);
        background: rgba(143,155,184,0.10);
    }}

    .badge-disputed {{
        color: var(--disputed);
        border-color: rgba(255,180,84,0.4);
        background: rgba(255,180,84,0.10);
    }}

    .badge-rejected {{
        color: var(--rejected);
        border-color: rgba(255,107,129,0.4);
        background: rgba(255,107,129,0.10);
    }}

    /* ---------- Tabs ---------- */
    .stTabs [data-baseweb="tab-list"] {{
        gap: 6px;
        padding: 6px;
        flex-wrap: wrap;
        background-color: var(--surface);
        border: 1px solid var(--line);
        border-radius: 14px;
        margin-bottom: 18px;
    }}

    .stTabs [data-baseweb="tab"] {{
        height: 42px;
        padding: 0 16px;
        border-radius: 10px;
        background: transparent;
        color: var(--muted);
        font-weight: 500;
    }}

    .stTabs [data-baseweb="tab"]:hover {{
        color: var(--text);
    }}

    .stTabs [aria-selected="true"] {{
        background-color: var(--surface-2);
        color: var(--text);
        box-shadow: inset 0 0 0 1px var(--accent);
    }}

    .stTabs [data-baseweb="tab-highlight"],
    .stTabs [data-baseweb="tab-border"] {{
        display: none;
    }}

    /* ---------- Metrics ---------- */
    [data-testid="stMetric"] {{
        background-color: var(--surface);
        border: 1px solid var(--line);
        border-radius: 14px;
        padding: 16px 18px;
    }}

    [data-testid="stMetricLabel"] {{
        color: var(--muted);
    }}

    [data-testid="stMetricValue"] {{
        font-family: 'Bricolage Grotesque', sans-serif;
        font-weight: 700;
    }}

    /* ---------- Forms, inputs, buttons ---------- */
    [data-testid="stForm"] {{
        background-color: var(--surface);
        border: 1px solid var(--line);
        border-radius: 16px;
        padding: 22px;
    }}

    [data-baseweb="input"],
    [data-baseweb="select"] > div,
    [data-baseweb="textarea"] {{
        border-radius: 10px !important;
    }}

    .stButton > button,
    [data-testid="stFormSubmitButton"] > button {{
        border-radius: 10px;
        border: 1px solid var(--line);
        background-color: var(--surface-2);
        color: var(--text);
        font-weight: 600;
        padding: 0.55rem 1rem;
        transition: border-color 0.15s ease, transform 0.15s ease;
    }}

    .stButton > button:hover,
    [data-testid="stFormSubmitButton"] > button:hover {{
        border-color: var(--accent);
        color: var(--text);
    }}

    [data-testid="stFormSubmitButton"] > button {{
        background-color: var(--accent);
        border-color: var(--accent);
        color: #0a0f1e;
    }}

    [data-testid="stFormSubmitButton"] > button:hover {{
        color: #0a0f1e;
        filter: brightness(1.08);
    }}

    /* ---------- Expanders, tables, alerts ---------- */
    [data-testid="stExpander"] {{
        background-color: var(--surface);
        border: 1px solid var(--line);
        border-radius: 14px;
    }}

    [data-testid="stDataFrame"] {{
        border: 1px solid var(--line);
        border-radius: 12px;
        overflow: hidden;
    }}

    [data-testid="stAlert"] {{
        border-radius: 12px;
    }}

    .footer {{
        text-align: center;
        color: var(--muted);
        font-size: 13px;
        padding: 6px 0;
    }}

    :focus-visible {{
        outline: 2px solid var(--accent);
        outline-offset: 2px;
    }}
</style>
""", unsafe_allow_html=True)


# ==========================================
# UI HELPERS (presentation only)
# ==========================================

def esc(value):
    return html.escape(str(value))


def status_badge(status):
    status = str(status)
    return (
        f'<span class="badge badge-{esc(status.lower())}">'
        f'{esc(status)}</span>'
    )


def section_header(title, description=None):
    description_html = f"<p>{description}</p>" if description else ""
    st.markdown(
        f'<div class="section-head"><h3>{title}</h3>{description_html}</div>',
        unsafe_allow_html=True
    )


def memory_card_html(memory):
    return (
        '<div class="memory-card">'
        '<div class="mc-top">'
        f'<span class="mc-entity">{esc(memory["entity"])}</span>'
        f'{status_badge(memory["status"])}'
        '</div>'
        f'<span class="mc-attr">{esc(memory["attribute"])}</span><br>'
        f'<span class="mc-val">{esc(memory["value"])}</span>'
        '</div>'
    )


def compare_card_html(kind, entity, attribute, value):
    return (
        f'<div class="compare-card {kind}">'
        f'<div class="cc-entity">{esc(entity)}</div>'
        f'<div class="cc-line">{esc(attribute)}: <b>{esc(value)}</b></div>'
        '</div>'
    )


def style_figure(fig, height):
    fig.update_layout(
        template="plotly_dark",
        height=height,
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=PLOT_FONT
    )
    return fig


# ==========================================
# DATA LOADING
# ==========================================

def load_data():
    memories = get_all_memories()
    relations = get_memory_relations()
    decisions = get_decision_history()

    return memories, relations, decisions


memories, relations, decisions = load_data()


# ==========================================
# HEADER
# ==========================================

st.markdown(
    """
<div class="hero">
<div class="hero-title">🧠 MemoryMesh</div>
<div class="hero-tagline">Conflict-aware long-term AI memory</div>
<p class="subtitle">
An intelligent memory system that detects conflicts, tracks changes,
preserves historical facts, and explains its decisions.
</p>
</div>
""",
    unsafe_allow_html=True
)


# ==========================================
# NAVIGATION TABS
# ==========================================

(
    dashboard_tab,
    add_tab,
    review_tab,
    ask_tab,
    explorer_tab,
    graph_tab,
    history_tab
) = st.tabs([
    "📊 Dashboard",
    "➕ Add Memory",
    "⚖️ Conflict Review",
    "💬 Ask MemoryMesh",
    "🗂️ Memory Explorer",
    "🔗 Relationships",
    "📜 Decision History"
])


# ==========================================
# 1. DASHBOARD
# ==========================================

with dashboard_tab:

    section_header("Memory overview")

    total = len(memories)

    current = sum(
        1 for m in memories if m["status"] == "current"
    )

    historical = sum(
        1 for m in memories if m["status"] == "historical"
    )

    disputed = sum(
        1 for m in memories if m["status"] == "disputed"
    )

    rejected = sum(
        1 for m in memories if m["status"] == "rejected"
    )

    col1, col2, col3, col4, col5 = st.columns(5)

    col1.metric("Total Memories", total)
    col2.metric("Current", current)
    col3.metric("Historical", historical)
    col4.metric("Disputed", disputed)
    col5.metric("Rejected", rejected)

    st.write("")

    left, right = st.columns(2, gap="large")

    with left:
        section_header("Status distribution")

        if total > 0:
            status_data = pd.DataFrame({
                "Status": [
                    "Current",
                    "Historical",
                    "Disputed",
                    "Rejected"
                ],
                "Count": [
                    current,
                    historical,
                    disputed,
                    rejected
                ]
            })

            status_data = status_data[
                status_data["Count"] > 0
            ]

            fig = go.Figure(
                data=[
                    go.Pie(
                        labels=status_data["Status"],
                        values=status_data["Count"],
                        hole=0.62,
                        marker=dict(
                            colors=[
                                STATUS_COLORS[s.lower()]
                                for s in status_data["Status"]
                            ],
                            line=dict(color=BG, width=3)
                        ),
                        textinfo="percent",
                        sort=False
                    )
                ]
            )

            style_figure(fig, 350)

            fig.update_layout(
                margin=dict(l=10, r=10, t=10, b=10),
                legend=dict(orientation="h", y=-0.05),
                annotations=[
                    dict(
                        text=f"<b>{total}</b><br>memories",
                        x=0.5,
                        y=0.5,
                        showarrow=False,
                        font=dict(size=18, color=TEXT)
                    )
                ]
            )

            st.plotly_chart(fig, use_container_width=True)

        else:
            st.info("No memories stored yet.")

    with right:
        section_header("Recent memories")

        if memories:
            recent = sorted(
                memories,
                key=lambda x: x["recorded_at"],
                reverse=True
            )[:5]

            for memory in recent:
                st.markdown(
                    memory_card_html(memory),
                    unsafe_allow_html=True
                )
        else:
            st.info("Add your first memory to get started.")

    st.write("")

    section_header("What MemoryMesh does")

    c1, c2, c3 = st.columns(3, gap="medium")

    c1.markdown(
        '<div class="feature-card">'
        '<div class="fc-icon">🔍</div>'
        '<div class="fc-title">Conflict detection</div>'
        '<div class="fc-text">Identifies contradictory information.</div>'
        '</div>',
        unsafe_allow_html=True
    )

    c2.markdown(
        '<div class="feature-card">'
        '<div class="fc-icon">⏳</div>'
        '<div class="fc-title">Temporal reasoning</div>'
        '<div class="fc-text">Maintains current and historical facts.</div>'
        '</div>',
        unsafe_allow_html=True
    )

    c3.markdown(
        '<div class="feature-card">'
        '<div class="fc-icon">📌</div>'
        '<div class="fc-title">Provenance tracking</div>'
        '<div class="fc-text">Records information sources and confidence.</div>'
        '</div>',
        unsafe_allow_html=True
    )


# ==========================================
# 2. ADD MEMORY
# ==========================================

with add_tab:

    section_header(
        "Add new information",
        "Enter a statement. MemoryMesh will extract the information "
        "and decide whether it is new, a duplicate, an update, "
        "or a potential conflict."
    )

    with st.form("add_memory_form"):

        memory_text = st.text_input(
            "Enter your statement",
            placeholder="Server A has migrated to Python 3.14."
        )

        source_type = st.selectbox(
            "Information source",
            [
                "user_statement",
                "verified_user",
                "official_document",
                "verified_database",
                "conversation",
                "unknown"
            ]
        )

        source_verified = st.checkbox(
            "This information has been independently verified"
        )

        submit_memory = st.form_submit_button(
            "Process Memory",
            use_container_width=True
        )

    if submit_memory:

        if not memory_text.strip():
            st.warning("Please enter a statement.")

        else:
            extracted_memories, unsupported_statements = extract_memories(
                memory_text
            )

            if not extracted_memories:
                st.error(
                    "Could not extract any supported memories. "
                    "Try supported statements about technologies, "
                    "Python versions, employment, or numeric metrics."
                )

            else:
                st.success(
                    f"Extracted {len(extracted_memories)} supported "
                    f"statement(s)."
                )

                if unsupported_statements:
                    st.warning(
                        "These statement(s) were not processed because "
                        "they do not match a supported extraction pattern:"
                    )
                    for statement in unsupported_statements:
                        st.write(f"• {statement}")

                st.write("")
                section_header("Processing results")

                for index, extracted in enumerate(extracted_memories, start=1):
                    extracted["source_type"] = source_type
                    extracted["source_verified"] = source_verified

                    with st.expander(
                        f"Statement {index}: {extracted['source_text']}",
                        expanded=True
                    ):
                        result = process_memory(extracted)
                        decision = result["decision"]

                        st.write(f"**Decision: {decision}**")
                        st.write(result.get("message", ""))

                        is_dependency = extracted.get("record_type") == "dependency"

                        if is_dependency:
                            dependent_entity = extracted.get("entity", "Unknown entity")
                            target_entity = extracted.get("target_entity", "Unknown target")

                            if decision == "DEPENDENCY":
                                st.success(
                                    f"Dependency stored: {dependent_entity} "
                                    f"depends on {target_entity}."
                                )
                            elif decision == "DUPLICATE":
                                st.info(
                                    f"This dependency is already recorded: "
                                    f"{dependent_entity} depends on {target_entity}."
                                )
                            else:
                                st.warning(
                                    "The dependency was processed, but its "
                                    "relationship needs further inspection."
                                )

                            st.write("**Extracted dependency**")
                            st.json({
                                "entity": dependent_entity,
                                "relationship": "depends_on",
                                "target_entity": target_entity,
                                "context": extracted.get("context"),
                                "record_type": extracted.get("record_type")
                            })

                            if result.get("memory_id"):
                                st.caption(
                                    f"Dependency memory ID: {result['memory_id']}"
                                )
                            if result.get("target_memory_id"):
                                st.caption(
                                    f"Target memory ID: {result['target_memory_id']}"
                                )

                        else:
                            if decision == "NEW":
                                st.success("New memory stored.")
                            elif decision == "UPDATE":
                                st.info("Previous memory replaced and archived.")
                            elif decision == "DUPLICATE":
                                st.warning("Duplicate information detected.")
                            elif decision == "CONTRADICTION":
                                st.error(
                                    "Conflict detected. Memory flagged for review."
                                )
                            elif decision == "COEXIST":
                                st.info("Both contextual memories preserved.")
                            else:
                                st.warning("Memory requires further review.")

                            st.write("**Extracted information**")
                            st.json({
                                "entity": extracted["entity"],
                                "attribute": extracted["attribute"],
                                "value": extracted["value"],
                                "context": extracted.get("context"),
                                "intent": extracted["intent"]
                            })

                        st.write("**Confidence information**")
                        st.json(result.get("confidence", {}))

                        st.write("**Provenance information**")
                        st.json(result.get("provenance", {}))

                st.caption(
                    "The processed memories are stored. Refresh the app "
                    "to update the Dashboard and Memory Explorer."
                )

                if st.button("Refresh Dashboard"):
                    st.rerun()


# ==========================================
# 3. CONFLICT REVIEW CENTER
# ==========================================

with review_tab:

    section_header(
        "⚖️ Human-in-the-loop conflict review",
        "Review contradictory information and decide whether "
        "to accept or reject disputed memories. Every decision "
        "is recorded in the audit history."
    )

    disputed_memories = [
        memory for memory in get_all_memories()
        if memory["status"] == "disputed"
    ]

    st.metric("Pending Reviews", len(disputed_memories))

    if not disputed_memories:

        st.success("No disputed memories are waiting for review.")

    else:

        memory_options = {
            (
                f"{m['entity']} | {m['attribute']} = "
                f"{m['value']} | "
                f"{m['memory_id'][:8]}"
            ): m
            for m in disputed_memories
        }

        selected_label = st.selectbox(
            "Select a disputed memory",
            list(memory_options.keys())
        )

        selected_memory = memory_options[selected_label]

        entity = selected_memory["entity"]
        attribute = selected_memory["attribute"]
        context = selected_memory["context"]

        current_memories = [
            memory for memory in get_all_memories()
            if memory["entity"].lower() == entity.lower()
            and memory["attribute"].lower() == attribute.lower()
            and memory["context"] == context
            and memory["status"] == "current"
        ]

        st.write("")

        left, right = st.columns(2, gap="large")

        with left:
            st.markdown("#### Current accepted memory")

            if current_memories:
                for memory in current_memories:
                    st.markdown(
                        compare_card_html(
                            "current",
                            memory["entity"],
                            attribute,
                            memory["value"]
                        ),
                        unsafe_allow_html=True
                    )
            else:
                st.warning("No current memory exists for this context.")

        with right:
            st.markdown("#### Disputed memory")

            st.markdown(
                compare_card_html(
                    "disputed",
                    entity,
                    attribute,
                    selected_memory["value"]
                ),
                unsafe_allow_html=True
            )

        st.divider()

        st.markdown("#### Review information")

        reviewer = st.text_input(
            "Reviewer name",
            value="admin",
            key="reviewer_name"
        )

        review_reason = st.text_area(
            "Reason for your decision",
            placeholder=(
                "Example: Verified against the official "
                "server configuration."
            ),
            key="review_reason"
        )

        st.caption(
            "Accepting activates the disputed value and archives "
            "the previous current value. Rejecting preserves the "
            "existing current value."
        )

        accept_col, reject_col = st.columns(2)

        with accept_col:

            if st.button(
                "✅ Accept Disputed Memory",
                use_container_width=True
            ):

                if not reviewer.strip() or not review_reason.strip():
                    st.warning(
                        "Enter both reviewer name and review reason."
                    )

                else:
                    try:
                        result = resolve_disputed_memory(
                            memory_id=selected_memory["memory_id"],
                            action="accept",
                            reviewed_by=reviewer.strip(),
                            reason=review_reason.strip()
                        )

                        st.success(
                            f"Accepted {result['value']} for {entity}. "
                            "Previous current memory, if any, "
                            "has been archived."
                        )

                        st.rerun()

                    except Exception as error:
                        st.error(f"Could not resolve memory: {error}")

        with reject_col:

            if st.button(
                "❌ Reject Disputed Memory",
                use_container_width=True
            ):

                if not reviewer.strip() or not review_reason.strip():
                    st.warning(
                        "Enter both reviewer name and review reason."
                    )

                else:
                    try:
                        result = resolve_disputed_memory(
                            memory_id=selected_memory["memory_id"],
                            action="reject",
                            reviewed_by=reviewer.strip(),
                            reason=review_reason.strip()
                        )

                        st.success(
                            f"Rejected disputed value {result['value']} "
                            f"for {entity}. Existing current memory "
                            "remains unchanged."
                        )

                        st.rerun()

                    except Exception as error:
                        st.error(f"Could not resolve memory: {error}")

        st.divider()

        with st.expander("Original disputed record"):
            st.json(selected_memory)



# ==========================================
# 4. ASK MEMORYMESH
# ==========================================

with ask_tab:

    section_header(
        "Ask your memory",
        "Ask about current information, previous facts, "
        "disputed memories, or why a memory was replaced."
    )

    with st.form("question_form"):

        question = st.text_input(
            "Your question",
            placeholder="What Python version does Server A currently use?"
        )

        ask_button = st.form_submit_button(
            "Ask MemoryMesh",
            use_container_width=True
        )

    if ask_button:

        if not question.strip():
            st.warning("Please enter a question.")

        else:

            with st.spinner("Retrieving memories and generating answer..."):

                # Step 1: Retrieve trusted database evidence
                result = answer_question(question)

                # Step 2: Generate a grounded LLM answer
                llm_answer = generate_grounded_answer(
                    question,
                    result
                )

            st.write("")
            section_header("MemoryMesh response")

            st.markdown(
                f"""
                <div class="answer-card">
                    {esc(llm_answer)}
                </div>
                """,
                unsafe_allow_html=True
            )

            st.caption("Generated using Groq AI and retrieved MemoryMesh evidence.")

            evidence = result.get("evidence", [])

            section_header("Supporting evidence")

            if evidence:

                st.markdown("#### Retrieved memory evidence")

                st.dataframe(
                    pd.DataFrame(evidence),
                    use_container_width=True,
                    hide_index=True
                )

            else:
                st.info(
                    "No supporting memory evidence was retrieved. "
                    "The original MemoryMesh response is shown instead."
                )

            decision_evidence = result.get(
                "decision_evidence", []
            )

            if decision_evidence:

                st.markdown("#### Decision log evidence")

                st.dataframe(
                    pd.DataFrame(decision_evidence),
                    use_container_width=True,
                    hide_index=True
                )

    st.divider()

    st.markdown("**Try these example questions**")

    examples = [
        "What Python version does Server A currently use?",
        "What Python version did Server A use previously?",
        "Are there any disputed memories about Server A?",
        "Why was the Python version of Server A replaced?"
    ]

    st.markdown(
        '<div class="chip-row">'
        + "".join(f'<span class="chip">{esc(e)}</span>' for e in examples)
        + '</div>',
        unsafe_allow_html=True
    )



# ==========================================
# 5. MEMORY EXPLORER
# ==========================================

with explorer_tab:

    section_header("Explore stored memories")

    if memories:

        df = pd.DataFrame(memories)

        col1, col2 = st.columns(2)

        with col1:
            status_options = [
                "All"
            ] + sorted(df["status"].dropna().unique().tolist())

            selected_status = st.selectbox(
                "Filter by status",
                status_options
            )

        with col2:
            entities = [
                "All"
            ] + sorted(df["entity"].dropna().unique().tolist())

            selected_entity = st.selectbox(
                "Filter by entity",
                entities
            )

        filtered = df.copy()

        if selected_status != "All":
            filtered = filtered[
                filtered["status"] == selected_status
            ]

        if selected_entity != "All":
            filtered = filtered[
                filtered["entity"] == selected_entity
            ]

        st.dataframe(
            filtered,
            use_container_width=True,
            hide_index=True
        )

        st.caption(f"Showing {len(filtered)} memory record(s).")

        st.divider()

        section_header("Memory details")

        memory_options = {
            f"{m['entity']} | {m['attribute']} = {m['value']} | {m['status']}":
            m for m in memories
        }

        selected_memory = st.selectbox(
            "Select a memory",
            list(memory_options.keys())
        )

        memory = memory_options[selected_memory]

        detail_left, detail_right = st.columns([3, 2], gap="large")

        with detail_left:
            st.json(memory)

        with detail_right:
            st.markdown(
                memory_card_html(memory),
                unsafe_allow_html=True
            )

            confidence = memory.get("confidence", 0)

            st.write("**Confidence score**")

            st.progress(
                max(0.0, min(1.0, float(confidence)))
            )

            st.caption(f"{float(confidence) * 100:.1f}%")

    else:
        st.info("No memories available yet.")


# ==========================================
# 6. RELATIONSHIP VISUALIZATION
# ==========================================

with graph_tab:

    section_header(
        "Memory relationship graph",
        "Explore how memories connect through superseding, "
        "contradiction, modification, and other relationships. "
        "Node colours represent memory status."
    )

    if memories:

        # The graph builder includes all memories, even those
        # that do not yet have a relationship.
        graph_figure = create_memory_graph_figure(
            memories,
            relations
        )

        # Match the graph appearance to the rest of the dashboard.
        style_figure(graph_figure, 750)

        graph_figure.update_layout(
            margin=dict(l=20, r=20, t=65, b=20),
            showlegend=False
        )

        st.plotly_chart(
            graph_figure,
            use_container_width=True
        )

        # Memory status legend.
        st.markdown("**Memory status**")

        status_legend = st.columns(4)

        legend_items = [
            ("Current", STATUS_COLORS["current"]),
            ("Historical", STATUS_COLORS["historical"]),
            ("Disputed", STATUS_COLORS["disputed"]),
            ("Rejected", STATUS_COLORS["rejected"])
        ]

        for column, (label, color) in zip(status_legend, legend_items):
            column.markdown(
                f'<span style="color:{color};font-weight:700;">●</span> '
                f'{label}',
                unsafe_allow_html=True
            )

        st.caption(
            "Hover over a node to inspect its memory details. "
            "Hover over a relationship line to inspect its description. "
            "Arrow direction follows source memory → target memory."
        )

        st.divider()

        section_header("Relationship details")

        if relations:
            st.dataframe(
                pd.DataFrame(relations),
                use_container_width=True,
                hide_index=True
            )
        else:
            st.info(
                "Memories are available, but no relationships have "
                "been recorded yet. The graph currently shows standalone "
                "memory nodes."
            )

    else:
        st.info(
            "No memories available yet. Add memories to begin "
            "building the relationship graph."
        )


# ==========================================
# 7. DECISION HISTORY
# ==========================================

with history_tab:

    section_header(
        "Memory decision history",
        "Every important memory-management decision is recorded "
        "so that the system's actions can be inspected."
    )

    if decisions:

        decision_df = pd.DataFrame(decisions)

        st.dataframe(
            decision_df,
            use_container_width=True,
            hide_index=True
        )

        st.divider()

        section_header("Decision summary")

        decision_counts = (
            decision_df["decision"]
            .value_counts()
            .reset_index()
        )

        decision_counts.columns = [
            "Decision",
            "Count"
        ]

        bar_fig = go.Figure(
            data=[
                go.Bar(
                    x=decision_counts["Decision"],
                    y=decision_counts["Count"],
                    marker=dict(
                        color=[
                            DECISION_COLORS.get(str(d).upper(), ACCENT)
                            for d in decision_counts["Decision"]
                        ]
                    )
                )
            ]
        )

        style_figure(bar_fig, 340)

        bar_fig.update_layout(
            margin=dict(l=10, r=10, t=10, b=10),
            yaxis=dict(gridcolor=LINE, zeroline=False),
            xaxis=dict(showgrid=False)
        )

        st.plotly_chart(bar_fig, use_container_width=True)

    else:
        st.info("No decision history available yet.")


# ==========================================
# FOOTER
# ==========================================

st.divider()

st.markdown(
    '<div class="footer">'
    "MemoryMesh · Conflict-Aware Long-Term AI Memory · SNH'26"
    '</div>',
    unsafe_allow_html=True
)
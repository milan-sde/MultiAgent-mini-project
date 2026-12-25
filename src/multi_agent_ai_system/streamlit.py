import os
import sys
import uuid

import streamlit as st
from langchain_core.messages import HumanMessage, AIMessage

# ---------------------------------------------------------------------------
# Make the package importable when run via:  streamlit run <this file>
# ---------------------------------------------------------------------------
_src_path = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if _src_path not in sys.path:
    sys.path.insert(0, _src_path)

from multi_agent_ai_system.main import app, TravelState  # noqa: E402

# ---------------------------------------------------------------------------
# Page configuration
# ---------------------------------------------------------------------------
st.set_page_config(
    page_title="AI Travel Planner",
    page_icon="✈️",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ---------------------------------------------------------------------------
# Custom CSS for a friendly, modern look
# ---------------------------------------------------------------------------
st.markdown(
    """
    <style>
    /* Hide default Streamlit chrome we don't need */
    #MainMenu {visibility: hidden;}
    footer {visibility: hidden;}
    header {visibility: hidden;}

    .app-header {
        display: flex;
        align-items: center;
        gap: 12px;
        padding: 18px 0 8px 0;
    }
    .app-title {
        font-size: 2rem;
        font-weight: 800;
        letter-spacing: -0.5px;
        margin: 0;
        background: linear-gradient(90deg, #2563eb, #7c3aed);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
    }
    .app-subtitle {
        color: #64748b;
        font-size: 0.95rem;
        margin: 2px 0 0 0;
    }

    .result-card {
        border: 1px solid #e2e8f0;
        border-radius: 12px;
        padding: 18px 20px;
        margin-top: 14px;
        background: #ffffff;
        box-shadow: 0 1px 3px rgba(0,0,0,0.06);
    }
    .result-card h3 {
        margin: 0 0 10px 0;
        font-size: 1.1rem;
        color: #0f172a;
        display: flex;
        align-items: center;
        gap: 8px;
    }
    .result-card p, .result-card div {
        color: #334155;
        line-height: 1.6;
    }

    .status-chip {
        display: inline-flex;
        align-items: center;
        gap: 6px;
        padding: 4px 10px;
        border-radius: 999px;
        font-size: 0.8rem;
        font-weight: 700;
        margin-bottom: 8px;
    }
    .chip-running { background: #dbeafe; color: #1e40af; }
    .chip-done   { background: #dcfce7; color: #166534; }
    .chip-error  { background: #fee2e2; color: #991b1b; }

    .example-chip {
        display: inline-block;
        border: 1px solid #cbd5e1;
        border-radius: 999px;
        padding: 6px 12px;
        margin: 4px 6px 4px 0;
        font-size: 0.85rem;
        color: #475569;
        cursor: pointer;
        background: #f8fafc;
        transition: all 0.15s;
    }
    .example-chip:hover {
        border-color: #2563eb;
        color: #2563eb;
        background: #eff6ff;
    }

    .stAlert > div { border-radius: 10px; }
    </style>
    """,
    unsafe_allow_html=True,
)

# ---------------------------------------------------------------------------
# Session state
# ---------------------------------------------------------------------------
if "thread_id" not in st.session_state:
    st.session_state.thread_id = f"trip-{uuid.uuid4().hex[:8]}"
if "history" not in st.session_state:
    st.session_state.history = []  # list of dicts: {role, content}
if "last_state" not in st.session_state:
    st.session_state.last_state = None

# ---------------------------------------------------------------------------
# Sidebar
# ---------------------------------------------------------------------------
with st.sidebar:
    st.markdown("## ✈️ Travel Planner")
    st.caption("Multi-agent AI assistant")

    st.divider()

    st.markdown("### Settings")
    thread_id = st.text_input(
        "Conversation thread ID",
        value=st.session_state.thread_id,
        help="Each thread keeps its own memory. Change it to start a fresh conversation.",
    )
    if thread_id != st.session_state.thread_id:
        st.session_state.thread_id = thread_id
        st.session_state.history = []
        st.session_state.last_state = None

    if st.button("🗑️ Clear conversation", use_container_width=True, type="secondary"):
        st.session_state.history = []
        st.session_state.last_state = None
        st.session_state.thread_id = f"trip-{uuid.uuid4().hex[:8]}"
        st.rerun()

    st.divider()

    st.markdown("### How it works")
    st.markdown(
        """
        1. **Flight agent** – searches flights
        2. **Hotel agent** – finds hotel options
        3. **Itinerary agent** – builds a day-by-day plan
        4. **Final agent** – assembles your trip summary
        """
    )

    st.divider()
    st.markdown(
        "<small>Built with LangGraph + Groq + Tavily + Streamlit</small>",
        unsafe_allow_html=True,
    )

# ---------------------------------------------------------------------------
# Header
# ---------------------------------------------------------------------------
st.markdown(
    """
    <div class="app-header">
        <div>✈️</div>
        <div>
            <h1 class="app-title">AI Travel Planner</h1>
            <p class="app-subtitle">Describe your trip and let a team of travel agents plan it for you.</p>
        </div>
    </div>
    """,
    unsafe_allow_html=True,
)

# Example query chips
st.markdown("#### Try asking:")
example_queries = [
    "Plan a 5-day trip to Tokyo, Japan in April",
    "A romantic weekend in Paris for two people",
    "Family vacation to Orlando, Florida with kids",
    "Backpacking through Southeast Asia for 3 weeks",
    "Business trip to London next month",
]
cols = st.columns(len(example_queries))
for col, q in zip(cols, example_queries):
    with col:
        if st.button(q, key=f"ex_{q}", use_container_width=True):
            st.session_state.pending_query = q
            st.rerun()

st.divider()

# ---------------------------------------------------------------------------
# Render chat history
# ---------------------------------------------------------------------------
for entry in st.session_state.history:
    with st.chat_message(entry["role"]):
        st.markdown(entry["content"])

# ---------------------------------------------------------------------------
# Chat input
# ---------------------------------------------------------------------------
user_query = st.chat_input("Where would you like to go?")
if "pending_query" in st.session_state:
    user_query = st.session_state.pop("pending_query")

if user_query:
    # Show user message
    st.session_state.history.append({"role": "user", "content": user_query})
    with st.chat_message("user"):
        st.markdown(user_query)

    # Run the agent graph
    config = {"configurable": {"thread_id": st.session_state.thread_id}}
    inputs = {
        "messages": [HumanMessage(content=user_query)],
        "user_query": user_query,
        "flight_results": "",
        "hotel_results": "",
        "itinenary": "",
        "llm_calls": 0,
    }

    node_order = ["flight_agent", "hotel_agent", "itinerary_agent", "final_agent"]
    node_labels = {
        "flight_agent": "✈️ Flights",
        "hotel_agent": "🏨 Hotels",
        "itinerary_agent": "🗺️ Itinerary",
        "final_agent": "📋 Final plan",
    }

    merged_state = {}
    status_container = st.container()

    with status_container:
        st.markdown("#### Planning your trip...")
        progress = st.progress(0, text="Getting started…")
        status_chips = {}
        for node in node_order:
            status_chips[node] = st.empty()

    try:
        completed = 0
        for update in app.stream(inputs, config=config, stream_mode="updates"):
            for node_name, node_output in update.items():
                merged_state.update(node_output)
                completed += 1
                progress.progress(
                    completed / len(node_order),
                    text=f"{node_labels.get(node_name, node_name)} complete",
                )
                status_chips[node_name].markdown(
                    f'<span class="status-chip chip-done">✔</span> '
                    f"{node_labels.get(node_name, node_name)}",
                    unsafe_allow_html=True,
                )

        progress.progress(1.0, text="All done!")

        st.session_state.last_state = merged_state

        # Build the assistant reply
        final_message = ""
        for msg in reversed(merged_state.get("messages", [])):
            if isinstance(msg, AIMessage) and msg.content:
                final_message = msg.content
                break

        # Render assistant message with nice formatting
        with st.chat_message("assistant"):
            if final_message:
                st.markdown(final_message)

            # Expandable detail sections
            with st.expander("✈️ Flight results", expanded=False):
                flights = merged_state.get("flight_results", "")
                st.markdown(flights if flights else "_No flight data returned._")

            with st.expander("🏨 Hotel results", expanded=False):
                hotels = merged_state.get("hotel_results", "")
                st.markdown(hotels if hotels else "_No hotel data returned._")

            with st.expander("🗺️ Itinerary", expanded=False):
                itinerary = (
                    merged_state.get("itinerary")
                    or merged_state.get("itinenary")
                    or ""
                )
                st.markdown(itinerary if itinerary else "_No itinerary generated._")

        st.session_state.history.append({"role": "assistant", "content": final_message})

    except Exception as exc:  # noqa: BLE001
        status_chips.get(node_order[-1], st.empty()).markdown(
            '<span class="status-chip chip-error">✖</span> Error', unsafe_allow_html=True
        )
        st.error(f"Something went wrong while planning your trip:\n\n{exc}")

"""
app.py
-----------------------------------------------------------------------
Keofin AI Dashboard & Interactive User Simulator (Powered by Groq)
"""

import os
import time
import streamlit as st

# Import Groq safely
try:
    from groq import Groq
except ImportError:
    Groq = None

# Safe import fallbacks
try:
    import data_client
except Exception:
    from . import data_client

try:
    from components.review_panel import render_review_panel
except Exception:
    from .components.review_panel import render_review_panel

# Resilient auth imports
try:
    from auth import login_screen, logout_button
except (ImportError, ModuleNotFoundError, AttributeError):
    def login_screen():
        if "authenticated" not in st.session_state:
            st.session_state.authenticated = True
            st.session_state.advisor_id = "advisor_demo"
        return True

    def logout_button():
        pass

st.set_page_config(
    page_title="Keofin Financial AI Platform",
    page_icon="💳",
    layout="wide",
)

# Start with empty history
if "messages" not in st.session_state:
    st.session_state.messages = []

# Configure API Key (From secrets or sidebar input)
api_key = os.getenv("GROQ_API_KEY") or st.sidebar.text_input("Groq API Key (Optional)", type="password")


def call_groq_ai(user_prompt: str) -> tuple[str, list[str]]:
    """Calls Groq Llama 3.3 for free real-time AI responses."""
    if not api_key or not Groq:
        # Fallback if no key is supplied
        return (
            f"Regarding '{user_prompt}': Based on initial evaluation, high APR and debt-to-income risks apply. Please review carefully.",
            ["fallback_mode_flag"]
        )

    try:
        client = Groq(api_key=api_key)
        response = client.chat.completions.create(
            messages=[
                {
                    "role": "system",
                    "content": (
                        "You are Shree, the AI virtual financial assistant for Keofin. "
                        "Draft concise, helpful financial guidance. Always highlight risk factors."
                    ),
                },
                {"role": "user", "content": user_prompt},
            ],
            model="llama-3.3-70b-versatile",
            temperature=0.3,
            max_tokens=300,
        )
        ai_draft = response.choices[0].message.content
        return ai_draft, ["live_groq_ai_generated", "financial_intercept_required"]
    except Exception as e:
        return (f"Error generating AI draft: {str(e)}", ["api_error"])


def render_user_chat_tab():
    st.title("💬 Keofin Chat Assistant (User View)")
    st.caption("Simulate a visitor talking to Shree on keofin.com")

    # Sync approved replies from advisor queue back into chat history
    queue = data_client._load_demo_queue()
    for item in queue:
        if item.get("status") == "approved" and item.get("final_reply"):
            approved_msg = f"✅ **Advisor Approved Response:**\n\n{item['final_reply']}"
            if not any(m.get("content") == approved_msg for m in st.session_state.messages):
                st.session_state.messages.append({"role": "assistant", "content": approved_msg})

    # Display chat history
    for msg in st.session_state.messages:
        with st.chat_message(msg["role"]):
            st.write(msg["content"])

    # User chat input
    if prompt := st.chat_input("Type your financial question..."):
        st.session_state.messages.append({"role": "user", "content": prompt})
        
        # Call Groq API
        mock_ai_draft, risk_flags = call_groq_ai(prompt)
        new_item_id = f"conv_live_{int(time.time())}"

        new_queue_item = {
            "id": new_item_id,
            "received_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            "language": "en",
            "user_message": prompt,
            "ai_draft_reply": mock_ai_draft,
            "risk_flags": risk_flags,
            "status": "pending",
            "tool_results": {"type": "dti", "dtiPct": 42.5, "band": "High Risk"}
        }

        # Inject into queue
        queue.insert(0, new_queue_item)

        # Pending alert message
        warning_msg = "⏳ **Message Flagged for Safety:** Your query involves sensitive financial routing. Shree has drafted a response which has been routed to a human advisor for review."
        st.session_state.messages.append({"role": "assistant", "content": warning_msg})
        st.rerun()


def render_advisor_tab(advisor_id: str):
    st.title("🛡️ Keofin Advisor Safety Panel")
    
    pending_items = data_client.get_pending_items()
    reviewed_items = data_client.get_reviewed_items()

    st.sidebar.markdown(f"**Logged in as:** `{advisor_id}`")
    st.sidebar.metric("Pending Queue", len(pending_items))
    st.sidebar.metric("Reviewed Items", len(reviewed_items))

    if not pending_items:
        st.info("No pending reviews in the queue right now. Type a query in the Chat Simulator to create one!")
        return

    # Select item to review
    item_options = {f"{item['id']} - {item['user_message'][:30]}...": item for item in pending_items}
    selected_label = st.selectbox("Select conversation to review", list(item_options.keys()))
    
    if selected_label:
        selected_item = item_options[selected_label]
        render_review_panel(selected_item, advisor_id)


def main():
    if not login_screen():
        return

    st.sidebar.title("Keofin Platform")
    logout_button()

    tab1, tab2 = st.tabs(["💬 User Chat Simulator", "🛡️ Advisor Queue Panel"])

    with tab1:
        render_user_chat_tab()

    with tab2:
        render_advisor_tab(st.session_state.get("advisor_id", "demo_advisor"))


if __name__ == "__main__":
    main()
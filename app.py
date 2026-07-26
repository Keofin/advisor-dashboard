"""
app.py — Shree Advisor Dashboard
-----------------------------------------------------------------------
Human-in-the-loop review dashboard for advisors to see AI-drafted
replies to end users, edit them if needed, and approve or reject before
anything is sent — per Phase 3 of the roadmap.

Run locally:
    streamlit run app.py
"""

import pandas as pd
import streamlit as st

import auth
import data_client
from components.review_panel import render_review_panel

st.set_page_config(
    page_title="Shree Advisor Dashboard",
    page_icon="🤝",
    layout="wide",
)


def render_sidebar(advisor_id: str):
    with st.sidebar:
        st.markdown(f"**Logged in as:** `{advisor_id}`")
        if st.button("Log out"):
            auth.logout()
            st.rerun()

        st.divider()
        st.markdown("### Queue")
        pending = data_client.get_pending_items()
        st.metric("Pending review", len(pending))

        high_priority = [
            item
            for item in pending
            if item.get("distress_detected") or "critical_dti" in item.get("risk_flags", [])
        ]
        if high_priority:
            st.warning(f"{len(high_priority)} item(s) flagged high-priority", icon="⚠️")

        return pending


def render_queue_list(pending_items):
    """Renders a compact selectable list; returns the selected item id, if any."""
    if not pending_items:
        st.success("Queue is empty — nothing waiting for review right now.", icon="🎉")
        return None

    rows = []
    for item in pending_items:
        priority = "⚠️ High" if (item.get("distress_detected") or "critical_dti" in item.get("risk_flags", [])) else "Normal"
        rows.append(
            {
                "ID": item["id"],
                "Received": item.get("received_at", ""),
                "Priority": priority,
                "Risk flags": ", ".join(item.get("risk_flags", [])) or "—",
                "Preview": (item.get("user_message", "")[:70] + "…")
                if len(item.get("user_message", "")) > 70
                else item.get("user_message", ""),
            }
        )

    df = pd.DataFrame(rows)
    st.dataframe(df, use_container_width=True, hide_index=True)

    options = {f"{item['id']} — {item.get('user_message', '')[:50]}": item["id"] for item in pending_items}
    selected_label = st.selectbox("Select a conversation to review", list(options.keys()))
    return options.get(selected_label)


def render_history_tab():
    reviewed = data_client.get_reviewed_items()
    if not reviewed:
        st.info("No reviewed conversations yet.")
        return

    rows = [
        {
            "ID": item["id"],
            "Status": item.get("status", ""),
            "Advisor": item.get("advisor_id", ""),
            "Reviewed at": item.get("reviewed_at", ""),
            "Final reply / reason": item.get("final_reply") or item.get("override_reason") or "—",
        }
        for item in reviewed
    ]
    st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)


def main():
    if not auth.render_login():
        return  # login form is showing; stop here until authenticated

    advisor_id = auth.current_advisor_id()

    st.title("🤝 Shree Advisor Dashboard")
    st.caption("Review AI-drafted replies before they reach the user. Nothing sends without your approval.")

    pending_items = render_sidebar(advisor_id)

    tab_queue, tab_history = st.tabs(["Review Queue", "History"])

    with tab_queue:
        selected_id = render_queue_list(pending_items)
        if selected_id:
            selected_item = next((i for i in pending_items if i["id"] == selected_id), None)
            if selected_item:
                st.divider()
                render_review_panel(selected_item, advisor_id)

    with tab_history:
        render_history_tab()


if __name__ == "__main__":
    main()
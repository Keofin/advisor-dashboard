"""
data_client.py
-----------------------------------------------------------------------
In-memory queue store for Keofin Advisor Dashboard.
"""

import streamlit as st


def _load_demo_queue() -> list:
    """Returns the in-memory queue, starting completely empty."""
    if "demo_queue" not in st.session_state:
        st.session_state.demo_queue = []
    return st.session_state.demo_queue


def get_pending_items() -> list:
    queue = _load_demo_queue()
    return [item for item in queue if item.get("status") == "pending"]


def get_reviewed_items() -> list:
    queue = _load_demo_queue()
    return [item for item in queue if item.get("status") in ["approved", "edited", "rejected"]]


def update_item_status(item_id: str, new_status: str, final_reply: str = None, advisor_id: str = "demo"):
    queue = _load_demo_queue()
    for item in queue:
        if item["id"] == item_id:
            item["status"] = new_status
            if final_reply:
                item["final_reply"] = final_reply
            item["reviewed_by"] = advisor_id
            break
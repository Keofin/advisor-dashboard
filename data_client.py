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


def submit_review(
    item_id: str,
    action: str,
    advisor_id: str = "demo",
    final_reply: str = None,
    edited: bool = False,
    override_reason: str = None,
    **kwargs
) -> bool:
    """Updates queue status when an advisor approves, edits, or rejects an item."""
    queue = _load_demo_queue()
    status_map = {
        "approve": "approved" if not edited else "edited",
        "reject": "rejected",
        "edited": "edited"
    }
    new_status = status_map.get(action, action)

    for item in queue:
        if item.get("id") == item_id:
            item["status"] = new_status
            if final_reply is not None:
                item["final_reply"] = final_reply
            if override_reason:
                item["override_reason"] = override_reason
            item["reviewed_by"] = advisor_id
            return True
    return False


def update_item_status(item_id: str, new_status: str, final_reply: str = None, advisor_id: str = "demo", **kwargs) -> bool:
    """Legacy alias redirecting to submit_review."""
    return submit_review(item_id=item_id, action=new_status, advisor_id=advisor_id, final_reply=final_reply, **kwargs)
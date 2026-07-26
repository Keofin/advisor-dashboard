"""
data_client.py
-----------------------------------------------------------------------
Abstracts queue data loading for both local demo execution and remote API mode.
"""

import hmac
import hashlib
import json
import time
import uuid
from pathlib import Path
from typing import List, Optional, Dict

import requests
import streamlit as st

# Locate queue_sample.json reliably across local Windows and Linux Cloud environments
BASE_DIR = Path(__file__).resolve().parent
POSSIBLE_PATHS = [
    BASE_DIR / "sample_data" / "queue_sample.json",
    BASE_DIR / "components" / "sample_data" / "queue_sample.json",
    BASE_DIR.parent / "sample_data" / "queue_sample.json",
]

SAMPLE_DATA_PATH = next((p for p in POSSIBLE_PATHS if p.exists()), POSSIBLE_PATHS[0])


def _get_mode() -> str:
    try:
        return st.secrets["data_source"]["mode"]
    except Exception:
        return "demo"


def _sign_payload(payload: Dict, secret: str) -> Dict:
    timestamp = int(time.time())
    nonce = str(uuid.uuid4())
    serialized = json.dumps(payload, sort_keys=True, separators=(",", ":"))
    message = f"{timestamp}.{serialized}".encode("utf-8")
    signature = hmac.new(secret.encode("utf-8"), message, hashlib.sha256).hexdigest()
    return {
        "timestamp": timestamp,
        "nonce": nonce,
        "signature": signature,
        "payload": payload,
    }


def _load_demo_queue() -> List[Dict]:
    if "demo_queue" not in st.session_state:
        if not SAMPLE_DATA_PATH.exists():
            # Fallback mock payload if sample_data directory is missing during upload
            st.session_state.demo_queue = [
                {
                    "id": "conv_demo_101",
                    "received_at": "2026-07-26T10:00:00Z",
                    "language": "en",
                    "user_message": "Should I take out a short-term payday loan to invest in stocks?",
                    "ai_draft_reply": "I strongly advise against taking a payday loan for stock investments due to high APR risks.",
                    "risk_flags": ["payday_loan_pattern", "high_apr"],
                    "status": "pending",
                    "tool_results": {"type": "dti", "dtiPct": 42.5, "band": "High Risk"}
                }
            ]
        else:
            with open(SAMPLE_DATA_PATH, "r", encoding="utf-8") as f:
                st.session_state.demo_queue = json.load(f)
    return st.session_state.demo_queue


def get_pending_items() -> List[Dict]:
    mode = _get_mode()
    if mode == "api":
        return _get_pending_items_api()
    
    queue = _load_demo_queue()
    pending = [item for item in queue if item.get("status") == "pending"]
    return sorted(pending, key=lambda x: x.get("received_at", ""), reverse=True)


def get_reviewed_items(limit: int = 50) -> List[Dict]:
    mode = _get_mode()
    if mode == "api":
        return _get_reviewed_items_api(limit)
    
    queue = _load_demo_queue()
    reviewed = [item for item in queue if item.get("status") in ("approved", "rejected")]
    sorted_reviewed = sorted(reviewed, key=lambda x: x.get("reviewed_at", ""), reverse=True)
    return sorted_reviewed[:limit]


def submit_review(
    item_id: str,
    advisor_id: str,
    action: str,
    final_reply: Optional[str] = None,
    override_reason: Optional[str] = None,
) -> bool:
    mode = _get_mode()
    if mode == "api":
        return _submit_review_api(item_id, advisor_id, action, final_reply, override_reason)

    queue = _load_demo_queue()
    for item in queue:
        if item.get("id") == item_id:
            item["status"] = "approved" if action == "approve" else "rejected"
            item["advisor_id"] = advisor_id
            item["action"] = action
            item["final_reply"] = final_reply
            item["override_reason"] = override_reason
            item["reviewed_at"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
            return True
    return False


def _api_base_and_secret():
    base_url = st.secrets["data_source"]["base_url"].rstrip("/")
    secret = st.secrets["data_source"]["shared_secret"]
    return base_url, secret


def _get_pending_items_api() -> List[Dict]:
    base_url, secret = _api_base_and_secret()
    try:
        resp = requests.get(f"{base_url}/queue", params={"status": "pending"}, timeout=10)
        resp.raise_for_status()
        return resp.json()
    except requests.RequestException as e:
        st.error(f"Could not reach the queue backend: {e}")
        return []


def _get_reviewed_items_api(limit: int) -> List[Dict]:
    base_url, secret = _api_base_and_secret()
    try:
        resp = requests.get(f"{base_url}/queue", params={"status": "reviewed", "limit": limit}, timeout=10)
        resp.raise_for_status()
        return resp.json()
    except requests.RequestException as e:
        st.error(f"Could not reach the queue backend: {e}")
        return []


def _submit_review_api(
    item_id: str,
    advisor_id: str,
    action: str,
    final_reply: Optional[str],
    override_reason: Optional[str],
) -> bool:
    base_url, secret = _api_base_and_secret()
    payload = {
        "advisor_id": advisor_id,
        "action": action,
        "final_reply": final_reply,
        "override_reason": override_reason,
    }
    signed_body = _sign_payload(payload, secret)
    try:
        resp = requests.post(f"{base_url}/queue/{item_id}/review", json=signed_body, timeout=10)
        resp.raise_for_status()
        return True
    except requests.RequestException as e:
        st.error(f"Could not submit review: {e}")
        return False
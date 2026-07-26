"""
components/auth.py
-----------------------------------------------------------------------
Lightweight advisor login for the Streamlit dashboard.

Deliberately dependency-free (uses only hashlib from the standard
library) so requirements.txt can stay minimal (streamlit, requests,
pandas). For a production deployment with many advisors, swap this out
for your real SSO/identity provider — this is enough to gate access for
a small internal review team and keep a record of who approved what.

Credentials are configured via Streamlit secrets (.streamlit/secrets.toml):

    [advisors]
    asha = "c775e7b757ede630cd0aa1113bd102661ab38829ca52a6422ab782862f268646"  # sha256 of the real password
    vikram = "..."

If no [advisors] section is configured (e.g. running the demo locally),
falls back to a single demo account: username "advisor_demo", password
"demo1234" — clearly not for production use.
"""

import hashlib
from typing import Optional

import streamlit as st

DEMO_USERNAME = "advisor_demo"
DEMO_PASSWORD_HASH = hashlib.sha256("demo1234".encode("utf-8")).hexdigest()


def _hash_password(password: str) -> str:
    return hashlib.sha256(password.encode("utf-8")).hexdigest()


def _get_configured_advisors() -> dict:
    """Reads username -> sha256(password) map from st.secrets, or falls
    back to the demo account if nothing is configured."""
    try:
        configured = dict(st.secrets["advisors"])
        if configured:
            return configured
    except Exception:
        pass
    return {DEMO_USERNAME: DEMO_PASSWORD_HASH}


def is_logged_in() -> bool:
    return bool(st.session_state.get("advisor_id"))


def current_advisor_id() -> Optional[str]:
    return st.session_state.get("advisor_id")


def logout():
    st.session_state.pop("advisor_id", None)


def render_login() -> bool:
    """
    Renders the login form. Returns True if the advisor is authenticated
    (either just now, or already in session_state from a prior rerun).
    """
    if is_logged_in():
        return True

    advisors = _get_configured_advisors()
    using_demo = DEMO_USERNAME in advisors and len(advisors) == 1

    st.title("Shree Advisor Dashboard")
    st.caption("Human-in-the-loop review for AI-drafted financial guidance")

    if using_demo:
        st.info(
            "No advisor accounts configured in secrets.toml — running with a "
            "demo account. Username: `advisor_demo`, Password: `demo1234`. "
            "Configure `[advisors]` in `.streamlit/secrets.toml` before "
            "deploying with real reviewers.",
            icon="ℹ️",
        )

    with st.form("login_form", clear_on_submit=False):
        username = st.text_input("Advisor username")
        password = st.text_input("Password", type="password")
        submitted = st.form_submit_button("Log in", use_container_width=True)

    if submitted:
        expected_hash = advisors.get(username.strip())
        if expected_hash and _hash_password(password) == expected_hash:
            st.session_state["advisor_id"] = username.strip()
            st.rerun()
        else:
            st.error("Invalid username or password.")

    return is_logged_in()

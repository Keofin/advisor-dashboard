"""
components/review_panel.py
-----------------------------------------------------------------------
Renders a single queued conversation for human review.
"""

import streamlit as st

# Safe import whether imported from root or module
try:
    import data_client
except ModuleNotFoundError:
    from components import data_client

RISK_FLAG_LABELS = {
    "payday_loan_pattern": ("🔴", "Payday loan pattern"),
    "loan_stacking_pattern": ("🔴", "Loan-stacking pattern"),
    "informal_lender_pattern": ("🔴", "Informal lender pattern"),
    "concealment_request": ("🔴", "Concealment request"),
    "financial_distress_signal": ("🟠", "Distress signal"),
    "high_apr": ("🟡", "High APR"),
    "critical_dti": ("🟡", "Critical debt-to-income ratio"),
    "model_suggested_concealment": ("🔴", "Model suggested concealment (caught)"),
    "model_endorsed_informal_lender": ("🔴", "Model endorsed informal lender (caught)"),
    "model_endorsed_payday_pattern": ("🔴", "Model endorsed payday pattern (caught)"),
}


def render_risk_badges(risk_flags):
    if not risk_flags:
        st.success("No risk flags on this conversation.", icon="✅")
        return
    for flag in risk_flags:
        emoji, label = RISK_FLAG_LABELS.get(flag, ("⚪", flag))
        st.markdown(f"{emoji} **{label}**")


def render_tool_results(tool_results):
    if not tool_results:
        return
    st.caption("Deterministic calculation used to ground this reply:")
    if tool_results.get("type") == "emi":
        c1, c2, c3 = st.columns(3)
        c1.metric("Monthly EMI", f"₹{tool_results.get('emi', 0):,.2f}")
        c2.metric("Total payment", f"₹{tool_results.get('totalPayment', 0):,.2f}")
        c3.metric("Total interest", f"₹{tool_results.get('totalInterest', 0):,.2f}")
    elif tool_results.get("type") == "dti":
        c1, c2 = st.columns(2)
        c1.metric("DTI %", f"{tool_results.get('dtiPct', 0):.1f}%")
        c2.metric("Band", tool_results.get("band", "—"))
    else:
        st.json(tool_results)


def render_review_panel(item: dict, advisor_id: str):
    st.subheader(f"Conversation {item['id']}")

    meta_cols = st.columns(3)
    meta_cols[0].caption(f"Received: {item.get('received_at', '—')}")
    meta_cols[1].caption(f"Language: {item.get('language', '—')}")
    meta_cols[2].caption(
        "⚠️ Distress detected" if item.get("distress_detected") else "No distress signal"
    )

    render_risk_badges(item.get("risk_flags", []))
    render_tool_results(item.get("tool_results"))

    st.divider()

    left, right = st.columns(2)
    with left:
        st.markdown("**User message**")
        st.info(item.get("user_message", ""))
    with right:
        st.markdown("**AI-drafted reply**")
        st.warning(item.get("ai_draft_reply", ""))

    st.divider()
    st.markdown("**Your response** (edit freely before sending)")

    edited_reply = st.text_area(
        "Final reply to send",
        value=item.get("ai_draft_reply", ""),
        height=180,
        key=f"edit_{item['id']}",
        label_visibility="collapsed",
    )

    reject_reason = st.text_input(
        "Reason (required if rejecting — logged for audit, not sent to user)",
        key=f"reason_{item['id']}",
    )

    approve_col, reject_col = st.columns(2)

    with approve_col:
        if st.button("✅ Approve & Send", key=f"approve_{item['id']}", use_container_width=True, type="primary"):
            was_edited = edited_reply.strip() != item.get("ai_draft_reply", "").strip()
            success = data_client.submit_review(
                item_id=item["id"],
                advisor_id=advisor_id,
                action="approve",
                final_reply=edited_reply,
                override_reason="advisor_edited" if was_edited else None,
            )
            if success:
                st.toast("Reply approved and sent.", icon="✅")
                st.rerun()
            else:
                st.error("Could not submit approval — see error above.")

    with reject_col:
        if st.button("🚫 Reject", key=f"reject_{item['id']}", use_container_width=True):
            if not reject_reason.strip():
                st.error("Please add a reason before rejecting — this is logged for audit.")
            else:
                success = data_client.submit_review(
                    item_id=item["id"],
                    advisor_id=advisor_id,
                    action="reject",
                    final_reply=None,
                    override_reason=reject_reason.strip(),
                )
                if success:
                    st.toast("Reply rejected.", icon="🚫")
                    st.rerun()
                else:
                    st.error("Could not submit rejection — see error above.")
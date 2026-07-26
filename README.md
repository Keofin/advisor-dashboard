# Phase 3 — Human-in-the-Loop Advisor Dashboard

```
advisor-dashboard/
  requirements.txt
  app.py                            # main entry point (3.1)
  components/
    auth.py                         # advisor login
    data_client.py                  # demo-mode / live-API abstraction
    review_panel.py                 # side-by-side review + edit + approve UI (3.2)
  sample_data/queue_sample.json     # demo data — 4 realistic sample conversations
  .streamlit/secrets.toml.example   # template for advisor accounts + backend config
```

## Try it now (zero configuration)

```bash
cd advisor-dashboard
pip install -r requirements.txt
streamlit run app.py
```

Log in with the demo account shown on screen (`advisor_demo` / `demo1234`).
You'll see a queue of 3 pending sample conversations — including one
payday-loan-risk case, one high-DTI case, and one distress case — plus a
History tab showing one already-approved example. Approving/rejecting
updates the in-memory demo queue for the rest of your session.

I wrote and functionally tested the queue logic (filtering, sort order,
approve/reject state transitions, and the HMAC signing helper) against
stub versions of `streamlit`/`requests` in this sandbox, since it has no
network access to actually `pip install streamlit`. The core Python logic
in `data_client.py` is verified; the visual rendering in `app.py` /
`review_panel.py` uses standard, well-established Streamlit APIs but
hasn't been visually confirmed in a real browser — worth a quick look
after `streamlit run app.py` on your machine before trusting it fully.

## What's in the review panel (3.2)

For each queued conversation, an advisor sees:
- the original user message
- risk flags as colour-coded badges (🔴 hard-blocked patterns like payday
  loans, 🟠 distress signals, 🟡 numeric thresholds like high APR/critical DTI)
- any deterministic tool result (EMI/DTI numbers) that grounded the AI's reply
- the AI-drafted reply, and an editable text box pre-filled with it
- **Approve & Send** (records whether it was edited unchanged or modified)
  and **Reject** (requires a reason, nothing is sent to the user)

Nothing reaches the end user without going through this screen for any
conversation the Worker flagged `escalate_to_human: true`.

## Going from demo to live

Two things to wire up when you're ready to connect this to real traffic:

1. **Advisor accounts** — add a `[advisors]` table to
   `.streamlit/secrets.toml` (see the `.example` file) mapping usernames to
   `sha256(password)` hashes. This is intentionally simple (stdlib-only,
   matching the `streamlit`/`requests`/`pandas` dependency list you
   specified) — for a larger advisor team, swap `components/auth.py` for
   real SSO.

2. **Backend queue source** — set `[data_source] mode = "api"` in secrets
   and point `base_url` at wherever the Phase 1/2 escalated conversations
   actually live. You'll need to add two routes to that backend:
   - `GET /queue?status=pending` → list of queue items in the same shape
     as `sample_data/queue_sample.json`
   - `POST /queue/{id}/review` → accepts the signed payload `data_client.py`
     sends (same HMAC-SHA256 scheme as Phase 2's `Code.gs`, **but with
     sorted JSON keys** — see the note in `data_client.py` for why that
     detail matters for signature verification).

   The natural home for these routes is either an extension of the
   Cloudflare Worker (`/api/v1/queue/*`) backed by KV/D1, or additional
   `doGet`/`doPost` actions in the Phase 2 Apps Script if you're staying
   on Sheets for now — I can build either once you tell me which you'd
   rather extend.

## Next up

Phase 4: unit test review (already partly done for the math tools),
`wrangler deploy`, and an end-to-end test threading a request through
risk checks → math tools → LLM → (if escalated) this dashboard. Say the
word when you want to tackle it.

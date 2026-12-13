# Red-flag catalog — dangerous combos and their fixes

Single answers rarely sink an agent; combinations do. `spec_check.py`
flags these deterministically. Severity follows the chain: injection is
only as bad as the agency behind it.

## Critical

- **Autonomous + dangerous tools + untrusted input + no approval gate**
  (ASI01/ASI02). Fix: drop a rung, split read/write tools, gate
  irreversible calls, or stop reading untrusted content — any one
  breaks the chain; two is defense in depth.
- **Secrets in context/memory/logs** (LLM02/LLM07). Fix: secrets live
  in a vault/tool layer the model cannot read; rotate anything that
  ever entered a prompt or log.

## High

- **Paid APIs + no spend cap** (LLM10). Fix: hard caps outside the
  model, per user/task/day, alerts before the cap.
- **Shared/inherited/long-lived credentials** (ASI03, confused
  deputy). Fix: own agent identity, audience-bound short-lived tokens,
  no passthrough of inbound tokens to upstreams.
- **Sensitive data + no tenant isolation** (LLM08/ASI06). Fix:
  per-tenant stores or enforced retrieval filters, cross-tenant tests.
- **No kill switch + external comms** (ASI10). Fix: credential-revoking
  kill switch, tested; gate or template external messages.
- **Untrusted input → persistent memory, no defenses** (ASI06). Fix:
  provenance-tagged memory writes, review before persistence, expiry.

## Medium

- **Acting autonomy + no escalation path** (ASI08/ASI09). Fix: named
  human takeover with context handoff; uncertainty escalates.
- **Acting autonomy + no loop limits** (ASI08). Fix: hard step budget.
- **No audit trail** (ASI10). Fix: tamper-evident action log with
  agent/task/approver attribution.
- **Tool output treated as trusted** (ASI04). Fix: treat descriptions
  and results as untrusted; pin definitions, alert on change (rug pull).
- **Dangerous tools + no output validation** (LLM05/ASI05). Fix: schema
  validation and encoding at HTML/SQL/shell sinks.

## Interview red flags (answers that mean "dig here")

- "The prompt tells it not to…" — prompt text is not a control.
- "Only internal users" — internal content is still untrusted input;
  insiders and compromised accounts exist.
- "We'll add limits later" — later is after the first bill/incident.
- "The vendor handles security" — which part, evidenced how?
- "It needs admin for now" — temporary privilege is permanent until
  an incident removes it.
- Nobody can name the owner, the kill switch, or the tool list.

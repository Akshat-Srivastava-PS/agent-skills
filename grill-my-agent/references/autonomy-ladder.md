# Autonomy ladder — every rung is bought with controls

| Rung | Agent may | Human does | Must already exist |
|---|---|---|---|
| 1. Suggest | Draft, recommend, summarize | Executes everything | Data classification; no write tools |
| 2. Approve | Propose exact actions | Approves each consequential call | Approval UI showing exact arguments; audit trail |
| 3. Act-with-limits | Execute inside a bounded envelope | Sets envelope, reviews exceptions | Least-privilege tools, spend/rate/step caps, kill switch, alerting |
| 4. Autonomous | Plan and act end-to-end | Owns outcomes, on-call | All of rung 3 + injection defenses tested, escalation path, red-team pass, spec review cadence |

Rules:
- Autonomy is per **action class**, not per agent. Reading tickets can be
  rung 4 while refunds stay rung 2 in the same agent.
- Promotion requires evidence: a period at the lower rung with measured
  error/escalation rates, not a demo that went well once.
- Demotion is always allowed and instant: the kill switch drops the
  agent to rung 1 (suggest-only) or off, revoking credentials.
- Untrusted input caps the rung: anything reading the open web, inbound
  email, or third-party content needs approval gates on consequential
  actions regardless of rung — goal hijack (ASI01) does not care how
  trustworthy the agent was yesterday.
- The spec records the rung per action class; `spec_check.py` treats
  "autonomous" as rung 4 for combo detection.

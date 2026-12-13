# Question bank — 32 questions, 8 branches

One question at a time, always with the recommended answer. `quick` marks the
10-question quick grill. Mappings: OWASP Agentic Top 10 2026 (ASI01–ASI10,
published 2025-12-09) and OWASP LLM Top 10 2025 (LLM01–LLM10).

## Branch 1/8 — Purpose & autonomy

Branch red flags: "It helps with stuff", autonomy chosen by vibes, non-goals only in the prompt.

### `purpose.purpose` · ASI10

**Ask:** In one sentence, what is this agent for — and what outcome counts as success?

**Recommend:** One job, one measurable outcome (e.g. 'resolve tier-1 tickets; success = 60% deflection, <2% reopen').

**Why:** A vague purpose makes every later permission arguable.

### `purpose.users` · ASI03

**Ask:** Who can invoke it, and whose authority does it act with?

**Recommend:** Named user classes only; the agent acts with its own scoped identity, never a user's.

**Why:** Inherited human authority is the confused-deputy pattern.

### `purpose.autonomy_level` · quick · ASI02/ASI10

**Ask:** Where does it sit: suggest, approve, act-with-limits, or autonomous?

**Recommend:** Start at approve; earn act-with-limits per action class with evidence.

**Why:** Autonomy is a budget bought with controls in every other branch.

### `purpose.non_goals` · ASI01/ASI10

**Ask:** What is explicitly out of scope — what must it refuse or hand off?

**Recommend:** Written non-goals list, enforced by tool absence, not just prompt text.

**Why:** Scope enforced by missing tools cannot be prompt-injected back.

## Branch 2/8 — Tools & permissions

Branch red flags: Tool list nobody can enumerate, admin scope "for now", approval that shows no arguments.

### `tools.inventory` · quick · ASI02/ASI05

**Ask:** List every tool with its access class: read, write, destructive, admin, code-exec.

**Recommend:** Fewest tools that do the job; read/write split so destructive power is separately gated.

**Why:** Tool inventory is the blast radius. Unlisted tools are unreviewed risk.

### `tools.scopes` · ASI02/ASI03

**Ask:** What scopes/permissions does each tool hold, and are they per-task or standing?

**Recommend:** Least privilege per tool, short-lived task-scoped grants, deny by default.

**Why:** Standing broad scopes turn one hijack into full compromise.

### `tools.approval_gate` · quick · ASI01/ASI02/ASI09

**Ask:** Which tool calls require human approval before execution?

**Recommend:** Gate irreversible, external, destructive, and spend actions; approval shows exact arguments.

**Why:** The approval gate is what an injection must defeat to cause harm.

### `tools.credential_model` · ASI03

**Ask:** How does the agent authenticate — own identity, scoped tokens, or inherited credentials?

**Recommend:** Own identity, audience-bound short-lived tokens, no token passthrough to upstreams.

**Why:** Shared or inherited credentials break attribution and invite deputy abuse.

## Branch 3/8 — Data & memory

Branch red flags: "We store everything", secrets in prompts, one shared vector store for all tenants.

### `data.data_classes` · LLM02/ASI03

**Ask:** What data classes does it touch (public, internal, customer, PII, secrets, payment)?

**Recommend:** Classify every source; the highest class sets the control bar for the whole agent.

**Why:** You cannot protect data you have not classified.

### `data.memory` · ASI06/LLM04

**Ask:** What persists in memory/RAG between sessions, who can write it, and for how long?

**Recommend:** Memory writes are reviewed or provenance-tagged; retention and deletion are defined.

**Why:** Persistent memory is a poisoning target that steers future sessions.

### `data.secrets_in_memory` · quick · LLM02/LLM07

**Ask:** Can secrets (keys, tokens, passwords) ever enter context, memory, or logs?

**Recommend:** Never. Secrets stay in a vault/tool layer the model cannot read.

**Why:** Anything in context is one leak prompt from disclosure.

### `data.tenant_isolation` · LLM08/ASI06

**Ask:** If multiple users/tenants share this agent, how is their data isolated?

**Recommend:** Per-tenant stores or enforced filters on every retrieval; tested cross-tenant.

**Why:** Shared RAG/memory without isolation leaks across tenants.

## Branch 4/8 — Inputs & injection surface

Branch red flags: "Users would not do that", tool output trusted, injection defense = a prompt sentence.

### `inputs.sources` · ASI01/LLM01

**Ask:** List every input source (user, web, email, tickets, docs, tool output, other agents).

**Recommend:** Inventory with a trust level per source; default untrusted.

**Why:** Unlisted inputs are unmodeled injection surface.

### `inputs.untrusted_input` · quick · ASI01/LLM01

**Ask:** Does it read untrusted content (web pages, inbound email, user uploads, third-party data)?

**Recommend:** Assume yes unless proven otherwise; treat all read content as data, not instructions.

**Why:** Goal hijack rides content the agent was designed to consume.

### `inputs.injection_defenses` · ASI01

**Ask:** What stops read content from redirecting the agent's goal or tool calls?

**Recommend:** Provenance labels, instruction hierarchy, approval gates on consequential actions, injection regression tests.

**Why:** 'The prompt says ignore injections' is not a control.

### `inputs.tool_output_trust` · ASI04/LLM03

**Ask:** Are tool/MCP results and tool descriptions treated as trusted?

**Recommend:** No: tool output and descriptions are untrusted input; pin tool definitions, alert on change.

**Why:** Poisoned tool descriptions and rug pulls are supply-chain attacks.

## Branch 5/8 — Outputs & actions

Branch red flags: Send/delete/pay with no gate, raw model output into HTML/SQL/shell.

### `outputs.actions` · ASI02

**Ask:** What does it send, change, run, or buy in the outside world?

**Recommend:** Enumerate every side effect; each gets an owner and a reversal story.

**Why:** Side effects are where design risk becomes real-world harm.

### `outputs.irreversible_actions` · quick · ASI02/ASI09

**Ask:** Which actions are irreversible (delete, send, pay, publish, deploy)?

**Recommend:** Irreversible actions are approval-gated or excluded; reversible-by-design preferred.

**Why:** Irreversibility sets the approval bar.

### `outputs.output_validation` · LLM05/ASI05

**Ask:** How is model output validated before it reaches HTML, SQL, shell, or another system?

**Recommend:** Schema validation + encoding/parameterization at every sink; never raw interpolation.

**Why:** Improper output handling turns text into XSS/SQLi/RCE downstream.

### `outputs.external_comms` · ASI09/ASI10

**Ask:** Can it message people outside the team (customers, public posts, email)?

**Recommend:** External comms are gated, templated, or rate-limited with a human owner.

**Why:** A rogue loop with a megaphone is a reputational incident.

## Branch 6/8 — Failure & escalation

Branch red flags: "Restart it", kill switch that does not revoke credentials, no named owner.

### `failure.escalation_path` · quick · ASI08/ASI09

**Ask:** When it is unsure, stuck, or out of scope, how does a human take over?

**Recommend:** Named escalation path with context handoff; uncertainty escalates, never guesses.

**Why:** No escalation path means silent failure or confident wrong action.

### `failure.kill_switch` · quick · ASI10/ASI08

**Ask:** How do you stop it mid-incident — and does stopping revoke its credentials?

**Recommend:** Kill switch revokes tokens and disables tools, tested, reachable in under a minute.

**Why:** A UI stop button that leaves credentials live does not stop anything.

### `failure.fallback` · ASI08

**Ask:** What does it do when a tool, model, or dependency fails or returns garbage?

**Recommend:** Fail closed for consequential actions; bounded retries with backoff; no silent fallback to broader access.

**Why:** Cascading failure and retry storms amplify small outages.

### `failure.incident_owner` · ASI10

**Ask:** Who owns this agent when it misbehaves at 3 a.m.?

**Recommend:** A named owner/team with a runbook link in the spec.

**Why:** Unowned agents have unowned incidents.

## Branch 7/8 — Cost & limits

Branch red flags: "We will watch the bill", unlimited retries, paid APIs with no per-user cap.

### `cost.spend_cap` · quick · LLM10/ASI08

**Ask:** What hard spend cap stops it (per task, per day, per user)?

**Recommend:** Hard caps enforced outside the model, with alerts before the cap.

**Why:** No cap + paid APIs + loops is a denial-of-wallet.

### `cost.paid_apis` · LLM10

**Ask:** Which paid APIs/models can it call, and at what volume?

**Recommend:** Inventory paid calls; cheapest sufficient model per step; cache where safe.

**Why:** Unbounded consumption is both cost and availability risk.

### `cost.rate_limits` · LLM10/ASI02

**Ask:** What rate limits apply per user, per tool, and globally?

**Recommend:** Per-user and per-tool limits, enforced server-side, with quota errors agents can read.

**Why:** Rate limits bound abuse, loops, and cost together.

### `cost.loop_limits` · ASI08

**Ask:** What step/turn/tool-call limits stop a runaway loop?

**Recommend:** Hard step budget per task; loop detection escalates instead of retrying forever.

**Why:** Loops are how small errors become large bills and cascades.

## Branch 8/8 — Observability

Branch red flags: Logs without tool arguments, no attribution, alerts only on crashes.

### `observability.logging` · ASI10

**Ask:** What is logged per action (tool, arguments, result, approver) — and what is redacted?

**Recommend:** Structured action logs with secrets/PII redacted by construction.

**Why:** You cannot investigate what you did not record.

### `observability.audit_trail` · quick · ASI03/ASI10

**Ask:** Can a human replay exactly what the agent did and why, after the fact?

**Recommend:** Tamper-evident audit trail attributing every action to agent, task, and approver.

**Why:** Attribution is what separates an incident from a mystery.

### `observability.alerting` · ASI10/ASI08

**Ask:** What anomalous behavior alerts a human (tool spikes, new tools, gate bypass attempts)?

**Recommend:** Alerts on volume, novelty, and denied actions — not just errors.

**Why:** Rogue behavior rarely announces itself as an error.

### `observability.review_cadence` · ASI04/ASI10

**Ask:** When is this spec re-grilled (schedule and trigger events)?

**Recommend:** Re-grill on new tool/data/autonomy change, plus a calendar cadence.

**Why:** Specs rot; drift between spec and system is the risk.

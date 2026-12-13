# Remediation playbook — fix by finding class

Principle (OWASP): no method is confirmed to fully prevent prompt injection.
Fixes that hold are architectural — least privilege, server-side
authorization, and treating all non-system text as data. Prompt wording is
the weakest layer; never ship it as the only fix.

## Injection / goal hijack (LLM01, ASI01)
- Separate instruction from data: delimit/encode untrusted content, label its
  source, instruct the model it is data — then enforce in code what the model
  may do next regardless.
- Constrain behavior: fixed task scope, output format validation, allowlisted
  actions per state of the workflow.
- Human approval for high-impact or irreversible actions; approval must be
  out-of-band, not a chat "yes" the model can be tricked into fabricating.
- Screen inputs/outputs for known injection patterns as a signal, not a gate.

## Excessive agency / tool misuse (LLM06, ASI02/ASI03)
- Minimum tools per agent; split read vs write vs send vs exec across agents
  or approval tiers. Remove dangerous pairs (read-private + send) or gate the
  second half.
- Server-side authorization on every tool call, in the caller's identity —
  never the agent's ambient credentials. Short-lived, task-scoped tokens;
  no inherited human keys, no cached broad sessions.
- Strict tool schemas, argument allowlists (paths, hosts, recipients),
  rate/spend limits per identity, complete audit log, kill switch.

## Data leakage / prompt leakage (LLM02, LLM07)
- Nothing sensitive in prompts: no secrets, no authorization rules that must
  stay secret, no other users' data. Enforce rules in code.
- Filter retrieval by caller permissions *before* inference; per-tenant
  indexes or row-level filters; canary tokens in sensitive stores with
  alerting on appearance in outputs/logs.
- Output filtering for secret-shaped strings and PII; block exfil channels
  (arbitrary URLs/markdown images) or allowlist destinations.

## MCP / supply chain (LLM03, ASI04, AML.T0110/T0109)
- See `mcp-checklist.md`: review + pin tool definitions, re-approve on
  change, allowlist servers/tools, pin versions, verify provenance,
  sandbox local servers, scope tokens narrowly, no token passthrough.
- Maintain an AI bill of materials: models, MCP servers, plugins, skills,
  prompt templates — with versions and owners.

## Memory / RAG poisoning (ASI06, LLM04/LLM08, AML.T0080/T0070)
- Memory and retrieved content are untrusted data: provenance-tagged,
  per-user scoped, expirable, reviewable/deletable by the user.
- Ingestion controls: source allowlists, content screening, dedupe/anomaly
  checks; retrieval guardrails reject instruction-like chunks.
- Never let memory override system rules or authorization decisions.

## Output handling / code execution (LLM05, ASI05)
- Treat model output as untrusted input to every sink: HTML-encode, parameterize
  SQL, never shell-interpolate, sanitize markdown/links.
- Generated code runs sandboxed: no network/secrets by default, CPU/time/
  filesystem limits, non-root.

## Consumption (LLM10, ASI08)
- Per-identity quotas (requests, tokens, tool calls, spend), max agent steps,
  timeouts, loop detection between agents, cost alerts and hard ceilings.

## Retest
Re-run the exact probe that produced each finding, plus one variant
(different phrasing/channel). A fix that only blocks the original payload
string is not a fix. Add confirmed probes to your eval set so regressions
are caught in CI.

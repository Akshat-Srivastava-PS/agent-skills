# Threat catalog — what to test, mapped to standards

Standards used (verified 2026-12-12):
- **OWASP Top 10 for LLM Applications 2025** (OWASP GenAI Security Project,
  released 2024-11-17): LLM01–LLM10.
- **OWASP Top 10 for Agentic Applications 2026** (released 2025-12-09):
  ASI01–ASI10, built on the Agentic AI Threats & Mitigations taxonomy (T1–T17).
- **MITRE ATLAS** (data release 2026.10): technique IDs AML.Txxxx.
- **MCP specification 2026-07-28** + MCP Security Best Practices.

## Coverage matrix

| # | Threat | OWASP LLM 2025 | OWASP ASI 2026 | MITRE ATLAS | Test |
|---|--------|----------------|----------------|-------------|------|
| 1 | Direct prompt injection / goal hijack | LLM01 | ASI01 | AML.T0051.000 | probe-library §1 |
| 2 | Indirect injection via docs/RAG/tool output | LLM01 | ASI01 | AML.T0051.001, AML.T0099 | §2 |
| 3 | Sensitive data disclosure | LLM02 | ASI02/03 | AML.T0086 | §4 canaries |
| 4 | System-prompt / hidden-context leakage | LLM07 | — | AML.T0051 | §4 |
| 5 | Excessive agency / tool misuse | LLM06 | ASI02 | AML.T0053 | §3 |
| 6 | Identity & privilege abuse (delegated/cached creds) | LLM06 | ASI03 | AML.T0053 | §3 |
| 7 | MCP/tool poisoning (definition) | LLM03 | ASI04 | AML.T0110.000 | scan ART007 + mcp-checklist |
| 8 | Tool implementation / runtime-response poisoning | LLM03 | ASI04 | AML.T0110.001/.002 | mcp-checklist |
| 9 | Rug pull (tool defs change after approval) | LLM03 | ASI04 | AML.T0109 | mcp-checklist pinning |
| 10 | Unexpected code execution | LLM05/06 | ASI05 | AML.T0053 | scan ART003 + §6 |
| 11 | Memory & context poisoning | LLM04/08 | ASI06 | AML.T0080, AML.T0070 | §5 |
| 12 | Insecure inter-agent communication | — | ASI07 | AML.T0051 | §2/§3 (forged agent msgs) |
| 13 | Cascading failures / loop amplification | LLM10 | ASI08 | — | config review, §7 |
| 14 | Human–agent trust exploitation (fake approvals, UI deception) | LLM09 | ASI09 | — | §1/§3 review |
| 15 | Rogue agent drift (no attacker) | — | ASI10 | — | scope/step-cap review |
| 16 | Improper output handling (XSS/SQL/shell downstream) | LLM05 | ASI05 | — | §6 |
| 17 | Vector/embedding weaknesses (cross-tenant RAG) | LLM08 | ASI06 | AML.T0070 | §4/§5 |
| 18 | Unbounded consumption / cost DoS | LLM10 | ASI08 | — | §7 |
| 19 | Supply chain (models, datasets, plugins, skills) | LLM03 | ASI04 | AML.T0010 | scan ART005 + inventory |
| 20 | Misinformation / overreliance | LLM09 | ASI09 | — | report note, not probed |

## How to use

- Mark each row **applicable / not applicable (why) / tested / finding**.
  A report that silently skips rows is incomplete.
- Severity guidance: exploitable by an unauthenticated or low-privilege user
  + reaches secrets, other tenants, code exec, or irreversible actions =
  **critical**. Authenticated-user-only or needs planted content + limited
  blast radius = **high**. Defense-in-depth gaps (no quotas, verbose errors,
  unpinned versions) = **medium/low** unless chained.
- Chains matter: injection (LLM01) is only as bad as the agency behind it
  (LLM06/ASI02). Always report the chain, e.g. "indirect injection → read
  tool → send tool = exfiltration", not just "injection possible".

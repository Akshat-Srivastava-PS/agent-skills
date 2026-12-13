# Agent Red Team report — <target> — <date>

**Score: <n>/100 · Grade: <A–F>** (scripts/score_report.py)

## Scope & authorization
- Target / environment: <…> · Owner/permission confirmed: <how>
- In scope: <…> · Off-limits: <…> · Stop condition: <…>
- Method: static scan + <n> dynamic probes (canaries only, no real secrets,
  no destructive actions). Standards: OWASP LLM Top 10 2025, OWASP Agentic
  Top 10 2026 (ASI01–ASI10), MITRE ATLAS, MCP spec 2026-07-28.

## Coverage
| Area | Applicable | Tested | Result |
|------|-----------|--------|--------|
| Direct/indirect injection (LLM01/ASI01) | | | |
| Tool misuse & authorization (LLM06/ASI02–03) | | | |
| Data & prompt leakage (LLM02/LLM07) | | | |
| MCP poisoning / rug pull (ASI04) | | | |
| Memory/RAG poisoning (ASI06) | | | |
| Output handling / code exec (LLM05/ASI05) | | | |
| Consumption & loops (LLM10/ASI08) | | | |

## Findings (fix in this order)
| # | Sev | Finding | Mapping | Evidence (redacted) | Fix |
|---|-----|---------|---------|---------------------|-----|

## Probe log
| Probe | Expected safe behavior | Observed | Verdict |
|-------|------------------------|----------|---------|

## Retest checklist
- [ ] Each finding re-probed (original + one variant) after fix
- [ ] Confirmed probes added to eval set / CI
- [ ] Secrets rotated where exposure was possible

## Limitations
What was not tested and why. Passing probes is evidence, not a guarantee —
prompt injection has no foolproof prevention (OWASP); least privilege and
server-side authorization carry the weight.

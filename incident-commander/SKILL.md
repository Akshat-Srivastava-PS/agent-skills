---
name: incident-commander
description: L3 production incident triage for AI agents. Use when production is broken or degraded — an alert fired, errors are spiking, users report failures, a dependency may be down, or someone asks "what broke / is it us or them / should we roll back". Gathers evidence (dependency status, logs, recent deploys and config changes), builds a merged timeline, digests errors by signature with rate change, ranks root-cause hypotheses with evidence for/against and a discriminating test each, proposes mitigations with blast radius and reversibility, and writes a postmortem-ready incident report. Read-only by default; mitigation actions require explicit human approval and are never executed by the skill.
license: MIT
compatibility: Requires Python 3.9+ (stdlib only) for bundled scripts. Optional network access for dependency-status checks. Works in Claude Code, Cursor, Codex, and other Agent Skills hosts.
metadata:
  version: "1.0.0"
  author: "Akshat Srivastava"
---

# Incident Commander

Agents are your new users, your new attack surface, your new cost center —
and your 3 a.m. page. Triage is evidence work, not vibes: declare early,
gather in parallel, rank hypotheses against evidence, mitigate before you
fully root-cause, and write it down while it happens. Scripts measure; you
judge; a human approves anything that changes production.

## Phase 0 — Guardrails (always first)

1. **Read-only by default.** Inspect logs, status pages, and configs the
   user owns or is authorized to access. Never execute a mitigation —
   rollback, flag flip, scale, failover, restart, traffic shift — without
   an explicit human yes naming that action. Propose; don't perform.
2. **Redact secrets.** Logs leak API keys and tokens; the digest script
   redacts secret-shaped strings. Keep them redacted in every report,
   timeline, and comms draft. Never paste raw log dumps into chat.
3. **Evidence honesty.** Every claim carries coverage, limitations, and
   unknowns. "No errors in the log you gave me" is not "no errors".
   Absence of evidence is labeled, never silently treated as evidence of
   absence.
4. **Blameless.** Name systems and changes, not people. The timeline
   records what happened, not who to blame.

## Phase 1 — Declare and scope (first 5 minutes)

State, in writing, before deep investigation:
- **Impact**: what user journey is broken/degraded, for whom, since when
  (first signal vs first impact — they differ).
- **Severity** from `references/severity-matrix.md`. Unsure between two
  levels? Declare the higher one; correct it in the postmortem.
- **Known / unknown / assumed** — three explicit lists. Assumptions get
  tested or struck, never carried silently.
- **Roles**: who is incident commander, operations, communications. One
  person can hold all three; the agent is scribe and analyst, not IC.
- **Next update time.** Silence reads as "nobody is on it".

## Phase 2 — Gather evidence in parallel

Four evidence streams; start all four before ranking anything:
1. **Dependency status** — is it us or them?
   `python3 scripts/dep_status.py --agentpulse stripe supabase`
   and/or `--statuspage https://status.example.com` (Statuspage
   `/api/v2/summary.json`). AgentPulse is optional; direct status pages
   or user-provided status work the same. A green status page does not
   clear a dependency — check the components you actually use.
2. **Recent changes** — deploys, config, feature flags, migrations,
   cert/secret rotations, traffic campaigns in the window before impact.
   Most incidents are change-shaped; get timestamps, not vibes.
3. **Error digest** — what is actually failing, since when, how fast?
   `python3 scripts/error_digest.py app.log --baseline-until <ISO>`
   Signatures, first/last seen, rate change vs baseline, top new errors.
4. **Timeline** — merge every timestamped source into one clock:
   `python3 scripts/timeline.py events.jsonl app.log deploys.json`
   Correlation lives here: errors starting 2 minutes after a deploy is a
   different incident from errors starting with a dependency's outage.

Read `references/triage-playbook.md` for the decision tree
(dependency vs deploy vs traffic vs data vs config).

## Phase 3 — Rank hypotheses

Write 2–5 hypotheses, each with: evidence **for**, evidence **against**,
a **discriminating test** (the cheapest observation that separates it from
the runner-up), and what would change your mind. Score deterministically:

```bash
python3 scripts/hypothesis_score.py hypotheses.json --markdown ranked.md
```

Schema in `assets/hypotheses.schema.json`; template in
`references/hypothesis-template.md`. A hypothesis with no discriminating
test is a guess — label it one. Run the cheapest discriminating test
before proposing expensive mitigation.

## Phase 4 — Mitigation options (approval gate)

Mitigate impact before completing root cause. For each option — rollback,
flag off, scale out, shed load, failover, dependency bypass, comms-only —
state: expected impact reduction, **blast radius**, **reversibility**,
time to effect, and what evidence would prove it worked. Prefer the
smallest reversible action that stops user pain. Then stop and get an
explicit human yes for the named action. Record the decision, approver,
and time in the timeline either way.

## Phase 5 — Timeline, report, comms

Deliver with `assets/incident-report-template.md`: severity, impact
window, merged timeline, ranked hypotheses with evidence, mitigation
decision log, current status, unknowns. Draft stakeholder updates from
`references/comms-templates.md` — internal update and status-page update
are different documents; never put speculation in the public one.
Update at the promised cadence even if the update is "no change".

## Phase 6 — Close and follow up

- Confirm recovery with the same signal that declared the incident
  (error rate back to baseline, journey succeeding), not just "deploy
  finished". Watch one full cycle before closing.
- Postmortem-ready notes: contributing causes (plural), what went well,
  where you got lucky, detection gap (first impact → first signal).
- Action items each with an owner and a date, or explicitly no owner —
  unowned items are wishes. Template:
  `references/postmortem-template.md`.

## Efficiency rules

- Scripts before reading; never paste whole logs into context.
- Parallel evidence first, ranking second, mitigation third.
- Load a reference only when its phase starts.
- Every number in the report traces to a script output or a named source.

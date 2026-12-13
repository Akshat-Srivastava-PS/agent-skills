# incident-commander

**L3 production incident triage for AI agents: evidence first, ranked
hypotheses, mitigation behind an approval gate.**

Agents are your new users, your new attack surface, your new cost center —
and your 3 a.m. page. When production breaks, this skill runs the triage
loop an experienced L3 lead runs: declare severity and impact, gather
evidence in parallel (dependency status, recent changes, error digest,
merged timeline), rank root-cause hypotheses with evidence for/against
and a discriminating test each, propose mitigations with blast radius and
reversibility, and write the postmortem-ready report while it happens.
Read-only by default — it never executes a rollback, flag flip, or
failover without an explicit human yes.

An [Agent Skill](https://agentskills.io) (SKILL.md) for Claude Code,
Cursor, Codex, and other Agent Skills hosts. Companions:
[agent-ready](../agent-ready) opens your product to agents;
[agent-red-team](../agent-red-team) makes sure that doesn't get you owned;
[agent-cost](../agent-cost) makes sure it doesn't get you billed;
incident-commander is who you want on the bridge when it breaks anyway.

Built from production L3 practice: the author leads L3 production support
for a major e-commerce client, where his incident automation cut manual
triage by ~70% and MTTR by ~40% (author's stated results). Ops/SRE was
absent from every top-10 skills repo when this was built — workflow packs
teach agents to write code; none teach them to run an incident.

## Install

```bash
# Claude Code (project or personal)
cp -r incident-commander .claude/skills/        # or ~/.claude/skills/
# Codex
cp -r incident-commander .agents/skills/        # or ~/.agents/skills/
# Cursor
cp -r incident-commander .agents/skills/        # or .cursor/skills/
```

Then, when it breaks: "checkout is throwing 5xx, triage it" — or point it
at the evidence: "here's the log and the deploy list, what's the leading
hypothesis and what would prove it?"

## What's inside

- **SKILL.md** — six phases: declare/scope → parallel evidence → ranked
  hypotheses → mitigation options behind an approval gate → timeline/
  report/comms → close and follow up. Blameless, evidence-record style
  (coverage / limitations / unknowns on every claim).
- **references/** — triage playbook (dependency vs deploy vs traffic vs
  data vs config decision tree), severity matrix (SEV-1…5, declare-higher
  rule, IC/Ops/Comms roles), hypothesis template, blameless postmortem
  template, internal vs public comms templates.
- **scripts/** (Python stdlib only, deterministic):
  - `timeline.py` — merge events/logs/deploys into one UTC timeline with
    gap and cluster detection; secrets redacted.
  - `error_digest.py` — error signatures (IDs/numbers collapsed, HTTP
    status codes preserved), first/last seen, rate change vs baseline,
    top new signatures. First-seen beats volume.
  - `hypothesis_score.py` — weighted evidence ranking with confidence
    bands; formula printed in every report.
  - `dep_status.py` — optional live dependency check: AgentPulse slugs,
    any Statuspage `/api/v2/summary.json`, or plain URLs. Failures report
    "unknown", never guessed green.
- **assets/** — incident report template, hypotheses JSON schema,
  severity matrix to copy into your repo.
- **evals/** — five synthetic incident packs (dependency outage, bad
  deploy, traffic spike, secrets in logs, clean/calm) with a runner
  asserting top hypothesis, top signature, redaction, timeline order.

## Worked mini-incident

Checkout 5xx starting 14:07 UTC. Evidence in parallel: provider status
shows payments `major_outage` from 14:05; error digest shows one new
signature — `payment provider timeout after <n>ms` ×31, first seen 14:07,
rate 0/min → 5.2/min; timeline shows last deploy 6h earlier. Ranked:
dependency-outage score 6 (high), bad-deploy −2 (unsupported).
Mitigation proposed, not executed: queue charges with backoff + checkout
banner; rollback explicitly rejected as cargo-cult (nothing of ours
changed). Discriminating test: direct probe of the provider charge
endpoint. That is the whole skill in one paragraph: timestamps and
signatures over vibes.

## Honest limitations

- The skill structures triage; it does not page people, hold the IC role,
  or execute fixes. A human owns decisions and approvals.
- Hypothesis ranking is only as good as the evidence entered. Weights are
  judgment, made explicit and auditable — not probabilities.
- Log parsing covers JSON-lines and ISO-timestamped plain text; exotic
  formats need preprocessing. Signature normalization is heuristic.
- Dependency status is a signal, not ground truth: vendors declare late
  and scope narrowly. Your error signature outranks their banner.
- Severity thresholds are a template (PagerDuty/Google SRE shape), not a
  standard — adapt them to your product before an incident.

## License

MIT

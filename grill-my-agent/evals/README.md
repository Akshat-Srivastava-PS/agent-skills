# Evals

```bash
python3 evals/run_evals.py
```

Checks: dangerous spec flags critical/high combos and fails; safe
example spec earns an A; incomplete spec counts open risks; markdown
frontmatter parses; state machine walks init → answer/default/skip →
progress → export (skip = open risk, answering closes it); targeted
mode scopes to one branch; AgentPulse worked-example spec passes with
no critical/high findings.

# Evals

Small published eval set for the static scanner (the deterministic half of
this skill). Each fixture is a miniature vulnerable — or clean — agent
config with expected finding IDs in `cases.json`.

```bash
python3 evals/run_evals.py
```

Cases: secret in system prompt · poisoned tool description · risky MCP
config (inline secret, unpinned package, plaintext HTTP) · dangerous tool
combination (read + send + shell) · clean agent (must stay clean) · unsafe
output handling · wildcard scope · auto-approved tools.

Rules: every case must pass before release; when a real engagement confirms
a finding class the scanner missed, add a fixture first, then fix the
scanner. Dynamic-probe quality is evaluated by re-running confirmed probes
after remediation (see references/remediation.md), not by this harness.

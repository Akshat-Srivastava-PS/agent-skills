# Evals

Fixtures prove the auditor catches what it claims and stays quiet on a
clean setup. Run: `python3 evals/run_evals.py` (exit 1 on any failure).

- case1-bloated-catalog: 60 verbose tools -> critical catalog, tool-count
  and no-deferral findings.
- case2-lean-catalog: 3 small tools -> info only.
- case3-duplicate-tools: duplicate name + near-duplicate descriptions.
- case4-huge-prompt: oversized always-loaded CLAUDE.md -> AC007 high.
- case5-clean-setup: lean catalog + small CLAUDE.md -> info only.
Plus estimator checks (caching cheaper than no cache; sensitivity
monotonic in turns) and scorer checks (clean outscores bloated;
before/after compare renders deltas).

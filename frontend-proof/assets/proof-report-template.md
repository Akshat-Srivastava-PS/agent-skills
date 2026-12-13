# Frontend proof report — <change>

**Score: <total>/100 — Grade <grade>** (<PASS/FAIL>)
Measured: <date>, <lab/field>, baseline: <commit/build or after-only>

| Gate | Weight | Before | After | Delta | Verdict |
|---|---:|---:|---:|---:|---|
| Performance budgets | 35 | | | | |
| Accessibility (static subset) | 30 | | | | |
| Bundle size | 20 | | | | |
| Visual regression | 15 | | | | |

## Evidence
- Budget results: <per-metric value vs budget, deltas>
- A11y findings: <counts by severity, new vs pre-existing>
- Bundle: <total/JS gzip, delta, largest chunk>
- Visual: <changed %, bbox, intended? human-reviewed by whom>

## Limits
Lab metrics are not field Core Web Vitals. Static a11y is a subset of
WCAG 2.2 AA. Visual diff measures change, not correctness.
Unmeasured gates: <named, or "none">.

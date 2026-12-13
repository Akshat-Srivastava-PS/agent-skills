---
name: frontend-proof
description: Deterministic proof gates before an agent claims a UI change is done. Use after any frontend change, or when asked to verify performance, accessibility, bundle size, or visual regressions — "is this fast enough / accessible / did the layout break / prove it". Measures Core Web Vitals budgets (LCP, INP, CLS), static WCAG accessibility checks, bundle size raw+gzip with before/after diff, and pixel-level visual regression, then produces a graded A-F proof report with deltas. Baseline first, measure after, never claim pass without measurement. Design skills do aesthetics; this does proof.
license: MIT
compatibility: Requires Python 3.9+ (stdlib only) for bundled scripts. Optional Lighthouse/Playwright for lab metrics and screenshots. Works in Claude Code, Cursor, Codex, and other Agent Skills hosts.
metadata:
  version: "1.0.0"
  author: "Akshat Srivastava"
---

# Frontend Proof

"It looks done" is not done. A UI change is done when it is measured:
performance inside budget, no new accessibility violations, bundle not
bloated, pixels unchanged except where intended. This skill is the proof
gate between an agent's edit and its "done" claim.

## Phase 0 — Guardrails (always first)

1. **Never claim pass without measurement.** An unmeasured gate is
   "not measured", scores zero, and is named in the report. Skipping a
   gate cannot earn an A.
2. **Lab ≠ field.** Lighthouse/lab numbers diagnose; Core Web Vitals pass
   is the 75th percentile of real visits over 28 days. Say which you have.
3. **Static a11y is a subset.** Automated checks reach roughly a third of
   WCAG 2.2 A/AA criteria (axe-core ~16–20 of 55; Deque coverage data).
   Keyboard, focus order, and screen-reader behavior need a browser and a
   human. A clean scan is evidence, not conformance.
4. **Visual diff measures change, not correctness.** Intentional changes
   need a human eyeball before the baseline updates. Never auto-approve a
   new baseline to make the gate green.

## Phase 1 — Baseline first

Before the change (or from git stash / previous build), capture:
- metrics JSON (Lighthouse report or simple metrics file),
- the built HTML or page source,
- the dist/build folder,
- screenshots at the viewports that matter.
No baseline? Measure now and label the report "after-only" — deltas are
the proof, absolutes are weaker.

## Phase 2 — Budgets agreed

Defaults are the Core Web Vitals "good" thresholds (web.dev): LCP ≤ 2.5s,
INP ≤ 200ms, CLS ≤ 0.1 (INP replaced FID in March 2024), plus TBT ≤ 200ms
and size caps. Copy `assets/budgets.example.json`, adjust with the user,
commit it. Budgets set a little above today's median fail on regression,
not on history. Detail: `references/cwv-budgets.md`.

## Phase 3 — Measure after (all four gates)

```bash
python3 scripts/budget_check.py after-metrics.json --baseline before-metrics.json
python3 scripts/a11y_scan.py page.html
python3 scripts/bundle_audit.py dist/ --baseline dist-before/
python3 scripts/visual_diff.py baseline.png candidate.png
```

Each script emits gate JSON and a CI-friendly exit code. Save the JSONs;
they are the evidence. References per gate: `references/a11y-gate.md`,
`references/visual-regression.md`, `references/bundle-diet.md`.

## Phase 4 — Verdict and fix loop

```bash
python3 scripts/score_report.py budget.json a11y.json bundle.json visual.json \
  --before before-budget.json before-a11y.json --markdown-out proof.md
```

Weights: performance 35, accessibility 30, bundle 20, visual 15; formula
printed in the report. Any failed gate = overall fail, whatever the
grade. Fix by finding class, then re-measure — never edit the budget to
pass without the user agreeing the budget was wrong:
- LCP: hero image/font discipline, preload, server/TTFB, render-blocking.
- INP/TBT: long tasks, hydration cost, event-handler work, third parties.
- CLS: reserved space for images/ads/embeds, font-display, no late inserts.
- Bundle: code-split routes, dynamic-import heavy deps, tree-shake,
  check duplicate/stale chunks the audit names.
- A11y: labels, alt, contrast, heading order, landmarks, target size.
- Visual: inspect the changed bbox/quadrants; intended → human approves
  new baseline; unintended → it's a bug report with coordinates.

## Phase 5 — Attach the proof

The "done" message carries the proof report: grade, per-gate verdicts,
before/after deltas, and the limits line (lab vs field, static subset,
visual intent review). If a gate could not run, say so in the same
message — silence about a skipped gate is a false claim.

## CI wiring (optional)

Gate scripts exit non-zero on failure, so they drop into any pipeline.
Lighthouse CI assertions and Playwright screenshots feed them; examples in
`references/ci-wiring.md`. Note: Lighthouse itself removed budget.json in
v12 (2024) — budgets live in Lighthouse CI assertions now, or here.

## Efficiency rules

- Scripts before reading; never paste whole HTML/reports into context.
- Baseline before edit, gates after, report attached to the claim.
- Load a reference only when its gate runs.
- Every number traces to a script output or a named source with a date.

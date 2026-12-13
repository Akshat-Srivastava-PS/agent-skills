# frontend-proof

**Deterministic proof gates before an agent claims a UI change is done:
performance budgets, accessibility, bundle size, visual regression —
measured, scored, with before/after deltas. Design skills do aesthetics;
this does proof.**

Frontend design skills top the charts on taste; workflow packs skip
frontend craft entirely. Nobody gates the agent's "done" claim. This
skill does: baseline first, four measured gates, graded A–F proof report
attached to the claim — and unmeasured gates earn zero, so skipping a
gate can never earn an A.

An [Agent Skill](https://agentskills.io) (SKILL.md) for Claude Code,
Cursor, Codex, and other Agent Skills hosts. Companions:
[agent-ready](../agent-ready) opens your product to agents;
[agent-red-team](../agent-red-team) keeps that from getting you owned;
[agent-cost](../agent-cost) keeps it from getting you billed;
[incident-commander](../incident-commander) runs the bridge when it
breaks; frontend-proof proves the UI change before it ships.

Built from 8 years of React/Next.js/TypeScript and performance work,
including L3 production support for a major e-commerce client — where
"looks fine on my machine" is how checkout breaks on a Friday.

## Install

```bash
# Claude Code (project or personal)
cp -r frontend-proof .claude/skills/        # or ~/.claude/skills/
# Codex
cp -r frontend-proof .agents/skills/        # or ~/.agents/skills/
# Cursor
cp -r frontend-proof .agents/skills/        # or .cursor/skills/
```

Then, after a UI change: "prove it" — or "check the budgets and a11y
before you call this done".

## What's inside

- **SKILL.md** — baseline → budgets → four gates → verdict/fix loop →
  proof attached to the done claim. Guardrails: never claim pass without
  measurement; lab ≠ field; static a11y is a subset; visual diffs need a
  human eyeball for intentional changes.
- **references/** — Core Web Vitals budgets (LCP ≤2.5s, INP ≤200ms,
  CLS ≤0.1; INP replaced FID Mar 2024), a11y gate scope vs WCAG 2.2 AA,
  visual-regression tolerance discipline, bundle diet playbook, CI wiring
  (Lighthouse CI / Playwright).
- **scripts/** (Python stdlib only, deterministic, CI exit codes):
  - `budget_check.py` — metrics or Lighthouse report vs budgets, baseline
    deltas, not-measured is never a pass.
  - `a11y_scan.py` — static HTML subset: alt, labels, headings, landmarks,
    names, lang, duplicate ids, tabindex, inline contrast (WCAG ratio
    math), tap targets. WCAG refs + axe-style severities.
  - `bundle_audit.py` — dist folder raw+gzip, largest chunks,
    identical/stale chunk detection, budget checks, before/after diff.
  - `visual_diff.py` — pure-Python PNG decoder + PPM; per-pixel threshold
    and diff-ratio budget, changed %, bbox, quadrants.
  - `score_report.py` — weighted A–F proof report (perf 35, a11y 30,
    bundle 20, visual 15), formula printed, before/after.
- **assets/** — budgets example config, findings schema, proof template.
- **evals/** — 13 checks: planted a11y violations, clean stays clean,
  over/under budget, Lighthouse parse, bloated vs lean bundle, visual
  identical/changed/slight/PNG, full-pass A, no-A-by-skipping.

## Worked example

Agent restyles the product card. Baseline captured first. After: LCP
2.1s→1.8s (pass), CLS 0.06→0.04 (pass), a11y 0 critical/serious (one
pre-existing moderate, unchanged), JS gzip 240KB→212KB, visual diff 0.8%
changed in the card bbox — intended, human-approved, baseline updated.
Proof report: 96/100 A, attached to the done claim. If the agent had
skipped screenshots, visual earns 0 and the grade caps at B — by design.

## Honest limitations

- Lab metrics diagnose; Core Web Vitals pass is field p75 over 28 days.
  A Lighthouse pass is not a field pass.
- Static a11y reaches a subset of WCAG 2.2 AA (axe-core itself ~16–20 of
  55 A/AA criteria). Keyboard, focus, and screen-reader checks need a
  browser and a human. Clean scan ≠ conformance.
- Visual diff measures change, not correctness; intentional changes need
  human review, and baselines must never auto-refresh to go green.
- PNG decoder: non-interlaced, 8/16-bit; interlaced PNGs need re-export
  or PPM. Gzip approximates transfer size (brotli usually smaller).
- Size-cap defaults are starting points, not standards — set budgets
  from your own pages and ratchet.

## License

MIT

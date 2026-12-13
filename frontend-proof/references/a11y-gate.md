# Accessibility gate (static subset)

Target: WCAG 2.2 AA (W3C Recommendation since 5 Oct 2023; 55 A/AA
criteria). Automated tooling reaches only part of it: Deque's coverage
data puts axe-core at ~57% of issues by volume but only ~16 of 50 WCAG 2.1
AA criteria (~20 of 55 in 2.2, one rule deep for some). W3C: evaluation
tools "can not determine accessibility, they can only assist."
WebAIM Million (Feb 2026): 95.9% of top-1M home pages had detectable
failures; low contrast alone 83.9%.

## What a11y_scan.py proves (static HTML)
- img alt presence/quality (1.1.1), input-image alt (1.1.1)
- form labels (1.3.1/3.3.2/4.1.2) — placeholder is not a label
- heading order + h1 presence (1.3.1), main landmark (1.3.1/2.4.6)
- link/button accessible names + link-text quality (2.4.4/4.1.2)
- html lang (3.1.1), document title (2.4.2), duplicate ids (4.1.2)
- positive tabindex (2.4.3)
- inline-style contrast pairs, WCAG ratio math: 4.5:1 normal text,
  3:1 large text (1.4.3) — only where both colors are statically known
- inline tap targets < 24px (2.5.8 Target Size Minimum, new in 2.2 AA)

## What it cannot prove
Keyboard operability/traps, focus visible/order in practice, contrast
from stylesheets/cascade/images, alt-text correctness, ARIA semantics in
the accessibility tree, motion, cognitive criteria. Pair with axe-core in
a real browser and manual keyboard/screen-reader passes for conformance
claims. Severity scale mirrors axe: critical/serious/moderate/minor.

## Gate policy
Fail on critical+serious (default). New violations block "done"; pre-
existing ones are reported with counts so the delta is visible — fixing
the whole backlog is a separate, explicit decision.

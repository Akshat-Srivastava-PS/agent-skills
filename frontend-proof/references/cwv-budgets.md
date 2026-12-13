# Core Web Vitals budgets

Thresholds (web.dev, verified 2026-12-12; judged at 75th percentile of
real visits, mobile and desktop separately):

| Metric | Good | Needs improvement | Poor |
|---|---:|---:|---:|
| LCP (loading) | ≤ 2.5s | 2.5–4.0s | > 4.0s |
| INP (responsiveness) | ≤ 200ms | 200–500ms | > 500ms |
| CLS (visual stability) | ≤ 0.1 | 0.1–0.25 | > 0.25 |

INP replaced FID as a Core Web Vital on 12 March 2024; FID measured only
the first interaction's input delay, INP measures full interaction latency
across the visit. Any dashboard still showing FID is stale.

## Lab vs field
- Field (CrUX / RUM, p75, 28-day window) decides CWV pass/fail.
- Lab (Lighthouse) diagnoses under controlled conditions; it has no real
  INP (TBT is the lab proxy). Budget lab metrics to catch regressions in
  CI; never present a lab pass as a field pass.
- Lab numbers vary run to run: run 3+ times, budget the median, keep
  budgets a little above today's median so the gate fails on regression.

## Default budgets in this skill
LCP ≤ 2500ms, INP ≤ 200ms, CLS ≤ 0.1, TBT ≤ 200ms, total transfer
≤ 1.6MB, JS transfer ≤ 350KB. The size caps are starting points, not
standards — set them from your own pages (home, landing, product,
checkout templates) and ratchet down.

## Fix map
- LCP: optimize/preload hero image, font-display + preload, cut
  render-blocking CSS/JS, TTFB (CDN, cache, server), avoid client-side
  rendering of the hero.
- INP/TBT: break long tasks (yield/scheduler), defer hydration, move work
  off event handlers, audit third-party scripts, virtualize long lists.
- CLS: width/height or aspect-ratio on media, reserve ad/embed slots,
  font metric overrides, never insert content above existing content.

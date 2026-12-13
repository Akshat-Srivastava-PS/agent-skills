# CI wiring (optional integrations)

Gate scripts exit non-zero on failure; wire them after build/test.

## Lighthouse CI feeding budget_check.py
Lighthouse removed budget.json in v12.0.0 (Apr 2024); budgets now live in
Lighthouse CI assertions (audit ids, maxNumericValue / minScore, warn vs
error, median aggregation) — or feed the raw report to this skill:

```bash
npx lhci collect --url=http://localhost:3000 --numberOfRuns=3
python3 scripts/budget_check.py .lighthouseci/lhr-*.json \
  --budgets budgets.json --baseline baseline-metrics.json
```

## Playwright screenshots feeding visual_diff.py
```ts
await page.goto('/');
await page.screenshot({ path: 'candidate/home.png', animations: 'disabled' });
```
```bash
python3 scripts/visual_diff.py baseline/home.png candidate/home.png \
  --max-diff-ratio 0.001
```
(Playwright's own toHaveScreenshot does this natively with pixelmatch;
visual_diff.py is the dependency-free equivalent for any PNG/PPM pair.)

## Full gate in CI
```bash
python3 scripts/a11y_scan.py dist/index.html --json-out a11y.json
python3 scripts/bundle_audit.py dist/ --baseline dist-baseline/ --json-out bundle.json
python3 scripts/score_report.py budget.json a11y.json bundle.json visual.json \
  --markdown-out proof.md   # exit 1 on fail; attach proof.md to the PR
```

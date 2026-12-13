# Visual regression

Two tolerances, same shape as Playwright/pixelmatch:
1. Per-pixel threshold — how different one pixel must be to count
   (here: max channel delta, default 24/255; Playwright threshold 0.2
   default in YIQ space). Absorbs anti-aliasing noise.
2. Diff budget — how many pixels may count as changed
   (maxDiffPixels / maxDiffPixelRatio; here --max-diff-ratio, default
   0.1%). Neither set in Playwright means zero tolerance.

## Deterministic screenshots
- Same viewport, device scale, browser, OS/fonts for baseline and
  candidate (macOS baseline vs Linux CI will diff on font rendering).
- Disable animations/transitions, hide carets, freeze clocks/random,
  mask dynamic regions (ads, timestamps, avatars) instead of raising
  tolerances globally.
- Wait for fonts and images; screenshot after network idle + stability.

## Reading a diff
visual_diff.py reports changed %, mean/max delta, changed bounding box,
and quadrant counts. A tight bbox = one component moved/changed; full-
frame low-delta = theme/font/rendering shift; one quadrant = localized
regression. Dimension mismatch fails outright — layout or viewport
changed, investigate before comparing.

## Baseline discipline
Baselines are reviewed artifacts. Updating one requires a human looking
at the diff and agreeing the change is intended. An agent must never
refresh baselines to turn a red gate green. Hosted tools (Percy,
Chromatic, Argos) add review UI; the measurement here is local and free.

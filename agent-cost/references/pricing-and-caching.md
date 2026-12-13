# Pricing and caching notes

Verified 2026-12-12. Pricing changes often — the estimator is
config-driven (`assets/pricing.example.json`); verify current provider
rates before budgeting and update the config's source/date.

## Anthropic (provider docs, verified 2026-12-12)
- Prompt caching covers the prefix in order: tools, system, messages, up
  to the cache breakpoint. Automatic (top-level `cache_control`) or up to
  4 explicit breakpoints. Default TTL 5 minutes, refreshed on hit;
  1-hour option at higher write price.
- Multipliers vs base input: 5m write 1.25x, 1h write 2x, cache hit
  0.1x on most models (0.05x on Opus 5.5 / Sonnet 5.5, 0.025x on
  Fable/Mythos 5.x per docs). Minimum cacheable prefix is model-dependent
  (512 tokens on current Sonnet/Opus/Haiku 5.5; up to 4,096 on older).
- Example verified rates: Claude Sonnet 5.5 input $2/MTok, output
  $10/MTok, 5m write $2.50, 1h write $4, hit $0.10. Sonnet 5: same base,
  hit $0.20. These are examples in the pricing config, not promises.
- Deferred tools are stripped before the cache key is computed, so tool
  search preserves the cached prefix.

## OpenAI (secondary summaries of provider docs, Dec 2026 — re-verify)
- Prefix caching with model-family-dependent hit discounts (reported
  0.1x for GPT-5 family, 0.25x GPT-4.1/o-series, 0.5x GPT-4o family;
  newer generations add cache-write charges). Minimum prefix ~1,024
  tokens. Treat exact multipliers as config, not constants.

## Economics that hold across providers
- A large stable catalog is exactly what caching is good at — but cache
  hits still cost money and context. Deferral removes tokens from
  context; caching only discounts them. Do both when available.
- Break-even: with a 1.25x write and 0.1x hit, one hit already beats
  two uncached reads. Short TTLs punish bursty/low-traffic agents:
  model your real hit rate, not 100%.
- Cache-hostile patterns: timestamps/random IDs early in the prompt,
  per-user context before shared instructions, tool list churn,
  unstable JSON key order from generators.

## Estimator model (scripts/estimate_session.py)
Fixed prefix written once, read at hit rate on later turns; history and
tool results billed uncached (conservative). Sensitivity tables by turns
and hit rate are mandatory output — a single-point dollar figure without
them is false precision.

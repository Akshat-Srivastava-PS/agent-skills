#!/usr/bin/env python3
"""Estimate agent session cost with/without prompt caching (stdlib only).

Model: every turn resends the fixed prefix (tool catalog + system prompt)
plus growing history. Turn t input = fixed + user + (t-1)*(user +
tool-result + output). With caching, the fixed prefix is written once at
the cache-write rate, then read at the cache-hit rate on the configured
share of later turns (misses pay base input). History/user/tool-result
tokens are billed uncached in this deliberately simple model; providers
that cache growing history will do better. Pricing is config-driven:
verify current provider pricing before budgeting.
"""
import argparse, json, sys


def load_pricing(path, model):
    data = json.load(open(path))
    models = data.get("models", data)
    if model not in models:
        raise ValueError(f"model {model!r} not in pricing config "
                         f"(have: {', '.join(sorted(models))})")
    p = models[model]
    return {
        "input": float(p["input_per_mtok"]),
        "output": float(p["output_per_mtok"]),
        "cache_write": float(p.get("cache_write_per_mtok", p["input_per_mtok"])),
        "cache_hit": float(p.get("cache_hit_per_mtok", p["input_per_mtok"])),
        "source": data.get("source", "user-supplied"),
        "as_of": data.get("as_of", "unspecified"),
    }


def session_cost(fixed, system_extra, turns, user, result, output, price,
                 cache_hit_rate):
    prefix = fixed + system_extra
    uncached_input = 0
    for t in range(1, turns + 1):
        uncached_input += prefix + user + (t - 1) * (user + result + output)
    out_tokens = turns * output
    no_cache = (uncached_input * price["input"] +
                out_tokens * price["output"]) / 1e6
    if turns == 0 or prefix == 0:
        return no_cache, no_cache, uncached_input, out_tokens
    dynamic = uncached_input - turns * prefix
    cached = (prefix * price["cache_write"] +
              (turns - 1) * prefix * (
                  cache_hit_rate * price["cache_hit"] +
                  (1 - cache_hit_rate) * price["input"]) +
              dynamic * price["input"] +
              out_tokens * price["output"]) / 1e6
    return no_cache, cached, uncached_input, out_tokens


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--catalog-tokens", type=int, required=True)
    ap.add_argument("--system-tokens", type=int, default=0)
    ap.add_argument("--turns", type=int, default=20)
    ap.add_argument("--user-tokens", type=int, default=200)
    ap.add_argument("--tool-result-tokens", type=int, default=1000)
    ap.add_argument("--output-tokens", type=int, default=500)
    ap.add_argument("--sessions-per-day", type=float, default=100)
    ap.add_argument("--cache-hit-rate", type=float, default=0.9)
    ap.add_argument("--pricing", required=True)
    ap.add_argument("--model", required=True)
    ap.add_argument("--format", choices=("text", "json"), default="text")
    a = ap.parse_args()
    if not 0 <= a.cache_hit_rate <= 1:
        print("error: --cache-hit-rate must be 0..1", file=sys.stderr); return 2
    try:
        price = load_pricing(a.pricing, a.model)
    except Exception as e:
        print(f"error: {e}", file=sys.stderr); return 2

    def row(turns, hit):
        nc, c, inp, out = session_cost(
            a.catalog_tokens, a.system_tokens, turns, a.user_tokens,
            a.tool_result_tokens, a.output_tokens, price, hit)
        return {"turns": turns, "cache_hit_rate": hit,
                "input_tokens": inp, "output_tokens": out,
                "session_no_cache_usd": round(nc, 6),
                "session_cached_usd": round(c, 6),
                "day_cached_usd": round(c * a.sessions_per_day, 4),
                "month_cached_usd": round(c * a.sessions_per_day * 30, 2),
                "cache_saving_pct": round(100 * (1 - c / nc), 1) if nc else 0}

    main_row = row(a.turns, a.cache_hit_rate)
    sensitivity = [row(t, a.cache_hit_rate) for t in (1, 5, 10, 25, 50)]
    hit_sensitivity = [row(a.turns, h) for h in (0.0, 0.5, 0.9, 1.0)]
    result = {"model": a.model, "pricing_source": price["source"],
              "pricing_as_of": price["as_of"],
              "fixed_prefix_tokens": a.catalog_tokens + a.system_tokens,
              "estimate": main_row, "sensitivity_by_turns": sensitivity,
              "sensitivity_by_cache_hit_rate": hit_sensitivity,
              "note": "Estimate. Token counts and pricing must be verified "
                      "against the provider before budgeting."}
    if a.format == "json":
        print(json.dumps(result, indent=2)); return 0
    print(f"Model: {a.model} (pricing: {price['source']}, as of {price['as_of']})")
    print(f"Fixed prefix: {result['fixed_prefix_tokens']:,} tokens "
          f"(catalog {a.catalog_tokens:,} + system {a.system_tokens:,})")
    print(f"Session ({a.turns} turns): no cache "
          f"${main_row['session_no_cache_usd']:.4f} · cached "
          f"${main_row['session_cached_usd']:.4f} "
          f"({main_row['cache_saving_pct']}% saving at "
          f"{a.cache_hit_rate:.0%} hit rate)")
    print(f"At {a.sessions_per_day:g} sessions/day: "
          f"${main_row['day_cached_usd']:.2f}/day · "
          f"${main_row['month_cached_usd']:.2f}/month (cached)")
    print("\nSensitivity by turns (cached $/session):")
    for r in sensitivity:
        print(f"  {r['turns']:>3} turns: ${r['session_cached_usd']:.4f} "
              f"(no cache ${r['session_no_cache_usd']:.4f})")
    print("\nSensitivity by cache hit rate (cached $/session):")
    for r in hit_sensitivity:
        print(f"  {r['cache_hit_rate']:.0%}: ${r['session_cached_usd']:.4f}")
    print("\nEstimate only — verify token counts and current pricing.")
    return 0


if __name__ == "__main__":
    sys.exit(main())

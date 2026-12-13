#!/usr/bin/env python3
"""Digest log files into error signatures with rate change vs a baseline.

Parses JSON-lines logs ({ts/time/timestamp, level, message/msg/error}) and
plain-text logs (ISO timestamp + level keyword). Normalizes messages into
signatures (numbers, UUIDs, hex, quoted strings collapsed), counts errors
per signature with first/last seen, and compares error rate before/after
--baseline-until (default: midpoint of the log's time span). Top new
signatures (first seen after baseline) are flagged — first-seen beats
volume. Secret-shaped strings are redacted before output. Stdlib only.
"""
import argparse, json, re, sys
from collections import Counter, defaultdict
from datetime import datetime, timezone

SECRET_PATTERNS = [
    (re.compile(r"(?i)\b(authorization)\b\s*[:=]\s*(?:Bearer\s+)?\S+"), r"\1=[REDACTED]"),
    (re.compile(r"(?i)\b(api[_-]?key|secret|password|passwd|token)\b\s*[:=]\s*\S+"), r"\1=[REDACTED]"),
    (re.compile(r"(?i)\bBearer\s+[A-Za-z0-9._\-]{16,}"), "Bearer [REDACTED]"),
    (re.compile(r"\bsk-[A-Za-z0-9_\-]{16,}\b"), "[REDACTED]"),
    (re.compile(r"\bAKIA[0-9A-Z]{16}\b"), "[REDACTED]"),
    (re.compile(r"\bghp_[A-Za-z0-9]{20,}\b"), "[REDACTED]"),
]
ISO_RE = re.compile(
    r"(\d{4}-\d{2}-\d{2}[T ]\d{2}:\d{2}:\d{2}(?:\.\d+)?(?:Z|[+-]\d{2}:?\d{2})?)")
LEVEL_RE = re.compile(r"\b(FATAL|CRITICAL|ERROR|ERR|WARN|WARNING|INFO|DEBUG)\b", re.I)
ERROR_LEVELS = {"fatal", "critical", "error", "err"}

def redact(text):
    for pat, repl in SECRET_PATTERNS:
        text = pat.sub(repl, text)
    return text

def parse_ts(value):
    if isinstance(value, (int, float)):
        return datetime.fromtimestamp(value, tz=timezone.utc)
    m = ISO_RE.search(str(value))
    if not m:
        return None
    raw = m.group(1).replace(" ", "T")
    try:
        dt = datetime.fromisoformat(raw.replace("Z", "+00:00"))
    except ValueError:
        return None
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)

def signature(msg):
    s = redact(msg)
    s = re.sub(r"\b[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}\b", "<uuid>", s, flags=re.I)
    s = re.sub(r"(?i)\b([a-z_]*_?id\s*=\s*)\S+", r"\1<id>", s)
    s = re.sub(r"\b(?=[A-Za-z0-9_\-]*\d)[A-Za-z0-9_\-]{16,}\b", "<token>", s)
    s = re.sub(r"\b0x[0-9a-f]+\b", "<hex>", s, flags=re.I)
    # Collapse numbers, but keep HTTP status codes (100-599): "429 rate
    # limit" and "503 upstream" are different incidents.
    s = re.sub(r"\b\d+(?:\.\d+)?\b",
               lambda m: m.group(0) if re.fullmatch(r"[1-5]\d\d", m.group(0)) else "<n>", s)
    s = re.sub(r"'[^']*'", "'<s>'", s)
    s = re.sub(r'"[^"]*"', '"<s>"', s)
    s = re.sub(r"\s+", " ", s).strip()
    return s[:200]

def parse_lines(path):
    records = []
    with open(path, encoding="utf-8", errors="replace") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            if line.startswith("{"):
                try:
                    obj = json.loads(line)
                except json.JSONDecodeError:
                    obj = None
                if isinstance(obj, dict):
                    ts = parse_ts(obj.get("ts", obj.get("time", obj.get("timestamp", ""))))
                    level = str(obj.get("level", obj.get("severity", ""))).lower()
                    msg = str(obj.get("message", obj.get("msg", obj.get("error", ""))))
                    if not level:
                        level = "error" if obj.get("error") else "info"
                    records.append((ts, level, msg))
                    continue
            ts = parse_ts(line)
            m = LEVEL_RE.search(line)
            level = m.group(1).lower() if m else "info"
            msg = ISO_RE.sub("", line, count=1)
            msg = LEVEL_RE.sub("", msg, count=1).strip(" -|[]")
            records.append((ts, level, msg))
    return records

def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("inputs", nargs="+", help="log files (JSON lines or plain text)")
    ap.add_argument("--baseline-until", help="ISO timestamp splitting baseline vs incident window")
    ap.add_argument("--top", type=int, default=10)
    ap.add_argument("--format", choices=["markdown", "json"], default="markdown")
    args = ap.parse_args()

    records = []
    for path in args.inputs:
        records.extend(parse_lines(path))
    timed = [r for r in records if r[0] is not None]
    errors = [r for r in records if r[1] in ERROR_LEVELS]
    timed_errors = [r for r in errors if r[0] is not None]

    if args.baseline_until:
        split = parse_ts(args.baseline_until)
    elif timed:
        lo, hi = min(r[0] for r in timed), max(r[0] for r in timed)
        split = lo + (hi - lo) / 2
    else:
        split = None

    sig = {}
    for ts, _level, msg in errors:
        key = signature(msg)
        entry = sig.setdefault(key, {"count": 0, "first": None, "last": None,
                                     "example": redact(msg)[:200]})
        entry["count"] += 1
        if ts:
            entry["first"] = ts if entry["first"] is None else min(entry["first"], ts)
            entry["last"] = ts if entry["last"] is None else max(entry["last"], ts)

    rate = {}
    if split and timed:
        lo, hi = min(r[0] for r in timed), max(r[0] for r in timed)
        base_min = max((split - lo).total_seconds() / 60, 0.01)
        inc_min = max((hi - split).total_seconds() / 60, 0.01)
        base_err = sum(1 for ts, _, _ in timed_errors if ts < split)
        inc_err = sum(1 for ts, _, _ in timed_errors if ts >= split)
        rate = {"split_utc": split.strftime("%Y-%m-%dT%H:%M:%SZ"),
                "baseline_errors": base_err, "incident_errors": inc_err,
                "baseline_per_min": round(base_err / base_min, 3),
                "incident_per_min": round(inc_err / inc_min, 3)}
        rate["ratio"] = (round(rate["incident_per_min"] / rate["baseline_per_min"], 2)
                         if rate["baseline_per_min"] > 0 else None)

    ranked = sorted(sig.items(), key=lambda kv: -kv[1]["count"])[:args.top]
    new_sigs = []
    if split:
        new_sigs = [k for k, v in sig.items()
                    if v["first"] and v["first"] >= split]
        new_sigs.sort(key=lambda k: -sig[k]["count"])

    def fmt(v):
        return {"signature": v[0], "count": v[1]["count"],
                "first_seen": v[1]["first"].strftime("%Y-%m-%dT%H:%M:%SZ") if v[1]["first"] else None,
                "last_seen": v[1]["last"].strftime("%Y-%m-%dT%H:%M:%SZ") if v[1]["last"] else None,
                "example": v[1]["example"]}

    result = {"total_lines": len(records), "error_count": len(errors),
              "distinct_signatures": len(sig), "rate": rate,
              "top_signatures": [fmt(v) for v in ranked],
              "new_signatures_after_baseline": new_sigs[:args.top]}
    if args.format == "json":
        print(json.dumps(result, indent=2))
        return 0
    print("# Error digest\n")
    print(f"{len(records)} lines, {len(errors)} errors, "
          f"{len(sig)} distinct signatures.")
    if rate:
        ratio = f" ({rate['ratio']}x baseline)" if rate["ratio"] else ""
        print(f"Baseline until {rate['split_utc']}: "
              f"{rate['baseline_per_min']}/min → incident window "
              f"{rate['incident_per_min']}/min{ratio}.")
    if not errors:
        print("\nNo errors found in the provided logs. Calm is a valid "
              "result — check coverage (which instances, what window) "
              "before declaring no incident.")
        return 0
    print("\n| Count | First seen (UTC) | Signature |")
    print("|---|---|---|")
    for item in result["top_signatures"]:
        print(f"| {item['count']} | {item['first_seen'] or '?'} | {item['signature']} |")
    if new_sigs:
        print("\n**New signatures after baseline** (first-seen beats volume):")
        for k in new_sigs[:args.top]:
            print(f"- `{k}` ×{sig[k]['count']}")
    return 0

if __name__ == "__main__":
    sys.exit(main())

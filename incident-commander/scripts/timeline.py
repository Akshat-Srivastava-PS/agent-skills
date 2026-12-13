#!/usr/bin/env python3
"""Merge timestamped events from multiple sources into one timeline.

Inputs: JSONL/JSON event files ({ts|time|timestamp, source, event|message})
and/or log files whose lines start with an ISO-8601 timestamp. All times are
normalized to UTC; naive timestamps are assumed UTC and labeled as such.
Output: markdown table (default) or JSON, with gap and cluster detection.
Secret-shaped strings are redacted. Stdlib only, read-only.
"""
import argparse, json, re, sys
from datetime import datetime, timezone

SECRET_PATTERNS = [
    (re.compile(r"(?i)\b(authorization)\b\s*[:=]\s*(?:Bearer\s+)?\S+"), r"\1=[REDACTED]"),
    (re.compile(r"(?i)\b(api[_-]?key|secret|password|passwd|token)\b\s*[:=]\s*\S+"), r"\1=[REDACTED]"),
    (re.compile(r"(?i)\bBearer\s+[A-Za-z0-9._\-]{16,}"), "Bearer [REDACTED]"),
    (re.compile(r"\bsk-[A-Za-z0-9_\-]{16,}\b"), "[REDACTED]"),
    (re.compile(r"\bAKIA[0-9A-Z]{16}\b"), "[REDACTED]"),
    (re.compile(r"\bghp_[A-Za-z0-9]{20,}\b"), "[REDACTED]"),
]

def redact(text):
    for pat, repl in SECRET_PATTERNS:
        text = pat.sub(repl, text)
    return text

ISO_RE = re.compile(
    r"(\d{4}-\d{2}-\d{2}[T ]\d{2}:\d{2}:\d{2}(?:\.\d+)?(?:Z|[+-]\d{2}:?\d{2})?)")

def parse_ts(value):
    """Return (aware datetime UTC, assumed_utc flag) or (None, False)."""
    if isinstance(value, (int, float)):
        return datetime.fromtimestamp(value, tz=timezone.utc), False
    s = str(value).strip()
    m = ISO_RE.search(s)
    if not m:
        return None, False
    raw = m.group(1).replace(" ", "T")
    assumed = not (raw.endswith("Z") or re.search(r"[+-]\d{2}:?\d{2}$", raw))
    try:
        dt = datetime.fromisoformat(raw.replace("Z", "+00:00"))
    except ValueError:
        return None, False
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc), assumed

def load_events(path):
    events, skipped = [], 0
    with open(path, encoding="utf-8", errors="replace") as f:
        text = f.read()
    stripped = text.strip()
    records = None
    if stripped.startswith("["):
        try:
            records = json.loads(stripped)
        except json.JSONDecodeError:
            records = None
    if records is None:
        records = []
        for line in text.splitlines():
            line = line.strip()
            if not line:
                continue
            if line.startswith("{"):
                try:
                    records.append(json.loads(line))
                    continue
                except json.JSONDecodeError:
                    pass
            records.append({"_raw": line})
    for rec in records:
        if not isinstance(rec, dict):
            skipped += 1
            continue
        if "_raw" in rec:
            dt, assumed = parse_ts(rec["_raw"])
            if dt is None:
                skipped += 1
                continue
            msg = ISO_RE.sub("", rec["_raw"], count=1).strip(" -|")
            events.append({"ts": dt, "source": path, "event": msg or rec["_raw"],
                           "assumed_utc": assumed})
            continue
        ts_val = rec.get("ts", rec.get("time", rec.get("timestamp", rec.get("created_at"))))
        dt, assumed = parse_ts(ts_val) if ts_val is not None else (None, False)
        if dt is None:
            skipped += 1
            continue
        msg = rec.get("event", rec.get("message", rec.get("title", "")))
        events.append({"ts": dt, "source": rec.get("source", path),
                       "event": str(msg), "assumed_utc": assumed})
    return events, skipped

def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("inputs", nargs="+", help="JSON/JSONL event files or log files")
    ap.add_argument("--format", choices=["markdown", "json"], default="markdown")
    ap.add_argument("--gap-minutes", type=float, default=30,
                    help="flag silent gaps longer than this (default 30)")
    ap.add_argument("--cluster-minutes", type=float, default=5,
                    help="cluster window for burst detection (default 5)")
    args = ap.parse_args()

    events, skipped = [], 0
    for path in args.inputs:
        ev, sk = load_events(path)
        events.extend(ev)
        skipped += sk
    events.sort(key=lambda e: e["ts"])
    for e in events:
        e["event"] = redact(e["event"])[:300]

    gaps, clusters = [], []
    for prev, cur in zip(events, events[1:]):
        delta_min = (cur["ts"] - prev["ts"]).total_seconds() / 60
        if delta_min > args.gap_minutes:
            gaps.append({"from": prev["ts"].isoformat(), "to": cur["ts"].isoformat(),
                         "minutes": round(delta_min, 1)})
    i = 0
    while i < len(events):
        j = i
        while (j + 1 < len(events) and
               (events[j + 1]["ts"] - events[i]["ts"]).total_seconds()
               <= args.cluster_minutes * 60):
            j += 1
        if j - i + 1 >= 3:
            clusters.append({"start": events[i]["ts"].isoformat(),
                             "end": events[j]["ts"].isoformat(),
                             "count": j - i + 1})
            i = j + 1
        else:
            i += 1

    out_events = [{"ts_utc": e["ts"].strftime("%Y-%m-%dT%H:%M:%SZ"),
                   "source": e["source"], "event": e["event"],
                   "assumed_utc": e["assumed_utc"]} for e in events]
    if args.format == "json":
        print(json.dumps({"events": out_events, "gaps": gaps,
                          "clusters": clusters, "skipped_lines": skipped},
                         indent=2))
        return 0
    print("# Incident timeline (UTC)\n")
    if not events:
        print("_No timestamped events found._")
    else:
        print("| Time (UTC) | Source | Event |")
        print("|---|---|---|")
        for e in out_events:
            note = " *(tz assumed UTC)*" if e["assumed_utc"] else ""
            print(f"| {e['ts_utc']} | {e['source']} | {e['event']}{note} |")
        span = (events[-1]["ts"] - events[0]["ts"]).total_seconds() / 60
        print(f"\n{len(events)} events over {span:.0f} min; "
              f"{skipped} unparseable lines skipped.")
        for g in gaps:
            print(f"- Gap: {g['minutes']} min silence {g['from']} → {g['to']}")
        for c in clusters:
            print(f"- Cluster: {c['count']} events {c['start']} → {c['end']}")
    return 0

if __name__ == "__main__":
    sys.exit(main())

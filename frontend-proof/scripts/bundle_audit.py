#!/usr/bin/env python3
"""Audit a build/dist folder: sizes (raw + gzip), largest chunks, budgets,
before/after diff. Works on Next.js .next/static, Vite dist, webpack output,
or any folder. Gzip size approximates transfer size (brotli is usually
smaller; labeled as gzip). Duplicate-ish detection: same basename stem with
different content hashes, and identical-content files.
Exit 1 if a budget fails. Stdlib only.
"""
import argparse, hashlib, json, os, re, sys, zlib

DEFAULT_BUDGETS = {"total_gzip_bytes": 600000, "js_gzip_bytes": 350000,
                   "css_gzip_bytes": 100000, "largest_file_gzip_bytes": 250000}
SKIP_DIRS = {"node_modules", ".git", "__pycache__"}
HASH_RE = re.compile(r"[-._][0-9a-f]{8,}(?=\.|$)", re.I)


def gzip_len(data):
    return len(zlib.compress(data, 9)) + 18  # approx gzip framing


def audit(root):
    files = []
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = [d for d in dirnames if d not in SKIP_DIRS]
        for name in filenames:
            path = os.path.join(dirpath, name)
            try:
                data = open(path, "rb").read()
            except OSError:
                continue
            rel = os.path.relpath(path, root)
            ext = os.path.splitext(name)[1].lower()
            files.append({"path": rel, "bytes": len(data),
                          "gzip_bytes": gzip_len(data), "ext": ext,
                          "sha1": hashlib.sha1(data).hexdigest()[:12]})
    files.sort(key=lambda f: -f["gzip_bytes"])
    def total(pred, key="gzip_bytes"):
        return sum(f[key] for f in files if pred(f))
    summary = {
        "file_count": len(files),
        "total_bytes": total(lambda f: True, "bytes"),
        "total_gzip_bytes": total(lambda f: True),
        "js_gzip_bytes": total(lambda f: f["ext"] in (".js", ".mjs", ".cjs")),
        "css_gzip_bytes": total(lambda f: f["ext"] == ".css"),
        "image_bytes": total(lambda f: f["ext"] in (".png", ".jpg", ".jpeg", ".webp", ".avif", ".gif", ".svg"), "bytes"),
        "largest_file_gzip_bytes": files[0]["gzip_bytes"] if files else 0,
    }
    # duplicate-ish: identical content under different paths
    by_hash = {}
    for f in files:
        if f["bytes"] > 1024:
            by_hash.setdefault(f["sha1"], []).append(f["path"])
    identical = [v for v in by_hash.values() if len(v) > 1]
    # same stem, different hash suffix (stale chunks shipped together)
    by_stem = {}
    for f in files:
        stem = HASH_RE.sub("", os.path.basename(f["path"]))
        by_stem.setdefault(stem, []).append(f["path"])
    stale = {k: v for k, v in by_stem.items()
             if len(v) > 1 and any(HASH_RE.search(os.path.basename(p)) for p in v)}
    return {"root": root, "summary": summary, "largest": files[:15],
            "identical_content_groups": identical,
            "same_stem_groups": stale, "files": files}


def diff(before, after):
    b = {f["path"]: f for f in before["files"]}
    a = {f["path"]: f for f in after["files"]}
    rows = []
    for path in sorted(set(b) | set(a)):
        bg = b.get(path, {}).get("gzip_bytes", 0)
        ag = a.get(path, {}).get("gzip_bytes", 0)
        if bg != ag:
            rows.append({"path": path, "before_gzip": bg, "after_gzip": ag,
                         "delta_gzip": ag - bg})
    rows.sort(key=lambda r: -abs(r["delta_gzip"]))
    return {"total_delta_gzip": after["summary"]["total_gzip_bytes"] - before["summary"]["total_gzip_bytes"],
            "js_delta_gzip": after["summary"]["js_gzip_bytes"] - before["summary"]["js_gzip_bytes"],
            "changed_files": rows[:25]}


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("folder")
    p.add_argument("--baseline", help="baseline folder for before/after diff")
    p.add_argument("--budgets", help="JSON {metric: max_bytes} overriding defaults")
    p.add_argument("--no-budgets", action="store_true")
    p.add_argument("--json-out")
    args = p.parse_args(argv)
    if not os.path.isdir(args.folder):
        print(f"error: not a directory: {args.folder}", file=sys.stderr)
        return 2
    report = audit(args.folder)
    budgets = dict(DEFAULT_BUDGETS)
    if args.budgets:
        budgets.update(json.load(open(args.budgets)))
    checks = []
    if not args.no_budgets:
        for metric, cap in budgets.items():
            value = report["summary"].get(metric)
            if value is not None:
                checks.append({"metric": metric, "value": value, "max": cap,
                               "status": "pass" if value <= cap else "fail"})
    report["budget_checks"] = checks
    report["gate"] = "bundle"
    report["verdict"] = "fail" if any(c["status"] == "fail" for c in checks) else "pass"
    if args.baseline:
        report["diff_vs_baseline"] = diff(audit(args.baseline), report)
    slim = {k: v for k, v in report.items() if k != "files"}
    out = json.dumps(slim, indent=2)
    if args.json_out:
        open(args.json_out, "w").write(json.dumps(report, indent=2) + "\n")
    print(out)
    return 1 if report["verdict"] == "fail" else 0


if __name__ == "__main__":
    sys.exit(main())

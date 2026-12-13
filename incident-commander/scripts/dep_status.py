#!/usr/bin/env python3
"""Check dependency status: AgentPulse, Statuspage pages, or plain URLs.

Optional live signal for triage — the skill works fully without it.
Sources:
  --agentpulse slug [slug...]   GET {base}/v1/status/<slug> (public reads
                                 are uncounted; default base is AgentPulse)
  --statuspage URL [URL...]     GET <URL>/api/v2/summary.json (Atlassian
                                 Statuspage format: status.indicator
                                 none|minor|major|critical|maintenance,
                                 components with operational|
                                 degraded_performance|partial_outage|
                                 major_outage|under_maintenance)
  --url name=URL [...]          plain HTTP reachability/status code
Polite: one request per target, 10s timeout, identifying User-Agent.
Failures report status "unknown" with the error — never guessed green.
Exit 0 unless --strict and any target is degraded/down/unknown.
Stdlib only.
"""
import argparse, json, sys, urllib.request, urllib.error

UA = "incident-commander-skill/1.0 (+https://github.com/Akshat-Srivastava-PS/agent-skills)"
DEFAULT_BASE = "https://agentpulse-43di.onrender.com"

def fetch(url, timeout=10):
    req = urllib.request.Request(url, headers={"User-Agent": UA,
                                               "Accept": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.status, resp.read().decode("utf-8", "replace")

def check_agentpulse(base, slug):
    url = f"{base.rstrip('/')}/v1/status/{slug}"
    try:
        code, body = fetch(url)
        data = json.loads(body)
        status = (data.get("current_status") or data.get("status")
                  or data.get("state") or "unknown")
        return {"target": slug, "source": "agentpulse", "url": url,
                "http": code, "status": str(status).lower(),
                "detail": data.get("agent_hint") or data.get("description") or ""}
    except Exception as e:  # noqa: BLE001 - report, never guess
        return {"target": slug, "source": "agentpulse", "url": url,
                "status": "unknown", "error": f"{type(e).__name__}: {e}"}

def check_statuspage(page):
    url = page.rstrip("/") + "/api/v2/summary.json"
    try:
        code, body = fetch(url)
        data = json.loads(body)
        indicator = (data.get("status") or {}).get("indicator", "unknown")
        broken = [{"name": c.get("name"), "status": c.get("status")}
                  for c in data.get("components", [])
                  if not c.get("group") and c.get("status") != "operational"]
        incidents = [{"name": i.get("name"), "status": i.get("status"),
                      "impact": i.get("impact")}
                     for i in data.get("incidents", [])]
        mapped = {"none": "operational", "minor": "degraded",
                  "major": "partial_outage", "critical": "major_outage",
                  "maintenance": "under_maintenance"}.get(indicator, "unknown")
        return {"target": page, "source": "statuspage", "url": url,
                "http": code, "status": mapped, "indicator": indicator,
                "non_operational_components": broken,
                "active_incidents": incidents}
    except Exception as e:  # noqa: BLE001
        return {"target": page, "source": "statuspage", "url": url,
                "status": "unknown", "error": f"{type(e).__name__}: {e}"}

def check_url(spec):
    name, _, url = spec.partition("=")
    if not url:
        name, url = spec, spec
    try:
        code, _ = fetch(url)
        status = "operational" if code < 400 else "degraded" if code < 500 else "major_outage"
        return {"target": name, "source": "url", "url": url,
                "http": code, "status": status}
    except urllib.error.HTTPError as e:
        status = "degraded" if e.code < 500 else "major_outage"
        return {"target": name, "source": "url", "url": url,
                "http": e.code, "status": status}
    except Exception as e:  # noqa: BLE001
        return {"target": name, "source": "url", "url": url,
                "status": "unknown", "error": f"{type(e).__name__}: {e}"}

def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--agentpulse", nargs="*", default=[], metavar="SLUG")
    ap.add_argument("--agentpulse-base", default=DEFAULT_BASE)
    ap.add_argument("--statuspage", nargs="*", default=[], metavar="URL")
    ap.add_argument("--url", nargs="*", default=[], metavar="NAME=URL")
    ap.add_argument("--format", choices=["markdown", "json"], default="markdown")
    ap.add_argument("--strict", action="store_true",
                    help="exit 1 if any target is not operational")
    args = ap.parse_args()

    results = [check_agentpulse(args.agentpulse_base, s) for s in args.agentpulse]
    results += [check_statuspage(u) for u in args.statuspage]
    results += [check_url(u) for u in args.url]
    if not results:
        ap.error("give at least one of --agentpulse, --statuspage, --url")

    if args.format == "json":
        print(json.dumps({"results": results}, indent=2))
    else:
        print("# Dependency status\n")
        print("| Target | Source | Status | Detail |")
        print("|---|---|---|---|")
        for r in results:
            detail = r.get("detail") or r.get("error") or ""
            if r.get("non_operational_components"):
                detail = "; ".join(f"{c['name']}: {c['status']}"
                                   for c in r["non_operational_components"])
            print(f"| {r['target']} | {r['source']} | {r['status']} | {detail} |")
        print("\nA green status page does not clear a dependency — check "
              "the components you actually use, and probe the exact "
              "endpoint you call.")
    if args.strict and any(r["status"] != "operational" for r in results):
        return 1
    return 0

if __name__ == "__main__":
    sys.exit(main())

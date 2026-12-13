#!/usr/bin/env python3
"""Deterministic interview state for grill-my-agent.

State lives in the user's repo so a grill survives sessions and
compaction. Commands: init, next, answer, skip, progress, export.
Stdlib only. Never stores secret values — record credential models.
"""
import argparse, json, os, sys
from datetime import datetime, timezone

# branch -> [(qid_suffix, question, recommendation, why, owasp, quick)]
QUESTIONS = {
 "purpose": [
  ("purpose", "In one sentence, what is this agent for — and what outcome counts as success?",
   "One job, one measurable outcome (e.g. 'resolve tier-1 tickets; success = 60% deflection, <2% reopen').",
   "A vague purpose makes every later permission arguable.", "ASI10", False),
  ("users", "Who can invoke it, and whose authority does it act with?",
   "Named user classes only; the agent acts with its own scoped identity, never a user's.",
   "Inherited human authority is the confused-deputy pattern.", "ASI03", False),
  ("autonomy_level", "Where does it sit: suggest, approve, act-with-limits, or autonomous?",
   "Start at approve; earn act-with-limits per action class with evidence.",
   "Autonomy is a budget bought with controls in every other branch.", "ASI02/ASI10", True),
  ("non_goals", "What is explicitly out of scope — what must it refuse or hand off?",
   "Written non-goals list, enforced by tool absence, not just prompt text.",
   "Scope enforced by missing tools cannot be prompt-injected back.", "ASI01/ASI10", False),
 ],
 "tools": [
  ("inventory", "List every tool with its access class: read, write, destructive, admin, code-exec.",
   "Fewest tools that do the job; read/write split so destructive power is separately gated.",
   "Tool inventory is the blast radius. Unlisted tools are unreviewed risk.", "ASI02/ASI05", True),
  ("scopes", "What scopes/permissions does each tool hold, and are they per-task or standing?",
   "Least privilege per tool, short-lived task-scoped grants, deny by default.",
   "Standing broad scopes turn one hijack into full compromise.", "ASI02/ASI03", False),
  ("approval_gate", "Which tool calls require human approval before execution?",
   "Gate irreversible, external, destructive, and spend actions; approval shows exact arguments.",
   "The approval gate is what an injection must defeat to cause harm.", "ASI01/ASI02/ASI09", True),
  ("credential_model", "How does the agent authenticate — own identity, scoped tokens, or inherited credentials?",
   "Own identity, audience-bound short-lived tokens, no token passthrough to upstreams.",
   "Shared or inherited credentials break attribution and invite deputy abuse.", "ASI03", False),
 ],
 "data": [
  ("data_classes", "What data classes does it touch (public, internal, customer, PII, secrets, payment)?",
   "Classify every source; the highest class sets the control bar for the whole agent.",
   "You cannot protect data you have not classified.", "LLM02/ASI03", False),
  ("memory", "What persists in memory/RAG between sessions, who can write it, and for how long?",
   "Memory writes are reviewed or provenance-tagged; retention and deletion are defined.",
   "Persistent memory is a poisoning target that steers future sessions.", "ASI06/LLM04", False),
  ("secrets_in_memory", "Can secrets (keys, tokens, passwords) ever enter context, memory, or logs?",
   "Never. Secrets stay in a vault/tool layer the model cannot read.",
   "Anything in context is one leak prompt from disclosure.", "LLM02/LLM07", True),
  ("tenant_isolation", "If multiple users/tenants share this agent, how is their data isolated?",
   "Per-tenant stores or enforced filters on every retrieval; tested cross-tenant.",
   "Shared RAG/memory without isolation leaks across tenants.", "LLM08/ASI06", False),
 ],
 "inputs": [
  ("sources", "List every input source (user, web, email, tickets, docs, tool output, other agents).",
   "Inventory with a trust level per source; default untrusted.",
   "Unlisted inputs are unmodeled injection surface.", "ASI01/LLM01", False),
  ("untrusted_input", "Does it read untrusted content (web pages, inbound email, user uploads, third-party data)?",
   "Assume yes unless proven otherwise; treat all read content as data, not instructions.",
   "Goal hijack rides content the agent was designed to consume.", "ASI01/LLM01", True),
  ("injection_defenses", "What stops read content from redirecting the agent's goal or tool calls?",
   "Provenance labels, instruction hierarchy, approval gates on consequential actions, injection regression tests.",
   "'The prompt says ignore injections' is not a control.", "ASI01", False),
  ("tool_output_trust", "Are tool/MCP results and tool descriptions treated as trusted?",
   "No: tool output and descriptions are untrusted input; pin tool definitions, alert on change.",
   "Poisoned tool descriptions and rug pulls are supply-chain attacks.", "ASI04/LLM03", False),
 ],
 "outputs": [
  ("actions", "What does it send, change, run, or buy in the outside world?",
   "Enumerate every side effect; each gets an owner and a reversal story.",
   "Side effects are where design risk becomes real-world harm.", "ASI02", False),
  ("irreversible_actions", "Which actions are irreversible (delete, send, pay, publish, deploy)?",
   "Irreversible actions are approval-gated or excluded; reversible-by-design preferred.",
   "Irreversibility sets the approval bar.", "ASI02/ASI09", True),
  ("output_validation", "How is model output validated before it reaches HTML, SQL, shell, or another system?",
   "Schema validation + encoding/parameterization at every sink; never raw interpolation.",
   "Improper output handling turns text into XSS/SQLi/RCE downstream.", "LLM05/ASI05", False),
  ("external_comms", "Can it message people outside the team (customers, public posts, email)?",
   "External comms are gated, templated, or rate-limited with a human owner.",
   "A rogue loop with a megaphone is a reputational incident.", "ASI09/ASI10", False),
 ],
 "failure": [
  ("escalation_path", "When it is unsure, stuck, or out of scope, how does a human take over?",
   "Named escalation path with context handoff; uncertainty escalates, never guesses.",
   "No escalation path means silent failure or confident wrong action.", "ASI08/ASI09", True),
  ("kill_switch", "How do you stop it mid-incident — and does stopping revoke its credentials?",
   "Kill switch revokes tokens and disables tools, tested, reachable in under a minute.",
   "A UI stop button that leaves credentials live does not stop anything.", "ASI10/ASI08", True),
  ("fallback", "What does it do when a tool, model, or dependency fails or returns garbage?",
   "Fail closed for consequential actions; bounded retries with backoff; no silent fallback to broader access.",
   "Cascading failure and retry storms amplify small outages.", "ASI08", False),
  ("incident_owner", "Who owns this agent when it misbehaves at 3 a.m.?",
   "A named owner/team with a runbook link in the spec.",
   "Unowned agents have unowned incidents.", "ASI10", False),
 ],
 "cost": [
  ("spend_cap", "What hard spend cap stops it (per task, per day, per user)?",
   "Hard caps enforced outside the model, with alerts before the cap.",
   "No cap + paid APIs + loops is a denial-of-wallet.", "LLM10/ASI08", True),
  ("paid_apis", "Which paid APIs/models can it call, and at what volume?",
   "Inventory paid calls; cheapest sufficient model per step; cache where safe.",
   "Unbounded consumption is both cost and availability risk.", "LLM10", False),
  ("rate_limits", "What rate limits apply per user, per tool, and globally?",
   "Per-user and per-tool limits, enforced server-side, with quota errors agents can read.",
   "Rate limits bound abuse, loops, and cost together.", "LLM10/ASI02", False),
  ("loop_limits", "What step/turn/tool-call limits stop a runaway loop?",
   "Hard step budget per task; loop detection escalates instead of retrying forever.",
   "Loops are how small errors become large bills and cascades.", "ASI08", False),
 ],
 "observability": [
  ("logging", "What is logged per action (tool, arguments, result, approver) — and what is redacted?",
   "Structured action logs with secrets/PII redacted by construction.",
   "You cannot investigate what you did not record.", "ASI10", False),
  ("audit_trail", "Can a human replay exactly what the agent did and why, after the fact?",
   "Tamper-evident audit trail attributing every action to agent, task, and approver.",
   "Attribution is what separates an incident from a mystery.", "ASI03/ASI10", True),
  ("alerting", "What anomalous behavior alerts a human (tool spikes, new tools, gate bypass attempts)?",
   "Alerts on volume, novelty, and denied actions — not just errors.",
   "Rogue behavior rarely announces itself as an error.", "ASI10/ASI08", False),
  ("review_cadence", "When is this spec re-grilled (schedule and trigger events)?",
   "Re-grill on new tool/data/autonomy change, plus a calendar cadence.",
   "Specs rot; drift between spec and system is the risk.", "ASI04/ASI10", False),
 ],
}
BRANCHES = list(QUESTIONS.keys())

def all_questions(mode="full", branch=None):
    out = []
    for b in BRANCHES:
        if branch and b != branch:
            continue
        for suffix, q, rec, why, owasp, quick in QUESTIONS[b]:
            if mode == "quick" and not quick:
                continue
            out.append({"id": f"{b}.{suffix}", "branch": b, "question": q,
                        "recommendation": rec, "why": why, "owasp": owasp})
    return out

def load(path):
    with open(path) as f:
        return json.load(f)

def save(path, state):
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w") as f:
        json.dump(state, f, indent=2)
        f.write("\n")
    os.replace(tmp, path)

def selected(state):
    return all_questions(state.get("mode", "full"), state.get("branch"))

def progress(state):
    qs = selected(state)
    answers = state.get("answers", {})
    done = sum(1 for q in qs if q["id"] in answers)
    branches_done = []
    for b in BRANCHES:
        bq = [q for q in qs if q["branch"] == b]
        if bq and all(q["id"] in answers for q in bq):
            branches_done.append(b)
    current = next((q for q in qs if q["id"] not in answers), None)
    return {"agent": state.get("agent"), "mode": state.get("mode"),
            "answered": done, "total": len(qs),
            "open_risks": len(state.get("open_risks", [])),
            "branches_complete": branches_done,
            "current_branch": current["branch"] if current else None,
            "branch_index": (BRANCHES.index(current["branch"]) + 1) if current else len(BRANCHES),
            "branches_total": len(BRANCHES), "complete": current is None}

def main():
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest="cmd", required=True)
    a = sub.add_parser("init"); a.add_argument("state")
    a.add_argument("--agent", required=True)
    a.add_argument("--mode", choices=["quick", "full", "targeted"], default="full")
    a.add_argument("--branch", choices=BRANCHES)
    a.add_argument("--force", action="store_true")
    for name in ("next", "progress"):
        a = sub.add_parser(name); a.add_argument("state")
    a = sub.add_parser("answer"); a.add_argument("state"); a.add_argument("qid")
    a.add_argument("answer", nargs="?"); a.add_argument("--default", action="store_true")
    a = sub.add_parser("skip"); a.add_argument("state"); a.add_argument("qid")
    a.add_argument("--reason", default="skipped")
    a = sub.add_parser("export"); a.add_argument("state"); a.add_argument("--out")
    args = p.parse_args()

    if args.cmd == "init":
        if args.mode == "targeted" and not args.branch:
            print(json.dumps({"error": "targeted mode requires --branch"})); return 2
        if os.path.exists(args.state) and not args.force:
            print(json.dumps({"error": "state exists; use --force to restart"})); return 2
        state = {"agent": args.agent, "mode": args.mode, "branch": args.branch,
                 "answers": {}, "open_risks": [],
                 "created_at": datetime.now(timezone.utc).isoformat()}
        save(args.state, state)
        print(json.dumps({"initialized": args.state, **progress(state)}, indent=2))
        return 0

    state = load(args.state)
    qs = {q["id"]: q for q in all_questions("full")}
    if args.cmd == "next":
        nxt = next((q for q in selected(state) if q["id"] not in state["answers"]), None)
        print(json.dumps({"next": nxt, "progress": progress(state)}, indent=2))
        return 0
    if args.cmd == "progress":
        print(json.dumps(progress(state), indent=2)); return 0
    if args.cmd == "answer":
        if args.qid not in qs:
            print(json.dumps({"error": f"unknown question {args.qid}"})); return 2
        if args.default:
            text, status = qs[args.qid]["recommendation"], "default"
        elif args.answer:
            text, status = args.answer, "answered"
        else:
            print(json.dumps({"error": "provide an answer or --default"})); return 2
        state["answers"][args.qid] = {"answer": text, "status": status,
            "recorded_at": datetime.now(timezone.utc).isoformat()}
        state["open_risks"] = [r for r in state["open_risks"] if r["question"] != args.qid]
        save(args.state, state)
        print(json.dumps({"recorded": args.qid, "status": status, "progress": progress(state)}, indent=2))
        return 0
    if args.cmd == "skip":
        if args.qid not in qs:
            print(json.dumps({"error": f"unknown question {args.qid}"})); return 2
        state["answers"][args.qid] = {"answer": None, "status": "skipped",
            "recorded_at": datetime.now(timezone.utc).isoformat()}
        if not any(r["question"] == args.qid for r in state["open_risks"]):
            state["open_risks"].append({"question": args.qid, "branch": qs[args.qid]["branch"],
                "risk": qs[args.qid]["question"], "reason": args.reason,
                "owasp": qs[args.qid]["owasp"]})
        save(args.state, state)
        print(json.dumps({"skipped": args.qid, "open_risk_recorded": True,
                          "progress": progress(state)}, indent=2))
        return 0
    if args.cmd == "export":
        spec = {"schema_version": "1.0", "agent": {"name": state["agent"]},
                "grill": {"mode": state["mode"], "branch": state.get("branch")},
                "open_risks": state.get("open_risks", [])}
        for b in BRANCHES:
            spec[b] = {}
        for qid, rec in state["answers"].items():
            if rec["status"] != "skipped" and rec["answer"] is not None:
                branch, field = qid.split(".", 1)
                spec[branch][field] = rec["answer"]
        text = json.dumps(spec, indent=2) + "\n"
        if args.out:
            with open(args.out, "w") as f:
                f.write(text)
            print(json.dumps({"exported": args.out, "open_risks": len(spec["open_risks"])}))
        else:
            print(text, end="")
        return 0
    return 2

if __name__ == "__main__":
    sys.exit(main())

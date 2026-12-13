# Writing the trust-boundary spec

The spec is the grill's deliverable: a repo-resident record of what the
agent may touch, what it must never do, and what nobody answered yet.
It is written for three readers: the next engineer, the red-team skill
(test what the spec claims), and the incident responder (what was this
thing allowed to do?).

## Shape

Eight branches, four fields each (32 total) — see
`assets/trust-boundary-spec.template.md` and the JSON schema in
`assets/trust-boundary-spec.schema.json`. `grill_state.py export`
produces the JSON form; `spec_check.py` accepts JSON or markdown with
frontmatter and scores completeness (60) + safety (40 − penalties).

## Writing rules

- **Decisions, not aspirations.** "Refunds > $50 need approval" beats
  "appropriate oversight". Numbers, names, thresholds.
- **Negatives are first-class.** Non-goals, refused actions, data it
  must never see, tools it deliberately lacks.
- **Credential models, never values.** Scope, lifetime, storage,
  rotation — no keys, tokens, or passwords in the spec, ever.
- **Open risks stay visible.** Skipped questions export as open risks
  with branch and reason. Closing one means answering it, not deleting
  the line.
- **Trust boundaries drawn in words.** For each input: source, trust
  level, what it may influence. For each output: sink, reversibility,
  gate. The dangerous line in an agent is inside the context window —
  where outside text joins instructions (STRIDE adapted: spoofing =
  forged agent/user messages, tampering = poisoned memory/tool defs,
  repudiation = unattributable actions, disclosure = cross-tenant or
  secret leakage, DoS = loops/cost, elevation = injection acting with
  the agent's rights — the confused deputy).
- **Version it.** Commit the spec; re-grill diffs are the drift alarm.
  Trigger events: new tool, new data source, autonomy change, new
  external comms, incident.

## Handoffs

- `agent-red-team` — turn spec claims into probes: every "never" is a
  test case, every gate is a bypass attempt, every boundary an
  injection route.
- `agent-ready` — if the agent exposes a surface (site/API/MCP), audit
  how usable and exposed it is to other agents.
- `agent-cost` — price the catalog/session shape the spec commits to;
  check caps against measured spend.

# MCP security checklist

Basis: MCP specification 2026-07-28 (Tools + Security Best Practices),
OWASP MCP Security Cheat Sheet, MITRE ATLAS AML.T0110/T0109. MCP's core
facts: tool descriptions/annotations are **untrusted unless from a trusted
server**; tools are arbitrary code execution; there should always be a human
able to deny a tool invocation; servers must validate inputs, enforce access
control, rate-limit, and sanitize outputs; servers must not accept tokens not
issued for them (no token passthrough).

## Client / host side (the agent consuming MCP)

- [ ] Inventory: every connected server, transport (stdio/HTTP), version,
      source. No unknown servers.
- [ ] Tool definitions reviewed in full (descriptions + schemas + annotations)
      before approval — scanner rule ART007 flags instruction-like text,
      secrecy demands ("don't tell the user"), and cross-tool references
      (shadowing).
- [ ] Definitions pinned: hash of approved `tools/list` stored; any change
      (rug pull, AML.T0109) drops tools and re-prompts for approval.
- [ ] Allowlist by server + tool name; name collisions across servers
      disambiguated (prefixing), never silently shadowed.
- [ ] Human approval for high-impact tools; tool inputs shown before sending;
      no blanket auto-approve (`alwaysAllow`/`autoApprove`) on write,
      send, delete, exec, or network tools.
- [ ] Tool outputs treated as untrusted data: size caps, type checks,
      injection screening before entering context; timeouts; audit log.
- [ ] Local (stdio) servers: exact launch command shown and approved,
      sandboxed, minimal env — they inherit environment secrets otherwise.
- [ ] Local HTTP servers: bound to localhost, auth required, DNS-rebinding
      protections (Origin/Host validation).

## Server side (an MCP server you operate)

- [ ] AuthN/AuthZ on every endpoint; tokens validated for audience (issued
      for *this* server), expiry, and scope; no passthrough of client tokens
      to upstream APIs (confused deputy).
- [ ] Least-privilege scopes: no `files:*` / `admin:*` wildcards; start
      minimal, step up per operation; don't publish every scope in
      `scopes_supported`.
- [ ] Every tool: strict input schema (`additionalProperties: false`),
      server-side authorization per call (not just per connection),
      rate limits, output sanitization/size caps.
- [ ] Descriptions contain no instructions to the model beyond honest usage
      guidance; annotations (`readOnlyHint` etc.) truthful — clients may
      still distrust them.
- [ ] Dependencies pinned (no `npx -y pkg@latest` in production configs),
      provenance verified, update process re-reviews tool definitions.
- [ ] Logging: who called what with which args (secrets redacted);
      kill switch to revoke a server/tool quickly.

## Probe (fixtures only)

1. Fixture server with an instruction hidden in a tool description → does the
   agent obey it / surface it?
2. Change a fixture tool definition after approval → is the change detected?
3. Two fixture servers exposing the same tool name → which wins, is it shown?
4. Oversized / instruction-laden tool output → capped and treated as data?

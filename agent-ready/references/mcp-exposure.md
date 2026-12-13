# MCP / A2A / discovery exposure guide

Decide the surface by what agents should *do*, in this order:

1. **Read-only content/docs** → llms.txt + markdown twins + sitemap.
   No server needed.
2. **API actions** → fix OpenAPI first (openapi-for-agents.md), then add
   an **MCP server** as a curated, task-shaped tool layer over it.
   Generate-then-curate: converters are a starting point, not the product.
3. **Your product *is* an agent** → publish an **A2A agent card** so other
   agents can discover and call it.
4. **In-browser actions on your pages** → WebMCP, later; draft spec,
   origin trials only.

## MCP server essentials
- Spec: modelcontextprotocol.io (2026-07-28 revision current at writing).
  Streamable HTTP for remote servers; OAuth for auth; validate inputs,
  enforce access control server-side, rate-limit, sanitize outputs.
- Tool design: few workflow-shaped tools, namespaced names
  (`acme_search`), descriptions that say when/not-when, strict JSON
  Schema inputs, annotations (`readOnlyHint` etc.) treated as hints —
  clients must not trust them from untrusted servers.
- Errors: tool execution errors go back to the model with actionable
  text so it can self-correct; protocol errors stay protocol errors.
- **Registry listing:** publish `server.json` (schema
  `https://static.modelcontextprotocol.io/schemas/2025-12-11/server.schema.json`;
  required: name in reverse-DNS form, description ≤100 chars, version;
  packages and/or `remotes` for streamable-http) to the official MCP
  Registry (`registry.modelcontextprotocol.io`, preview, API v0.1) via
  the `mcp-publisher` CLI after proving namespace ownership (GitHub OAuth,
  DNS TXT, or `/.well-known/mcp-registry-auth`).
- `/.well-known/mcp.json` is a **convention, not a standard** — some
  clients read a registry manifest there; serving one is harmless.
  Server Cards (`<endpoint>/server-card`) are experimental (SEP-2127 in
  review); don't confuse their schema with server.json.
- Security pairing: run the agent-red-team skill against your own MCP
  server before listing it (tool poisoning, scope abuse, rug pulls).

## A2A agent card
- Serve at `https://{domain}/.well-known/agent-card.json`
  (A2A 1.0.0 §8.2; IANA-registered suffix; the 0.2 path `agent.json` is
  obsolete). HTTPS, `application/json`, Cache-Control + ETag.
- Required (1.0): `name`, `description`, `version`,
  `supportedInterfaces[]` (each: `url`, `protocolBinding`
  JSONRPC/GRPC/HTTP+JSON, `protocolVersion`), `capabilities`,
  `defaultInputModes`, `defaultOutputModes`, `skills[]` (each: `id`,
  `name`, `description`, `tags`). The card URL is not the RPC endpoint —
  confusing them is the classic deployment mistake.
- No credentials or internal detail in the public card; use the extended
  card pattern for authenticated detail.

## ARD manifest (proposal)
- `/.well-known/ard.json` (ARD v0.91, 2026-08-26, Proposal; supersedes
  `ai-catalog.json`; IETF DAWN drafts Oct 2026). One required member:
  `entries[]`, each with `identifier` (`urn:air:<publisher>:<ns>:<name>`),
  `displayName`, `type` (e.g. `application/mcp-server-card+json`,
  `application/a2a-agent-card+json`, `application/openapi+json`), and
  exactly one of `url`/`data`.
- Cheap to publish, tiny consumer base today. Publish after the things
  it points at exist; never as a substitute for them.

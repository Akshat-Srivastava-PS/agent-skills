# OpenAPI for agents — checklist

Your OpenAPI description is now a prompt: the model chooses operations,
fills parameters, and recovers from errors using only what the contract
says. OpenAPI 3.1 is the floor (aligns with JSON Schema 2020-12, the
dialect MCP tool schemas default to); 3.2 adds QUERY and streaming polish.

## Contract quality (auditor checks ARD009–ARD016)
- **operationId:** stable, unique, verb-first (`createRefund`,
  `listOpenOrders`) — it becomes the tool name. MCP tool names: 1–128
  chars, letters/digits/underscore/hyphen/dot. Renaming = breaking change.
- **summary + description:** what it does, when to use it vs its neighbor,
  side effects, preconditions. Write for a new hire with no tribal
  knowledge (Anthropic's tool-writing guidance); define jargon, units,
  formats; state when *not* to use it.
- **Parameters:** description, type, `enum`/`format`/`pattern`/min/max,
  and an example for every field. Unambiguous names (`user_id`, not
  `user`). Each free-text field turned into an enum removes a class of
  malformed arguments.
- **Errors:** declare 4xx/5xx with schemas. Prefer RFC 9457
  `application/problem+json`: stable `type`, the failing field, and a
  retry signal — errors are prompts the agent uses to fix its own call.
- **Examples:** request/response examples for every operation; models
  anchor on examples more reliably than schemas.
- **Generated from code**, served at a stable URL, so it cannot drift.

## Agent-safety design
- **Idempotency:** `Idempotency-Key` on every unsafe POST/PUT/PATCH.
  Agents retry when unsure; a retry must return the original result.
- **Auth:** OAuth2 with narrow scopes, delegated user tokens, short-lived
  credentials per agent — never a shared admin key. Declare schemes in
  the spec.
- **Bound everything:** cursor pagination + `limit`, filters, response
  budgets / `response_format` (concise vs detailed), rate limits with
  headers (limit/remaining/reset) and per-agent budgets.
- **Task-shaped surface:** collapse always-sequenced calls into one
  workflow operation; keep irreversible steps separate with preview/
  confirmation. Fewer, well-described tools beat one tool per endpoint.
- **Return meaning:** high-signal fields and stable typed IDs the agent
  can pass to the next call; don't make it reconstruct IDs from names.
- **Workflows:** where call order matters, document it (Arazzo 1.1 is the
  OpenAPI Initiative's workflow spec) or encode it in descriptions.

## Reality check
A Nov 2026 sample of 127 public OpenAPI descriptions found none declaring
`application/problem+json` and almost none declaring idempotency keys —
the bar is low; clearing it is a differentiator, not table stakes.

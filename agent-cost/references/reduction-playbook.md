# Reduction playbook

Fix in this order: remove, defer, trim, merge, relocate, stabilize.
Re-measure after each step; stop when the number stops moving.

## Remove / split (Catalog)
- Disconnect servers this agent does not use in most sessions; split one
  mega-catalog into per-task catalogs/agents.
- Evidence: tool count, catalog tokens, % of window. A tool never called
  still costs its full definition every turn.

## Defer (Catalog / Cacheability)
- Where the host supports tool search / deferred loading (Anthropic
  `defer_loading: true`; equivalents in other harnesses), defer cold
  tools and keep 3–5 hot tools loaded. Deferred definitions stay out of
  the prefix and expand inline when discovered, preserving prompt cache.
- Threshold guidance (Anthropic docs, verified 2026-12-12): consider at
  10+ tools or >10k definition tokens; skip for tiny, always-used sets.
- Risk: poorly described tools may not be discovered. Descriptions become
  search indexes — keep trigger keywords even when trimming.

## Trim (Schema)
- Description = trigger + contract + critical constraints. Tutorials,
  examples, history, and edge-case essays move to references/server docs.
- Flatten nested wrapper objects; accept IDs and resolve detail
  server-side; drop repeated per-property prose.
- Large enums (>20 values) -> string + server-side validation/discovery,
  unless the enum is the safety boundary.
- Do not trim away required-parameter meaning or destructive-action
  warnings; measure task success after cutting.

## Merge (Duplication)
- Duplicate names: one canonical tool, or namespace distinct servers.
- Near-duplicates (description Jaccard >= 0.8 in the auditor): merge
  behind an operation/mode parameter, or sharpen boundaries so selection
  is unambiguous. Repeated schema fragments: simplify the shared shape;
  $ref does not save tokens if the host expands it per definition.

## Relocate (Always-loaded)
- Always-loaded files keep invariants only: safety rules, build/test
  commands, hard constraints. Task playbooks become skills/references
  loaded on demand (Agent Skills progressive disclosure: ~100 tokens
  metadata, body on activation, resources as needed).
- SKILL.md body target <5,000 tokens / <500 lines (spec guidance);
  description carries trigger conditions, not a workflow summary.

## Stabilize (Cacheability)
- Stable prefix first (tools, system, invariants), volatile content
  (timestamps, per-user data, latest message) last. Any byte change
  before the breakpoint invalidates that cache level and everything after.
- Changing the tool list mid-conversation breaks the prefix; deferred
  loading appends discovered tools inline instead.
- See pricing-and-caching.md for write/read economics and TTLs.

## Prove it
Same inputs, same estimator, before/after score + catalog/always-loaded
deltas + session estimate. Also spot-check task success: a cheaper agent
that picks the wrong tool is not cheaper.

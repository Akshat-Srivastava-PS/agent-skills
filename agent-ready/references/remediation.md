# Remediation playbook — finding → fix, in priority order

Fix adopted-standard gaps before proposal artifacts. Effort: S <1h,
M half-day, L multi-day.

| ID | Fix | Effort |
|---|---|---|
| ARD004 | robots.txt: allow OAI-SearchBot, Claude-SearchBot, PerplexityBot, ChatGPT-User, Claude-User, Perplexity-User. Keep training-bot blocks if deliberate. Check Cloudflare AI Crawl Control / managed robots.txt isn't injecting blocks you didn't choose (`curl /robots.txt` and read what's actually served). | S |
| ARD020 | HTTPS everywhere + HSTS; discovery docs require it. | S–M |
| ARD006 | Generate sitemap.xml in the build; add `Sitemap:` line to robots.txt. | S |
| ARD003 | Publish robots.txt stating AI policy explicitly (three bot classes decided separately). | S |
| ARD007 | JSON-LD: Organization + WebSite site-wide; Product/Offer, FAQPage, Article where true. Validate with schema.org validator; never mark up content that isn't on the page. | S–M |
| ARD008 | Semantic landmarks (`header/nav/main/article/footer`), accessible names on every control, labels on inputs, valid ARIA parent/child. This is also your accessibility fix — agents and screen readers read the same tree. | M |
| ARD001/002 | Generate llms.txt from inventory (`scripts/gen_llms_txt.py`), link `.md` twins, validate in CI. Broken is worse than missing (Lighthouse). | S |
| ARD010 | Add stable verb-first operationIds; treat renames as breaking. | S–M |
| ARD011/016 | Rewrite summaries/descriptions/parameter docs for a context-free reader; add enums, formats, examples. | M |
| ARD012 | Declare error responses; adopt RFC 9457 problem+json with field-level detail + retry signal. | M |
| ARD013 | Idempotency-Key on unsafe writes; store key→result ≥24h. | M |
| ARD015 | Declare OAuth2 scopes; issue narrow, delegated, short-lived agent credentials. | M–L |
| ARD014/021 | Cursor pagination + limit caps; RateLimit headers + 429 with Retry-After. | M |
| ARD009 | Publish OpenAPI 3.1 generated from code at a stable URL; link it from llms.txt and docs. | M–L |
| ARD017–019 | Publish discovery for what exists: MCP server + registry server.json; A2A agent card; ARD manifest pointing at them. | M |
| ARD024 | WebMCP: register key page actions via `document.modelContext.registerTool()` behind feature detection; join Chrome origin trial if you want Lighthouse to score it. | M, optional |

## Guardrails while opening up
- Agent-ready ≠ agent-exploitable: least-privilege scopes, server-side
  authorization on every tool/API call, confirmation for irreversible or
  costly actions, per-agent spend/rate budgets, audit logs.
- Anything an agent can read, an attacker can read: no secrets, internal
  endpoints, or other tenants' data in llms.txt, cards, or manifests.
- After fixes, run the agent-red-team skill on the new surface.

# Audit rubric — checks, standards, and honesty labels

Verified 2026-12-12. Status labels: **Adopted** = ratified/widely honored;
**Proposal** = published spec, partial consumption; **Emerging** = draft/
origin trial. Weight fixes in that order.

## Discoverability
| ID | Check | Standard | Status |
|---|---|---|---|
| ARD001/002 | /llms.txt present and valid (H1, links, ≥50 chars; blockquote summary) | llms.txt proposal v2 (2026-08-10, llmstxt.org) | Proposal. Google Search ignores it (stated 2026-06); Ahrefs log study (May 2026): 97% of files got zero requests; proven consumers are agents pointed at it (coding agents, doc MCP tools). Lighthouse fails a *broken* file, treats missing as N/A. Cheap to publish; do not promise traffic. |
| ARD003–005 | robots.txt exists; AI search/user fetchers not blocked; training-bot policy explicit | RFC 9309; vendor docs | Adopted. Three bot classes: training (GPTBot, ClaudeBot, CCBot, Google-Extended…), search (OAI-SearchBot, Claude-SearchBot, PerplexityBot), user-triggered (ChatGPT-User, Claude-User, Perplexity-User). Blocking search/user bots removes you from assistant answers; blocking training is a legitimate policy choice. Cloudflare Content-Signal: vendor-proprietary, no AI vendor documents honoring it (Nov 2026) — note it, don't rely on it. |
| ARD006 | sitemap.xml + Sitemap: line | sitemaps.org | Adopted. |

## Machine-readability
| ID | Check | Standard | Status |
|---|---|---|---|
| ARD007 | schema.org JSON-LD on key pages | schema.org | Adopted. Typed facts beat scraped prose. |
| ARD008 | Semantic landmarks; every control has an accessible name | HTML/WCAG; Lighthouse `agent-accessibility-tree` (agentic-browsing category, Lighthouse ≥13.3, experimental) | Adopted (accessibility) — browsing agents read the accessibility tree; unnamed buttons/inputs are unusable. |
| — | Markdown twins (.md per docs page), content negotiation | llms.txt v2 guidance; Mintlify convention | Proposal/convention. llms-full.txt is a docs-platform convention, not in the llms.txt spec; can be tens of MB — prefer index + twins. |

## Actionability
| ID | Check | Standard | Status |
|---|---|---|---|
| ARD009–016 | OpenAPI present + lint (see openapi-for-agents.md) | OpenAPI 3.1 (JSON Schema 2020-12) / 3.2 | Adopted. The contract agents generate tools from. |
| ARD017–019 | Discovery manifests: A2A agent card, ARD manifest, MCP manifest | A2A 1.0.0 (agent-card.json, IANA-registered well-known); ARD v0.91 Proposal (2026-08-26, /.well-known/ard.json supersedes ai-catalog.json; IETF DAWN drafts Oct 2026); MCP Registry server.json schema 2025-12-11 | A2A: published protocol. ARD: proposal, tiny publisher base (hundreds of domains, Dec 2026 counts). MCP registry: official, preview; `/.well-known/mcp.json` is convention, not spec; Server Cards experimental (SEP-2127 in review). |
| ARD024 | WebMCP tools on pages | W3C WebML CG draft (2026-10-20); `document.modelContext.registerTool()` (navigator.modelContext removed) | Emerging. Chrome/Edge origin trials; Firefox/Safari no implementation. Lighthouse audits it only when exposed. |

## Safety/Guardrails
| ID | Check | Standard |
|---|---|---|
| ARD013 | Idempotency-Key on unsafe writes | Stripe-style pattern; agents retry |
| ARD015 | Declared security schemes, narrow scopes, delegated auth | OpenAPI security; OAuth 2.0 |
| ARD020 | HTTPS everywhere | Baseline; required for well-known discovery |
| — | Confirmation/preview for irreversible actions; spend limits per agent | Agent-first design practice (explicit actions, confirmations, idempotency) |

## Reliability
| ID | Check | Standard |
|---|---|---|
| ARD014 | Pagination/bounds on list endpoints | API practice; protects context windows |
| ARD021 | Rate-limit headers | IETF RateLimit fields draft; X-RateLimit-* de facto |
| — | Status/health endpoint; dependency status & breaking-change signals (optional: AgentPulse) | Practice; AgentPulse is Akshat's oracle, optional, never required |
| — | Stable operationIds/URLs; versioning + deprecation notices agents can read | Renaming an operationId is a breaking change for agents even if HTTP is unchanged |

## Scoring
Deductions: critical 30, high 15, medium 7, low 3, info 0 (per finding,
overall and per category). Grades A ≥90, B ≥75, C ≥60, D ≥40, F <40;
open critical caps at D. Info findings (proposals not yet adopted,
deliberate policy choices) never deduct — the score must not punish
honesty about emerging standards.

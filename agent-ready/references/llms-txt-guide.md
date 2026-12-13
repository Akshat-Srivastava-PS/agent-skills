# llms.txt authoring guide

Proposal by Jeremy Howard (Answer.AI), 2024-09-03; v2 revised 2026-08-10
(llmstxt.org). Not a ratified standard. Design for agents pointed at the
file (coding agents, doc tools, RAG), not for search visibility — Google
Search states it ignores llms.txt, and log studies show most files are
never fetched. It is still cheap, and Lighthouse's agentic-browsing audit
checks its shape (missing = N/A, broken = fail).

## Format (v2, in order)
1. Optional BOM.
2. `# H1` — project/site name. **Only required element.**
3. `> Blockquote` — short summary with key facts needed to interpret the rest.
4. Optional prose/lists, **no headings** — detail, how to interpret links.
5. `## H2` sections of file lists: `- [name](url): optional notes`.
6. Final `## Optional` section — links that may be skipped when context
   is tight. Must be last.

Placement: `/llms.txt` at root, or any subpath (`/docs/llms.txt` covers
URLs under its path; most specific file wins). The spec explicitly rejects
`/.well-known/` for this file. Serve as text/plain or text/markdown, not
an HTML shell.

## Writing rules that matter
- Link clean markdown: a `.md` twin per page beats HTML the agent must
  scrape. Both `.md` URL forms are allowed in v2.
- Curate, don't dump: priority-ordered, sub-10k tokens for the index.
  Detail lives behind links, fetched on demand.
- Notes earn their place: one clause on when/why to fetch that link.
- Put machine facts in the summary: API base URL, OpenAPI location, MCP
  endpoint, auth method, rate limits — the things an agent needs first.
- `llms-full.txt` (full docs concatenated) is a Mintlify-popularized
  convention, **not** part of the spec; Anthropic's is ~50MB. Publish it
  only if ingestion pipelines ask; the index + twins pattern scales better.
- Generate from an inventory so it can't drift:
  `python3 scripts/gen_llms_txt.py inventory.json -o llms.txt`
  and validate in CI: `python3 scripts/gen_llms_txt.py --validate llms.txt`.

## Template
See `assets/llms-txt-template.md`.

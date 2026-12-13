# Cost model — where agent tokens go

Verified 2026-12-12 against provider docs and the top-3 skills deep dive
in the author's research notes. Figures labeled by source; re-verify
before quoting.

## The fixed prefix (paid every turn)

Unless the host defers them, every connected tool's name, description,
and input schema enters context on every request, used or not. Anthropic
docs: a typical multiserver setup (GitHub, Slack, Sentry, Grafana,
Splunk) can consume ~55k tokens in definitions before work starts; tool
search typically cuts that by over 85%, loading 3–5 needed tools. The
same docs advise tool search at 10+ tools or >10k definition tokens, and
note tool-selection accuracy degrades beyond ~30–50 loaded tools.
Always-loaded instructions (system prompt, CLAUDE.md/AGENTS.md, rules,
skill discovery metadata ~100 tokens/skill per the Agent Skills spec)
ride the same prefix.

## History growth (paid cumulatively)

Each turn resends prior user/assistant/tool-result content. Tool results
are often the largest variable cost: one verbose API/page/database result
can exceed the whole catalog. Session cost therefore grows roughly
quadratically in turns when results stay in history — compaction,
summarization, and result trimming attack this term, catalog cuts do not.

## Output

Usually the smallest term per turn but priced highest per token. Output
compression skills (Caveman/Ponytail style) attack this term only; they
do nothing for catalog/context cost, which is this skill's territory.

## Estimation honesty

Chars/token is content-dependent: measured o200k_base ratios range from
~5.0 chars/token for English prose to ~2.1 for JSON/CSV and ~1.5 for
hashes/keys (third-party measurement, Nov 2026). A flat chars/4 rule
overcounts prose and undercounts JSON badly. This skill's fallback uses
JSON 2.6 / code 3.4 / prose 4.4 chars-per-token and labels results
estimates (±25–35%). Hosts may render definitions differently from raw
tools/list JSON, so even exact JSON tokenization is a proxy. Billing
truth: provider token counter + usage fields (cache read/write tokens).

## What to measure first

1. Catalog tokens and % of context window (fixed prefix share).
2. Largest 10 tools — cost is usually concentrated.
3. Always-loaded tokens vs on-demand tokens.
4. Duplicate/near-duplicate tools.
5. Session estimate at realistic turns/day, cached and uncached.

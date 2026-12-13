# Agent cost report — <target>

**Score: <n>/100 · Grade: <A-F>** (formula printed by score_report.py)

## Measured surface (estimates)
- Tools: <count>; catalog ~<tokens> tokens (<bytes> bytes), <share>% of a
  <window>-token window. Estimator: <method>.
- Always-loaded: ~<tokens> tokens. Skill metadata/body: ~<n>/~<n>.
- Largest tools: <table from score_report.py>

## Session estimate
- <turns> turns, <sessions>/day, model <name>: no cache $<x>/session,
  cached $<y>/session at <hit>% hit rate; $<day>/day, $<month>/month.
- Pricing source + date: <source, as_of>. Sensitivity: <turns/hit table>.

## Before / after
<score + catalog/always-loaded deltas from --compare, or "baseline only">

## Findings and fixes
<findings table + per-finding evidence/fix from score_report.py>

## Honest limits
Token counts are estimates unless provider-counted; pricing verified as
of <date>; cache hit rate and tool-result traffic are modeled, not
observed. Task success after cuts: <checked how / not yet checked>.

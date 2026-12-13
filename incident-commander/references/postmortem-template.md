# Postmortem template (blameless)

Write it while memory is fresh; review with stakeholders; share broadly.
Blameless means: assume everyone acted in good faith with the information
they had; fix systems, procedures, and training — not people. Name
changes and systems, not individuals. (Shape follows Google SRE
postmortem practice.)

## Summary
One paragraph: what broke, who was affected, how long, how it ended.

## Impact
- User impact in user terms (journeys, share of users, regions/tenants)
- Duration: first impact → mitigation → full recovery (three times)
- Data impact: loss/corruption/exposure, or explicitly none
- SLO/error-budget impact if tracked

## Timeline (UTC, from timeline.py output)
Detection, declaration, key evidence, decisions with approvers,
mitigation, recovery confirmation. Include the detection gap:
first impact → first signal.

## Contributing causes (plural)
The chain, not a single "root cause": trigger, latent conditions that
made it possible, why detection/mitigation took as long as it did.
Hypotheses considered and the evidence that ruled them out.

## What went well / where we got lucky / what went poorly
All three, honestly. Lucky is not the same as good.

## Action items
| Item | Owner | Due | Type (prevent / detect / mitigate / process) |
|---|---|---|---|
Every item has a named owner and date, or is explicitly dropped with a
reason. Unowned items are wishes.

## Evidence appendix
Script outputs (error digest, timeline, hypothesis ranking), status
snapshots, links to dashboards/logs with retention noted. Redact secrets.

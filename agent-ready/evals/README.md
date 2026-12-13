# Evals

Published-eval discipline: every case must pass; a failing case means the
auditor regressed. Add a fixture for every real site pattern you confirm.

```bash
python3 evals/run_evals.py   # exit 1 on any failure
```

Cases: bare site (nothing agent-facing), ready site (llms.txt, robots
policy, sitemap, JSON-LD, semantic HTML, good OpenAPI, A2A card, ARD
manifest, WebMCP — must produce no finding above info), poor API
(no operationIds/descriptions/errors/idempotency/auth), blocked agents
(robots.txt shutting out AI search/user fetchers), broken llms.txt
(present but invalid — worse than missing). Plus generator validation
and scorer ordering (ready must outscore bare).

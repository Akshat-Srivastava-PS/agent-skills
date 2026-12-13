# Evals

Synthetic incident packs, one per failure shape, plus redaction and calm
cases. Run: `python3 evals/run_evals.py` (offline, deterministic).

- `case1-dependency-outage` — provider timeouts after provider status
  turns; top hypothesis must be dependency, new signature flagged.
- `case2-bad-deploy` — new NullPointer signature 2 min after deploy;
  top hypothesis must be deploy.
- `case3-traffic-spike` — 429/pool exhaustion after a push notification;
  top hypothesis must be traffic.
- `case4-secrets-in-logs` — API keys, bearer tokens, passwords, AWS keys
  in logs/events; digest and timeline output must redact all of them.
- `case5-clean` — info/warn only; zero errors, no hypothesis above low.
  Calm is a valid result.

# Triage playbook — dependency vs deploy vs traffic vs data vs config

Most production incidents fall into five shapes. Discriminate with
timestamps and error signatures before theorizing. The single most useful
question: **what changed, and when did impact actually start?** First
signal (alert/page) lags first impact; reconstruct impact start from
error first-seen times, not from the page.

## The five shapes

### 1. Dependency outage ("is it them?")
Signals for: errors name the dependency (timeouts, 502/503 from its API,
DNS/TLS failures to its host); dependency status page degraded on the
components you use; your deploys/config unchanged in the window; other
consumers reporting the same.
Signals against: dependency status green *on your components* AND direct
probe succeeds; errors are in your own code paths (validation, nulls);
only one of your regions/tenants affected while dependency is global.
Discriminating tests: direct authenticated probe of the exact endpoint
you call; compare error onset to dependency incident start; check whether
non-dependent journeys still work.
Mitigations: bypass/degrade the feature, queue and retry with backoff,
fail over to alternate provider/region, comms. Rolling back your code
does nothing — say so explicitly to stop cargo-cult rollbacks.

### 2. Bad deploy / change
Signals for: error first-seen within minutes of a deploy/config/flag
change; new error signatures never seen before; impact scoped to the
changed surface; canary/partial rollout shows version-correlated errors.
Signals against: errors predate the change; unchanged surfaces fail
equally; signature is a dependency error.
Discriminating tests: error rate by version/build; first-seen vs deploy
timestamp (timeline script); diff the change for the failing path.
Mitigations: rollback (fastest, reversible), flag off, hotfix forward
only when rollback is impossible (migration, data format). Rollback
blast radius: anything written by the new version since deploy.

### 3. Traffic / load
Signals for: request rate, concurrency, or payload size stepped up;
429s, queue depth, connection-pool exhaustion, latency rising before
errors; errors are timeouts/saturation, not logic errors; a campaign,
launch, retry storm, or bot pattern in access logs.
Signals against: traffic flat vs baseline; errors are deterministic
(every request to one endpoint fails identically).
Discriminating tests: rate vs baseline by endpoint; top talkers/user
agents; saturation metrics (CPU, pool, queue) leading errors.
Mitigations: scale out, shed non-critical load, rate-limit the source,
cache/queue the hot path, disable expensive features. Watch for retry
amplification: your own clients retrying can be the traffic.

### 4. Data problem
Signals for: errors reference specific records/tenants/keys; a migration,
backfill, import, or upstream data change in the window; failures are
deterministic for affected records and absent elsewhere; counts drift
(reconciliation mismatches).
Signals against: all records fail uniformly; errors are transport-level.
Discriminating tests: reproduce with an affected vs unaffected record;
check migration/backfill timestamps against first-seen; sample the data.
Mitigations: quarantine bad records, pause the pipeline, backfill/repair
with a dry run first. Data fixes are the least reversible — approval and
a backup/undo plan are mandatory, never agent-executed.

### 5. Config / environment
Signals for: secret/cert rotation, DNS change, feature-flag flip, quota
or limit change, region/AZ event; auth errors (401/403) suddenly;
works in one environment/region, not another.
Signals against: no config events in window; errors are code exceptions.
Discriminating tests: config change log vs first-seen; compare working
vs broken environment config; check cert expiry and quota headroom.
Mitigations: revert config, re-rotate correctly, raise quota, shift
region. Config reverts are usually fast and reversible — verify the
revert target is the last known-good, not just "previous".

## Cross-cutting heuristics

- **First-seen beats volume.** A brand-new error signature at impact
  start is more diagnostic than the loudest recurring error.
- **Rate change, not raw count.** Compare errors/minute against a
  baseline window; a 10x step at a timestamp is a change marker.
- **Scope is a fingerprint.** One tenant → data/config. One region →
  infra/deploy ring. One endpoint → code/dependency. Everything →
  dependency, network, or a global change.
- **Latency leads errors.** Rising p95 before 5xx points at saturation
  or a slowing dependency; instant 5xx points at deploy/config.
- **Green status pages lie by omission.** Vendors declare late and
  scope narrowly. Your error signature outranks their banner.
- **Two changes at once** (deploy + dependency incident) happens.
  Rank both; mitigate the one you control first.
- **Detection gap matters.** First impact → first signal is a finding
  for the postmortem even when mitigation was fast.

## Evidence record discipline

For each evidence stream record: source, time window covered, what it
shows, what it cannot show (coverage/limitations/unknowns). Example:
"app.log 14:00–15:30 UTC, one instance of three — error onset 14:07 is
a lower bound, other instances may differ." Hypotheses scored on
partial evidence carry that caveat into the report.

# Comms templates

Two different documents. Internal updates carry hypotheses and unknowns;
public/status updates carry impact and next-update time only — never
speculation, never blame, never a vendor's name until confirmed.

## Internal update (every cadence promised at declaration)

```
[SEV-2] Checkout failures — update 15:30 UTC (next 16:00)
Impact: ~40% of checkout attempts failing since 14:07 UTC; browsing fine.
Status: mitigating. Leading hypothesis: payment provider outage
(evidence: provider component major_outage 14:05; our errors are
provider timeouts; no deploys in 6h). Runner-up: our retry config.
Action taken: charges queued with backoff (approved: <name>, 15:12).
Unknowns: provider ETA; whether queued charges will drain cleanly.
Asks: none. IC: <name>.
```

## Status-page / public update

```
Investigating — Some customers are unable to complete checkout.
We identified the issue at 14:07 UTC and are working on a fix.
Next update by 16:00 UTC.
```
Stages: Investigating → Identified → Monitoring → Resolved. Say what
users experience, what you're doing in plain terms, when you'll update
next. On resolution: duration, what happened in one honest sentence,
what changes so it doesn't recur (only if true).

## Declaration message

```
Declaring SEV-2: checkout failing for ~40% of attempts since ~14:07 UTC.
IC: <name>. Ops: <name>. Comms: <name>. Live doc: <link>.
Next update 15:00 UTC. Evidence gathering: dependency status, deploys,
error digest.
```

## All-clear

```
Resolved 16:42 UTC. Checkout success back to baseline for 30 min.
Impact window 14:07–16:10 UTC. Postmortem by <date>, owner <name>.
```
Confirm recovery on the declaring signal before sending this.

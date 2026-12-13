# Severity matrix (copy into your repo and adapt thresholds)

Severity = user impact now. Lower number = worse. Unsure? Declare higher.

| Level | Impact | Response | Updates | Postmortem |
|---|---|---|---|---|
| SEV-1 | Core journey down for most/all; data loss/exposure; security incident | Page IC + on-call now, any hour; exec liaison; public status | 30 min + status page | Required |
| SEV-2 | Core journey down for a subset or badly degraded for all; no workaround | Page IC + on-call now, any hour | 60 min; status page if users notice | Required |
| SEV-3 | Non-core broken; core degraded for few with workaround; redundancy lost | High-urgency page to owning team | On state change | If user-visible / detection failed |
| SEV-4 | Minor, no meaningful user impact yet | Ticket, business hours | Ticket | No |
| SEV-5 | Cosmetic | Backlog | — | No |

Our thresholds (fill in): core journeys = <...>; SEV-2 share-of-users
threshold = <...>; status-page trigger = <...>; postmortem due = <days>.

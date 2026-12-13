# Severity matrix

Severity measures **user impact now**, not effort, not embarrassment.
Lower number = worse. Adapt thresholds to your product (share of users,
revenue path, data risk) before an incident, not during one. Unsure
between two levels? Declare the higher; correct it in the postmortem.
(Base shape follows PagerDuty's published SEV-1…SEV-5 model and Google
SRE incident practice; thresholds below are a starting template, not a
standard.)

| Level | Impact | Response | Updates | Postmortem |
|---|---|---|---|---|
| SEV-1 | Core journey down for most/all users; data loss, corruption, or exposure; security incident in progress | Page IC + on-call immediately, any hour; exec liaison; public status | Every 30 min + status page | Required |
| SEV-2 | Core journey down for a significant subset (region/plan/tenant) or badly degraded for everyone; no workaround | Page IC + on-call immediately, any hour; major-incident process | Every 60 min; status page if users notice | Required |
| SEV-3 | Non-core feature broken, or core journey degraded for few users with a workaround; redundancy lost (one more failure = outage) | High-urgency page to owning team | Internal updates as state changes | If user-visible or detection failed |
| SEV-4 | Minor issue, no meaningful user impact yet; risk to fix soon | Ticket / low-urgency page, business hours | Ticket updates | No |
| SEV-5 | Cosmetic | Backlog | — | No |

## Declaring

- Declare early; standing down is cheap, assembling late is not.
- The declaration states: severity, impact in user terms, start time
  (first impact if known, else first signal — label which), IC name,
  next update time.
- Severity can move. Re-declare on material change; log the change and
  reason in the timeline. Don't debate severity mid-incident beyond the
  first call — review calibration in the postmortem.

## Roles (Google IMAG shape)

- **Incident Commander** — coordinates, decides, owns the live document.
  Not necessarily the person fixing.
- **Operations Lead** — mitigates; the only hands changing production,
  to avoid uncoordinated rollbacks.
- **Communications Lead** — stakeholder/status updates; shields IC/OL
  from status requests.
Small incidents: one human holds all roles. The agent acts as scribe and
analyst — timeline, evidence, hypothesis ranking, draft comms — and never
as approver of its own mitigation proposals.

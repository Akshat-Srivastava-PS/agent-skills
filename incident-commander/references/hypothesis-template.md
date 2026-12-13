# Hypothesis template

One entry per hypothesis in `hypotheses.json` (schema:
`assets/hypotheses.schema.json`). Weights: 3 = strong/direct evidence,
2 = moderate, 1 = weak/circumstantial. Score = Σ(for) − Σ(against);
bands: ≥6 high, 3–5 medium, 1–2 low, ≤0 unsupported. The scorer prints
the formula; ranking is only as good as the evidence entered — say so.

```json
{
  "incident": "Checkout 5xx spike",
  "hypotheses": [
    {
      "id": "dependency-outage",
      "title": "Payment provider outage",
      "class": "dependency",
      "evidence_for": [
        {"text": "Errors are provider API timeouts, first seen 14:07 UTC", "weight": 3, "source": "error_digest app.log"},
        {"text": "Provider status: payments component major_outage since 14:05", "weight": 3, "source": "dep_status"},
        {"text": "No deploys in preceding 6h", "weight": 1, "source": "deploy log"}
      ],
      "evidence_against": [
        {"text": "Provider status declared 2 min after our first error", "weight": 1, "source": "timeline"}
      ],
      "discriminating_test": "Direct probe of provider charge endpoint; if it times out while our health endpoint is green, dependency confirmed",
      "mitigation": "Queue charges with retry; banner on checkout; no rollback"
    }
  ]
}
```

Classes: `dependency`, `deploy`, `traffic`, `data`, `config`, `other`.
Always include at least one hypothesis you don't believe yet — the
runner-up is what the discriminating test is for. Update weights as
tests land; keep struck-through hypotheses in the report with the
evidence that killed them. A clean/no-incident input should produce no
hypothesis above "low" — calm is a valid result.

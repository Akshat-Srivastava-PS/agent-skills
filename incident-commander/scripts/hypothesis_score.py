#!/usr/bin/env python3
"""Rank root-cause hypotheses from weighted evidence, deterministically.

Input: hypotheses JSON (see assets/hypotheses.schema.json). Each hypothesis
carries evidence_for / evidence_against items with weights 1 (weak),
2 (moderate), 3 (strong). Score = sum(for) - sum(against). Confidence
bands: >=6 high, 3-5 medium, 1-2 low, <=0 unsupported. The formula is
printed in every report; ranking is only as good as the evidence entered.
Stdlib only, read-only.
"""
import argparse, json, sys

FORMULA = ("score = sum(evidence_for weights) - sum(evidence_against weights); "
           "weights 1=weak, 2=moderate, 3=strong; bands: >=6 high, "
           "3-5 medium, 1-2 low, <=0 unsupported")

def band(score):
    if score >= 6:
        return "high"
    if score >= 3:
        return "medium"
    if score >= 1:
        return "low"
    return "unsupported"

def score_hypotheses(data):
    ranked = []
    for h in data.get("hypotheses", []):
        for_w = sum(int(e.get("weight", 1)) for e in h.get("evidence_for", []))
        against_w = sum(int(e.get("weight", 1)) for e in h.get("evidence_against", []))
        score = for_w - against_w
        ranked.append({**h, "score": score, "for_weight": for_w,
                       "against_weight": against_w, "confidence": band(score)})
    ranked.sort(key=lambda h: (-h["score"], h.get("id", "")))
    return ranked

def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("input", help="hypotheses JSON file")
    ap.add_argument("--format", choices=["markdown", "json"], default="markdown")
    ap.add_argument("--markdown", help="also write markdown report to this path")
    args = ap.parse_args()

    with open(args.input, encoding="utf-8") as f:
        data = json.load(f)
    ranked = score_hypotheses(data)

    if args.format == "json" and not args.markdown:
        print(json.dumps({"incident": data.get("incident"),
                          "formula": FORMULA, "ranked": ranked}, indent=2))
        return 0

    lines = [f"# Ranked hypotheses — {data.get('incident', 'incident')}", "",
             f"_Formula: {FORMULA}. Ranking is only as good as the "
             f"evidence entered._", ""]
    if not ranked:
        lines.append("No hypotheses provided. Calm is a valid result if "
                     "evidence shows no incident; otherwise write at "
                     "least two competing hypotheses.")
    for i, h in enumerate(ranked, 1):
        lines.append(f"## {i}. {h.get('title', h.get('id', 'hypothesis'))} "
                     f"— score {h['score']} ({h['confidence']} confidence"
                     f"{', class: ' + h['class'] if h.get('class') else ''})")
        if h.get("evidence_for"):
            lines.append("\n**For:**")
            for e in h["evidence_for"]:
                src = f" [{e['source']}]" if e.get("source") else ""
                lines.append(f"- (+{e.get('weight', 1)}) {e['text']}{src}")
        if h.get("evidence_against"):
            lines.append("\n**Against:**")
            for e in h["evidence_against"]:
                src = f" [{e['source']}]" if e.get("source") else ""
                lines.append(f"- (−{e.get('weight', 1)}) {e['text']}{src}")
        if h.get("discriminating_test"):
            lines.append(f"\n**Discriminating test:** {h['discriminating_test']}")
        if h.get("mitigation"):
            lines.append(f"\n**Mitigation if true:** {h['mitigation']}")
        lines.append("")
    text = "\n".join(lines)
    if args.markdown:
        with open(args.markdown, "w", encoding="utf-8") as f:
            f.write(text)
    if args.format == "json":
        print(json.dumps({"incident": data.get("incident"),
                          "formula": FORMULA, "ranked": ranked}, indent=2))
    else:
        print(text)
    return 0

if __name__ == "__main__":
    sys.exit(main())

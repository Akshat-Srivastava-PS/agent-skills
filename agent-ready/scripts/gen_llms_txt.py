#!/usr/bin/env python3
"""Generate a spec-valid llms.txt from a JSON site inventory. Stdlib only.

Inventory shape:
{
  "name": "Acme Docs",
  "summary": "One or two sentences of key facts for an agent.",
  "details": ["Optional prose paragraph (no headings)."],
  "sections": [
    {"title": "Docs", "links": [
      {"name": "Quickstart", "url": "https://acme.dev/docs/quickstart.md",
       "notes": "5-minute setup"}]}
  ],
  "optional": [{"name": "Changelog", "url": "https://acme.dev/changelog.md"}]
}

Output follows the llms.txt proposal v2 (2026-08-10): H1 (only required
element), blockquote summary, optional prose, H2 sections of
"- [name](url): notes", and a final "## Optional" section whose links may
be skipped when context is tight. Links should point at clean markdown
(.md twins) where possible.

Usage:
  python3 gen_llms_txt.py inventory.json [-o llms.txt]
  python3 gen_llms_txt.py --validate llms.txt
"""
import argparse, json, re, sys

def render(inv):
    if not inv.get("name"):
        raise ValueError("inventory requires 'name'")
    out = [f"# {inv['name']}", ""]
    if inv.get("summary"):
        out += [f"> {inv['summary'].strip()}", ""]
    for para in inv.get("details", []):
        out += [para.strip(), ""]
    def link_line(link):
        if not link.get("name") or not link.get("url"):
            raise ValueError(f"link needs name+url: {link}")
        line = f"- [{link['name']}] ({link['url']})".replace("] (", "](")
        if link.get("notes"):
            line += f": {link['notes'].strip()}"
        return line
    for section in inv.get("sections", []):
        out += [f"## {section['title']}", ""]
        out += [link_line(l) for l in section.get("links", [])]
        out.append("")
    if inv.get("optional"):
        out += ["## Optional", ""]
        out += [link_line(l) for l in inv["optional"]]
        out.append("")
    return "\n".join(out).rstrip() + "\n"

def validate(text):
    """Return list of problems (empty = valid). Mirrors audit_site ARD002
    plus the Lighthouse llms-txt audit (H1, a link, >=50 chars)."""
    problems = []
    if not re.search(r"(?m)^#\s+\S", text):
        problems.append("missing H1 (the only required element)")
    if not re.search(r"\[[^\]]+\]\([^)]+\)", text):
        problems.append("no markdown links")
    if len(text.strip()) < 50:
        problems.append("under 50 characters")
    first_h2 = re.search(r"(?m)^##\s", text)
    quote = re.search(r"(?m)^>\s", text)
    if quote and first_h2 and quote.start() > first_h2.start():
        problems.append("blockquote summary must precede H2 sections")
    opt = re.search(r"(?m)^##\s+Optional\s*$", text)
    if opt and re.search(r"(?m)^##\s+(?!Optional)", text[opt.end():]):
        problems.append("'## Optional' must be the last section")
    return problems

def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("input", help="inventory JSON, or llms.txt with --validate")
    ap.add_argument("-o", "--out", help="write here instead of stdout")
    ap.add_argument("--validate", action="store_true",
                    help="validate an existing llms.txt instead of generating")
    a = ap.parse_args()
    try:
        raw = open(a.input, encoding="utf-8").read()
    except OSError as e:
        print(f"error: {e}", file=sys.stderr); return 2
    if a.validate:
        problems = validate(raw)
        if problems:
            for p in problems:
                print(f"INVALID: {p}")
            return 1
        print("VALID llms.txt (H1, links, structure per proposal v2)")
        return 0
    try:
        text = render(json.loads(raw))
    except Exception as e:
        print(f"error: bad inventory: {e}", file=sys.stderr); return 2
    problems = validate(text)
    if problems:  # generator bug or empty inventory — never emit invalid
        print("error: generated file invalid: " + "; ".join(problems),
              file=sys.stderr)
        return 1
    if a.out:
        open(a.out, "w", encoding="utf-8").write(text)
        print(f"wrote {a.out} ({len(text)} chars, validated)")
    else:
        sys.stdout.write(text)
    return 0

if __name__ == "__main__":
    sys.exit(main())

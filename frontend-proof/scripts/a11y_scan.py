#!/usr/bin/env python3
"""Static accessibility scan of an HTML file — a deterministic subset.

Checks what static HTML can prove: img alt, form labels, heading order,
landmarks, link/button accessible names, html lang, title, duplicate ids,
positive tabindex, inline-style contrast pairs (WCAG ratio math), inline
tap-target sizes. This is NOT a WCAG conformance verdict: axe-core itself
reaches only ~16-20 of WCAG 2.2's 55 A/AA criteria (Deque coverage data);
keyboard, focus order, and screen-reader behavior need a human + browser.
Findings carry WCAG refs and severity (critical/serious/moderate/minor,
axe-style). Exit 1 if any finding >= --fail-on (default serious).
Stdlib only.
"""
import argparse, json, re, sys
from html.parser import HTMLParser

VOID = {"img", "input", "br", "hr", "meta", "link", "source", "area", "base",
        "col", "embed", "track", "wbr"}
BAD_LINK_TEXT = {"click here", "here", "read more", "more", "link", "this"}


def parse_color(s):
    s = (s or "").strip().lower()
    named = {"black": (0, 0, 0), "white": (255, 255, 255), "red": (255, 0, 0),
             "green": (0, 128, 0), "blue": (0, 0, 255), "gray": (128, 128, 128),
             "grey": (128, 128, 128), "silver": (192, 192, 192)}
    if s in named:
        return named[s]
    m = re.fullmatch(r"#([0-9a-f]{3}|[0-9a-f]{6})", s)
    if m:
        h = m.group(1)
        if len(h) == 3:
            h = "".join(c * 2 for c in h)
        return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))
    m = re.fullmatch(r"rgba?\((\d+),\s*(\d+),\s*(\d+)(?:,\s*[\d.]+)?\)", s)
    if m:
        return tuple(int(m.group(i)) for i in (1, 2, 3))
    return None


def luminance(rgb):
    def chan(c):
        c = c / 255.0
        return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4
    r, g, b = (chan(c) for c in rgb)
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contrast_ratio(fg, bg):
    l1, l2 = sorted((luminance(fg), luminance(bg)), reverse=True)
    return (l1 + 0.05) / (l2 + 0.05)


def style_props(style):
    props = {}
    for decl in (style or "").split(";"):
        if ":" in decl:
            k, v = decl.split(":", 1)
            props[k.strip().lower()] = v.strip().lower().replace("!important", "").strip()
    return props


class Scanner(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.findings = []
        self.stack = []          # (tag, attrs, text_parts)
        self.headings = []
        self.ids = {}
        self.label_fors = set()
        self.controls = []       # (tag, attrs, line)
        self.landmarks = set()
        self.html_lang = None
        self.title = ""
        self._in_title = False
        self.css_vars = {}

    def add(self, rule, severity, wcag, message, line):
        self.findings.append({"rule": rule, "severity": severity, "wcag": wcag,
                              "message": message, "line": line})

    def handle_starttag(self, tag, attrs_list):
        attrs = dict(attrs_list)
        line = self.getpos()[0]
        if tag == "html":
            self.html_lang = attrs.get("lang")
        if tag == "title":
            self._in_title = True
        if tag in ("main", "nav", "header", "footer", "aside"):
            self.landmarks.add(tag)
        role = (attrs.get("role") or "").lower()
        if role in ("main", "navigation", "banner", "contentinfo", "complementary"):
            self.landmarks.add(role)
        if attrs.get("id"):
            self.ids.setdefault(attrs["id"], []).append(line)
        if tag == "label" and attrs.get("for"):
            self.label_fors.add(attrs["for"])
        if re.fullmatch(r"h[1-6]", tag):
            self.headings.append((int(tag[1]), line))
        if tag == "img":
            if "alt" not in attrs and role not in ("presentation", "none") \
                    and attrs.get("aria-hidden") != "true":
                self.add("image-alt", "critical", "1.1.1",
                         f"<img src={attrs.get('src', '?')!r}> has no alt attribute", line)
            elif attrs.get("alt", "").strip().lower() in ("image", "picture", "photo", "img"):
                self.add("image-alt-quality", "minor", "1.1.1",
                         f"alt text {attrs['alt']!r} is a placeholder, not a description", line)
        if tag in ("input", "select", "textarea"):
            itype = (attrs.get("type") or "text").lower()
            if itype not in ("hidden", "submit", "button", "reset", "image"):
                self.controls.append((tag, attrs, line))
            if itype == "image" and not (attrs.get("alt") or attrs.get("aria-label")):
                self.add("input-image-alt", "critical", "1.1.1",
                         "<input type=image> has no alt/aria-label", line)
        ti = attrs.get("tabindex")
        if ti and ti.lstrip("-").isdigit() and int(ti) > 0:
            self.add("positive-tabindex", "serious", "2.4.3",
                     f"tabindex={ti} hijacks natural focus order", line)
        self._check_inline_style(tag, attrs, line)
        if tag not in VOID:
            self.stack.append([tag, attrs, [], line])

    def _check_inline_style(self, tag, attrs, line):
        props = style_props(attrs.get("style", ""))
        fg = parse_color(props.get("color", ""))
        bg = parse_color(props.get("background-color") or props.get("background", ""))
        if fg and bg:
            ratio = contrast_ratio(fg, bg)
            size = props.get("font-size", "")
            m = re.match(r"([\d.]+)px", size)
            large = (m and float(m.group(1)) >= 24) or \
                    (m and float(m.group(1)) >= 18.66 and props.get("font-weight") in ("bold", "700", "800", "900"))
            need = 3.0 if large else 4.5
            if ratio < need:
                self.add("color-contrast", "serious", "1.4.3",
                         f"<{tag}> inline contrast {ratio:.2f}:1 < {need}:1 "
                         f"({props.get('color')} on {props.get('background-color') or props.get('background')})", line)
        if tag in ("a", "button", "input"):
            for dim in ("width", "height"):
                m = re.fullmatch(r"([\d.]+)px", props.get(dim, ""))
                if m and float(m.group(1)) < 24:
                    self.add("target-size", "moderate", "2.5.8",
                             f"<{tag}> inline {dim} {m.group(1)}px < 24px minimum target (WCAG 2.2 AA)", line)
                    break

    def handle_data(self, data):
        if self._in_title:
            self.title += data
        for frame in self.stack:
            frame[2].append(data)
        # collect CSS custom properties from <style>
        if self.stack and self.stack[-1][0] == "style":
            for name, val in re.findall(r"(--[\w-]+)\s*:\s*([^;]+);", data):
                self.css_vars[name] = val.strip()

    def handle_endtag(self, tag):
        if tag == "title":
            self._in_title = False
        # pop to matching frame
        for i in range(len(self.stack) - 1, -1, -1):
            if self.stack[i][0] == tag:
                frame = self.stack[i]
                del self.stack[i:]
                self._close(frame)
                break

    def _close(self, frame):
        tag, attrs, parts, line = frame
        text = " ".join("".join(parts).split())
        name = (attrs.get("aria-label") or attrs.get("title") or text).strip()
        if tag == "a" and attrs.get("href") is not None:
            if not name:
                self.add("link-name", "serious", "2.4.4 / 4.1.2",
                         f"link to {attrs.get('href')!r} has no accessible name", line)
            elif text.lower() in BAD_LINK_TEXT:
                self.add("link-text-quality", "moderate", "2.4.4",
                         f"link text {text!r} does not describe its purpose", line)
        if tag == "button" and not name:
            self.add("button-name", "critical", "4.1.2",
                     "button has no accessible name", line)

    def finish(self):
        for frame in reversed(self.stack):
            self._close(frame)
        if not self.html_lang:
            self.add("html-lang", "serious", "3.1.1", "<html> has no lang attribute", 1)
        if not self.title.strip():
            self.add("document-title", "serious", "2.4.2", "missing or empty <title>", 1)
        if "main" not in self.landmarks:
            self.add("landmark-main", "moderate", "1.3.1 / 2.4.6",
                     "no <main> landmark (or role=main)", 1)
        prev = 0
        for level, line in self.headings:
            if prev and level > prev + 1:
                self.add("heading-order", "moderate", "1.3.1",
                         f"heading jumps h{prev} -> h{level}", line)
            prev = level
        if self.headings and not any(l == 1 for l, _ in self.headings):
            self.add("heading-h1", "moderate", "1.3.1 / 2.4.6", "no <h1> on page", 1)
        for id_, lines in self.ids.items():
            if len(lines) > 1:
                self.add("duplicate-id", "serious", "4.1.2",
                         f"id {id_!r} used {len(lines)} times (lines {lines})", lines[0])
        for tag, attrs, line in self.controls:
            labelled = (attrs.get("id") in self.label_fors or attrs.get("aria-label")
                        or attrs.get("aria-labelledby") or attrs.get("title"))
            if not labelled:
                hint = "placeholder is not a label" if attrs.get("placeholder") else "no label"
                self.add("form-label", "critical", "1.3.1 / 3.3.2 / 4.1.2",
                         f"<{tag} name={attrs.get('name', '?')!r}> {hint}", line)
        self.findings.sort(key=lambda f: (f["line"], f["rule"]))
        return self.findings


SEV_ORDER = {"minor": 0, "moderate": 1, "serious": 2, "critical": 3}


def scan(html):
    s = Scanner()
    s.feed(html)
    findings = s.finish()
    counts = {k: 0 for k in SEV_ORDER}
    for f in findings:
        counts[f["severity"]] += 1
    return {"gate": "accessibility-static", "findings": findings, "counts": counts,
            "verdict": "fail" if counts["critical"] or counts["serious"] else "pass",
            "scope": "static HTML subset only — not a WCAG conformance verdict; "
                     "keyboard/focus/screen-reader checks require a browser + human"}


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("html", help="HTML file to scan")
    p.add_argument("--fail-on", default="serious", choices=list(SEV_ORDER))
    p.add_argument("--json-out")
    args = p.parse_args(argv)
    try:
        html = open(args.html, encoding="utf-8", errors="replace").read()
    except OSError as e:
        print(f"error: {e}", file=sys.stderr)
        return 2
    report = scan(html)
    report["file"] = args.html
    out = json.dumps(report, indent=2)
    if args.json_out:
        open(args.json_out, "w").write(out + "\n")
    print(out)
    worst = max((SEV_ORDER[f["severity"]] for f in report["findings"]), default=-1)
    return 1 if worst >= SEV_ORDER[args.fail_on] else 0


if __name__ == "__main__":
    sys.exit(main())

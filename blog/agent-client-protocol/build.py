#!/usr/bin/env python3
"""Turn the GitHub articles into Medium-ready copies.

GitHub is the source of truth. This script reads each part's README.md and writes:

  medium/NN-name.md    the Medium version, to review on GitHub
  medium/NN-name.html  the same text as a web page: open it, select all, copy, paste into Medium

What changes for Medium:
  - images and links point to full GitHub URLs, so they work outside the repo
  - tables become bulleted lists (Medium has no tables)
  - "Under the hood" boxes become small headings (Medium has no collapsible sections)
  - the series line at the top and a footer point back to GitHub

Run from anywhere with Python 3: python3 blog/agent-client-protocol/build.py
Standard library only.
"""
import html
import pathlib
import re

REPO = "https://github.com/codesniffer/tech-talk"
BLOB = REPO + "/blob/main/"
RAW = "https://raw.githubusercontent.com/codesniffer/tech-talk/main/"
HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parents[1]
SERIES = "llms/agent-client-protocol/"
PARTS = [
    ("01-switch-the-agent", "01-bridge"),
    ("02-what-happens-when-you-switch", "02-protocol"),
    ("03-lab-one-app-three-agents", "03-hands-on"),
    ("04-switch-the-screen", "04-screens"),
    ("05-how-its-built", "05-design"),
]


# Stand-alone articles in the same series, built the same way but without a part number.
GUIDES = [("00-acp-explained", "acp-explained")]


def absolute(target, folder):
    """Make a repo-relative link or image path absolute."""
    if re.match(r"[a-z]+:", target):
        return target
    if target.startswith("#"):
        return BLOB + folder + "/README.md" + target
    path, _, anchor = target.partition("#")
    resolved = (ROOT / folder / path).resolve().relative_to(ROOT).as_posix()
    if resolved.endswith((".png", ".jpg")):
        return RAW + resolved
    if (ROOT / resolved).is_dir():
        return REPO + "/tree/main/" + resolved + ("#" + anchor if anchor else "")
    return BLOB + resolved + ("#" + anchor if anchor else "")


def cells(row):
    return [c.strip() for c in row.strip().strip("|").split("|")]


def table_to_list(rows):
    """First column in bold, then the other columns. Headers label columns 3 and up."""
    head, body = cells(rows[0]), [cells(r) for r in rows[2:]]
    out = []
    for row in body:
        first = row[0] if row[0].startswith("**") else f"**{row[0]}**"
        if len(row) == 2:
            out.append(f"- {first}: {row[1]}")
        else:
            rest = "; ".join(c if not h else f"{h} {c}" if h.endswith("?") else f"{h}: {c}"
                             for h, c in zip(head[1:], row[1:]))
            out.append(f"- {first}: {rest}")
    return out


def to_medium(text, folder, number):
    lines, out, table = text.split("\n"), [], []
    title_done = False
    for line in lines + [""]:
        if line.startswith("|"):
            table.append(line)
            continue
        if table:
            out += table_to_list(table)
            table = []
        if (line.startswith("**Part ") and " of 5" in line) or line.startswith("**A complete guide**"):
            continue  # replaced by the series line below the title
        m = re.match(r'\s*<p align="center">(.*)</p>\s*$', line)
        if m:
            for src, alt in re.findall(r'<img src="([^"]+)"[^>]*alt="([^"]*)"', m.group(1)):
                out.append(f"![{html.unescape(alt)}]({src})")
                out.append("")
            continue
        m = re.match(r'<img src="([^"]+)"[^>]*alt="([^"]*)">', line)
        if m:
            out.append(f"![{html.unescape(m.group(2))}]({m.group(1)})")
            continue
        if line.strip() in ("<details>", "</details>"):
            continue
        m = re.match(r"<summary><strong>(.*)</strong></summary>", line.strip())
        if m:
            out.append("### " + m.group(1).replace("Under the hood · ", "Under the hood: "))
            continue
        out.append(line)
        if line.startswith("# ") and not title_done:
            title_done = True
            where = f"Part {number} of 5 in" if number else "A complete guide from"
            out += ["", f"*{where} the Agent Client Protocol series. "
                        f"The full series, diagrams and runnable lab are [on GitHub]({BLOB}{SERIES}README.md).*"]
    body = "\n".join(out)
    # links and images to absolute URLs
    body = re.sub(r"(!?\[[^\]]*\])\(([^)\s]+)\)", lambda m: m.group(1) + "(" + absolute(m.group(2), SERIES + folder) + ")", body)
    body = re.sub(r"\n{3,}", "\n\n", body).rstrip() + "\n"
    body += ("\n---\n\n*Originally published on GitHub as part of "
             f"[TechTalk]({REPO}). Read the [whole series]({BLOB}{SERIES}README.md) "
             f"or [run the lab]({BLOB}{SERIES}03-hands-on/lab/README.md) yourself.*\n")
    return body


# --- a small Markdown to HTML converter for the subset these articles use ---

def inline(text):
    parts = re.split(r"(`[^`]+`)", text)
    out = []
    for part in parts:
        if part.startswith("`") and part.endswith("`") and len(part) > 1:
            out.append("<code>" + html.escape(part[1:-1]) + "</code>")
            continue
        s = html.escape(part, quote=False)
        s = re.sub(r"!\[([^\]]*)\]\(([^)]+)\)", lambda m: f'<img src="{m.group(2)}" alt="{html.escape(m.group(1))}">', s)
        s = re.sub(r"\[([^\]]+)\]\(([^)]+)\)", r'<a href="\2">\1</a>', s)
        s = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", s)
        s = re.sub(r"(?<![*\w])\*([^*]+)\*(?![*\w])", r"<em>\1</em>", s)
        out.append(s)
    return "".join(out)


def to_html(md, title):
    out, lines, i = [], md.split("\n"), 0
    while i < len(lines):
        line = lines[i]
        if line.startswith("```"):
            code = []
            i += 1
            while not lines[i].startswith("```"):
                code.append(lines[i])
                i += 1
            out.append("<pre><code>" + html.escape("\n".join(code)) + "</code></pre>")
        elif m := re.match(r"(#{1,3}) (.*)", line):
            level = len(m.group(1))
            out.append(f"<h{level}>{inline(m.group(2))}</h{level}>")
        elif line.strip() == "---":
            out.append("<hr>")
        elif m := re.match(r"!\[([^\]]*)\]\(([^)]+)\)$", line.strip()):
            out.append(f'<figure><img src="{m.group(2)}" alt="{html.escape(m.group(1))}"></figure>')
        elif re.match(r"\s*([-*]|\d+\.) ", line):
            ordered = re.match(r"\s*(\d+)\.", line)
            items = []
            while i < len(lines) and (re.match(r"\s*([-*]|\d+\.) ", lines[i]) or (lines[i].startswith("   ") and lines[i].strip())):
                if re.match(r"\s*([-*]|\d+\.) ", lines[i]):
                    items.append(re.sub(r"\s*([-*]|\d+\.) ", "", lines[i], count=1))
                else:
                    items[-1] += " " + lines[i].strip()
                i += 1
            tag = "ol" if ordered else "ul"
            start = f' start="{ordered.group(1)}"' if ordered and ordered.group(1) != "1" else ""
            out.append(f"<{tag}{start}>" + "".join(f"<li>{inline(t)}</li>" for t in items) + f"</{tag}>")
            continue
        elif line.startswith("> "):
            out.append("<blockquote>" + inline(line[2:]) + "</blockquote>")
        elif line.strip():
            para = [line]
            while i + 1 < len(lines) and lines[i + 1].strip() and not re.match(r"(#|```|>|\s*[-*] |\s*\d+\. |!\[|---)", lines[i + 1]):
                i += 1
                para.append(lines[i])
            out.append("<p>" + inline(" ".join(para)) + "</p>")
        i += 1
    style = ("body{max-width:720px;margin:40px auto;padding:0 20px;font:20px/1.6 Georgia,serif;color:#222}"
             "img{max-width:100%}pre{background:#f4f4f4;padding:14px;overflow:auto;font-size:15px}"
             "code{font-size:.85em}.note{font:14px/1.5 system-ui;background:#fff8d6;padding:10px 14px;border-radius:8px}")
    note = ('<p class="note">Select from the title down (Ctrl+A or Cmd+A), copy, and paste into a new Medium story. '
            "This note is not part of the article.</p>")
    return (f"<!doctype html><meta charset='utf-8'><title>{html.escape(title)}</title>"
            f"<style>{style}</style>{note}\n" + "\n".join(out) + "\n")


def main():
    (HERE / "medium").mkdir(exist_ok=True)
    jobs = [(n, name, folder) for n, (name, folder) in enumerate(PARTS, 1)] + [(None, name, folder) for name, folder in GUIDES]
    for number, name, folder in jobs:
        source = (ROOT / SERIES / folder / "README.md").read_text(encoding="utf-8")
        md = to_medium(source, folder, number)
        (HERE / "medium" / f"{name}.md").write_text(md, encoding="utf-8")
        title = md.split("\n", 1)[0].lstrip("# ")
        (HERE / "medium" / f"{name}.html").write_text(to_html(md, title), encoding="utf-8")
        print(f"medium/{name}.md and .html")


if __name__ == "__main__":
    main()

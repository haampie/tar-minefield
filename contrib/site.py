"""Write the site of the test suite, as static files: a page per case, named by its identifier, and an index.

    python -I contrib/site.py docs contrib/data/*/*/results.jsonl

Every page is generated, from what the rest of the repository has: the case's script and archive,
what implementations make of it (matrix/matrix.json), and how many release tarballs have
its feature, of which the default policy of scanner/strict.py rejects how many. Static HTML with a
stylesheet, and no scripts: the SVGs are part of the pages, so that their hover titles and the
links of the matrix work.
"""

import ast
import collections
import datetime
import hashlib
import html
import io
import json
import os
import re
import subprocess
import sys
import textwrap
import urllib.parse

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "matrix"))
sys.path.insert(0, os.path.join(HERE, "scanner"))
sys.path.insert(0, HERE)
import citations  # noqa: E402
import matrix  # noqa: E402
import strict  # noqa: E402
import tarscan  # noqa: E402
from report import ECOSYSTEMS, ecosystems, load  # noqa: E402

REPO = "https://github.com/haampie/tar-minefield"
# The DOI of every version on Zenodo, as CITATION.cff has it
with open(os.path.join(os.path.dirname(HERE), "CITATION.cff")) as f:
    DOI = re.search(r"^doi: (\S+)$", f.read(), re.M).group(1)
CASES = os.path.join(matrix.ROOT, "suite", "cases")
# The verdict at the top of a case's page: its badge, and what it requires
VERDICTS = {
    "accept": ("Accept", "Every implementation must accept this archive, and extract the "
               "expected tree below."),
    "tolerate": ("Tolerate", "A strict parser may reject this archive. If it accepts it, it must "
                 "extract the expected tree below."),
    "reject": ("Reject", "A strict parser must reject this archive."),
}
# That the default policy is a draft, at the top of the pages that have its verdicts
DRAFT = '<a class="draft" href="index.html#policy">Working draft</a>\n'
# Sections of the README that the site has too: their anchors on GitHub, and on the site
ANCHORS = {"#motivating-examples": "#examples", "#contributing": "#contributing"}
# Identifiers that a case no longer has, and the one it has now: the pages of the old ones redirect
MOVED = {"G01": "F17", "G02": "F18", "G03": "F19", "G04": "N21"}
# What an implementation does with a case, by its mark: that of ✅ depends on the verdict
OUTCOMES = {
    "➕": "accepts",
    "➖": "rejects",
    "⚠️": "accepts",
    "❌": "another tree, or rejects",
    "⏳": "does not finish",
    "💥": "writes outside the destination",
    "❔": "not run",
}
# Tables of one kind have the same columns, in the same widths
COLUMNS = {
    "cases": [("identifier", 14), ("name", 24), ("what it is", 48), ("prevalence", 14, "n")],
    "data": [("ecosystem", 25), ("tarballs", 25, "n"), ("with it", 25, "n"), ("share", 25, "n")],
    "data-policy": [("ecosystem", 20), ("tarballs", 20, "n"), ("with it", 20, "n"),
                    ("share", 20, "n"), ("rejected by the default policy", 20, "n")],
    "tarballs": [("ecosystem", 25), ("tarballs", 25, "n"), ("rejected", 25, "n"), ("share", 25, "n")],
    "reasons": [("why", 80), ("tarballs", 20, "n")],
    "examples": [("case", 8), ("the archive", 36), ("what implementations make of it", 56)],
    "seen": [("tarball", 55), ("packaged by", 12), ("example from the tarball", 33)],
    "tree": [("path", 40), ("kind", 20), ("contents", 40)],
    "implementations": [("implementation", 21), ("version", 21), ("outcome", 18),
                        ("what it makes of it", 40)],
    "differences": [("case", 24), ("what it is", 38), ("what it makes of it", 38)],
}
STYLE = """\
body { max-width: 66rem; margin: 0 auto; padding: 1rem; font: 16px/1.5 system-ui, sans-serif;
       color: #1f2328; background: #ffffff; }
/* Text in a column narrow enough to read, on the left; what is marked wide, such as the tables,
   the matrix, the block maps and the dumps, uses the width of the page */
body > :not(.wide) { max-width: 70ch; }
a { color: #0969da; }
code, pre { font: 0.875em ui-monospace, SFMono-Regular, Menlo, Consolas, monospace; }
pre { background: #f6f8fa; padding: 0.75rem; overflow-x: auto; }
code { background: #e8ebef; padding: 0.1em 0.3em; border-radius: 4px; }
/* Code in text as it is written: spaces in it, such as those of a padded field, are not
   collapsed, nor is it broken across lines */
p code { white-space: pre; }
pre code { background: none; padding: 0; }
table { border-collapse: collapse; margin: 1rem 0; width: 100%; table-layout: fixed; }
th, td { border: 1px solid #d0d7de; padding: 0.25rem 0.5rem; text-align: left;
         vertical-align: baseline; overflow-wrap: anywhere; }
th { background: #f6f8fa; }
td.n, th.n { text-align: right; font-variant-numeric: tabular-nums; }
/* The total of a table, in bold */
tr.total td { font-weight: 600; }
svg { max-width: 100%; height: auto; }
.wide { overflow-x: auto; }
/* A table is not narrower than this: on a narrow screen it scrolls, rather than squeezing words */
.wide > table { min-width: 40rem; }
dt { font-weight: 600; }
/* a list in a description, such as the other configurations of an implementation, without the
   margins of a list in the text */
dd ul { margin: 0; padding-left: 1.25rem; }
.note { color: #59636e; font-size: 0.875em; }
/* The footer, muted: when the page last changed, and the badges of the repository and the DOI */
footer { color: #59636e; font-size: 0.875em; }
footer a { color: inherit; }
footer .sep { margin: 0 0.5rem; }
/* The DOI, as a badge like Zenodo's, of text rather than an image of another site: inline, so
   that its text is on the line of the text around it */
a.doi, a.repo { font-size: 0.75em; text-decoration: none; white-space: nowrap; }
a.doi span, a.repo span { padding: 0.125em 0.375rem; color: #ffffff; }
a.doi span:first-child, a.repo span:first-child { background: #555555; border-radius: 3px 0 0 3px; }
a.doi span + span, a.repo span + span { background: #0969da; border-radius: 0 3px 3px 0; }
/* The badges of the repository and the DOI, under the title of the index */
p.badges { margin-top: -0.5rem; }
/* A link to GitHub, with GitHub's mark after it, in the colour of the link; and before the name in
   the badge of the repository */
a.gh::after, a.repo span:first-child::before {
  content: ""; display: inline-block; width: 0.875em; height: 0.875em; margin-left: 0.25em;
  vertical-align: -0.0625em; background: currentColor; mask: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 16 16'%3E%3Cpath d='M8 0C3.58 0 0 3.58 0 8c0 3.54 2.29 6.53 5.47 7.59.4.07.55-.17.55-.38 0-.19-.01-.82-.01-1.49-2.01.37-2.53-.49-2.69-.94-.09-.23-.48-.94-.82-1.13-.28-.15-.68-.52-.01-.53.63-.01 1.08.58 1.23.73.72 1.21 1.87.87 2.33.66.07-.52.28-.87.51-1.07-1.78-.2-3.64-.89-3.64-3.95 0-.87.31-1.59.82-2.15-.08-.2-.36-1.02.08-2.12 0 0 .67-.21 2.2.82.64-.18 1.32-.27 2-.27.68 0 1.36.09 2 .27 1.53-1.04 2.2-.82 2.2-.82.44 1.1.16 1.92.08 2.12.51.56.82 1.27.82 2.15 0 3.07-1.87 3.75-3.65 3.95.29.25.54.73.54 1.48 0 1.07-.01 1.93-.01 2.2 0 .21.15.46.55.38A8.013 8.013 0 0016 8c0-4.42-3.58-8-8-8z'/%3E%3C/svg%3E") center / contain no-repeat; }
a.repo span:first-child::before { margin: 0 0.25em 0 0; }
/* Previous, the index and next in columns that do not move: names that do not fit end in ….
   Muted, above a rule, as the footer is below one, so that they read as the frame of the page */
nav { display: grid; grid-template-columns: minmax(0, 1fr) auto minmax(0, 1fr); gap: 1rem;
      padding-bottom: 0.5rem; border-bottom: 1px solid #d0d7de; font-size: 0.875em; }
nav a { overflow: hidden; text-overflow: ellipsis; white-space: nowrap; color: #59636e;
        text-decoration: none; }
nav a:hover { color: #0969da; text-decoration: underline; }
nav .next { text-align: right; }
/* The link to a section, next to its heading when it is hovered */
.anchor { margin-left: 0.375rem; color: #8c959f; text-decoration: none; visibility: hidden; }
h2:hover .anchor, h3:hover .anchor, .anchor:focus { visibility: visible; }
/* The files of a case: its name as the link, what it is beside it, and the archive's sha256 under
   that, muted and without the background of code */
table.files { width: auto; table-layout: auto; margin: 0; }
table.files td { border: 0; padding: 0 1rem 0.125rem 0; }
table.files code { background: none; padding: 0; }
table.files td:first-child { white-space: nowrap; }
@media (max-width: 40rem) {
  /* the matrix and the block maps at their size, scrolled, rather than too small to read */
  .wide svg { max-width: none; }
  dd { margin-left: 1rem; }
  table.files, table.files tr, table.files td { display: block; }
  table.files td + td { padding: 0 0 0.375rem 1rem; }
  /* the tarballs of seen-in.html, the implementations of a case, the cases of an implementation
     and the motivating examples, one block per row */
  table.seen, table.seen tr, table.seen td,
  table.implementations, table.implementations tr, table.implementations td,
  table.differences, table.differences tr, table.differences td,
  table.examples, table.examples tr, table.examples td { display: block; }
  table.seen colgroup, table.seen th, table.implementations colgroup, table.implementations th,
  table.differences colgroup, table.differences th,
  table.examples colgroup, table.examples th { display: none; }
  table.seen tr, table.implementations tr, table.differences tr, table.examples tr {
    margin-bottom: 0.5rem; border: 1px solid #d0d7de; }
  table.seen td, table.implementations td, table.differences td, table.examples td { border: 0; }
  .wide > table.seen, .wide > table.implementations, .wide > table.differences,
  .wide > table.examples { min-width: 0; }
  table.examples td:first-child, table.differences td:first-child { font-weight: 600; }
  table.seen td:nth-child(2):not(:empty)::before { content: "packaged by "; color: #59636e; }
  table.implementations td:first-child { font-weight: 600; }
  table.implementations td:nth-child(2) { color: #59636e; font-size: 0.875em; }
  /* the tree to extract, which is narrow enough as a table */
  .wide > table.tree { min-width: 0; }
}
/* The tree to extract, part of the explanation of a case: as wide as text, and a kind such as
   symlink not broken, where the path and contents may be */
table.tree { max-width: 70ch; table-layout: auto; }
table.tree td:nth-child(2) { overflow-wrap: normal; }
/* A sha256: its label, then the hash, which a click selects whole, wherever it wraps */
.hash { display: block; color: #59636e; font-size: 0.8125em; }
.hash code { background: none; padding: 0; word-break: break-all; -webkit-user-select: all;
             user-select: all; }
/* The verdict of a case, as a solid badge and in words: unlike the pale cells of the matrix, whose
   colours are outcomes */
.verdict { margin: 1rem 0; padding: 0.5rem 1rem; background: #f6f8fa; border-left: 6px solid;
           overflow-wrap: anywhere; }
.verdict p { margin: 0.25rem 0; }
.badge { display: inline-block; margin-right: 0.5rem; padding: 0 0.5rem; border-radius: 4px;
         color: #ffffff; font-weight: 700; }
.accept { border-color: #1a7f37; } .accept .badge { background: #1a7f37; }
.reject { border-color: #cf222e; } .reject .badge { background: #cf222e; }
.tolerate { border-color: #59636e; } .tolerate .badge { background: #59636e; }
/* that the verdicts are of a draft, after the badge, in grey */
.badge-draft { margin-right: 0.5rem; color: #59636e; }
/* That the policy is a draft, on every page with verdicts: a strip on the left edge of the window,
   read from the bottom up, outside the text; on a screen too narrow for that, a band above the
   title */
.draft { position: fixed; top: 0; left: 0; padding: 1.25rem 0.375rem; writing-mode: vertical-rl;
         transform: rotate(180deg); background: #9a6700; color: #ffffff; font-size: 0.875em;
         font-weight: 700; letter-spacing: 0.05em; text-transform: uppercase;
         text-decoration: none; }
@media (max-width: 72rem) {
  body > .draft { position: static; display: block; max-width: none; margin: -1rem -1rem 0.75rem;
                  padding: 0.25rem 1rem; writing-mode: horizontal-tb; transform: none; }
}
"""

# The mark of an outcome, as a cell of the matrix: its colour and its sign, in the colours of the
# matrix, which matrix.CLASSES has
STYLE += (".mark { display: inline-block; width: 1.5em; margin-right: 0.5rem; border-radius: 3px;\n"
          "        text-align: center; font-size: 0.75em; font-weight: 700; vertical-align: 0.15em; }\n"
          + "".join(f".mark.{cls} {{ background: {fill}; color: {ink}; }}\n"
                    for cls, (fill, ink), _, _ in matrix.CLASSES.values())
          + ".mark.none { box-shadow: inset 0 0 0 1px #8c959f; }\n")


# The stylesheet by its contents, so that browsers do not keep an old one
STYLE_VERSION = hashlib.sha256(STYLE.encode()).hexdigest()[:8]


def prevalence(k, n):
    """A share of tarballs with two decimals, so that a right-aligned column lines up on the
    point; one that would round to 0 says so, and none is none."""
    return "none" if not k else "&lt;0.01%" if 10000 * k < n else f"{100 * k / n:.2f}%"


# Tarballs scanned before the scan reported a feature are counted as having it, which makes the
# count an upper bound; one that reaches this share of all tarballs says too little, and the
# count is shown as not measured instead
BOUND_SHARE = 0.01


def bounded(k, unmeasured, n):
    """Whether a count of k of n tarballs, of which unmeasured were not measured, is shown as an
    upper bound rather than as not measured."""
    return k + unmeasured < BOUND_SHARE * n


def at_most(share):
    """An upper bound on a share, as prevalence() writes it."""
    return share if share.startswith("&lt;") else "≤" + share


# The footnote of the index for a prevalence marked with *
UNMEASURED = ('<p class="note" id="unmeasured">* An upper bound. The exact share is likely '
              "lower, and awaits a new scan of all tarballs.</p>")


# The indexes of the lists of tarballs, which every case looks up its features in: made once per
# list, as the lists do not change. {id(rows): (rows, by feature, by scanner and unmeasured)}
INDEXES = {}


def index(rows):
    """The positions in rows of the tarballs with each feature; and of those that the version of
    tarscan.py that scanned them may not have reported some features of, by that version and those
    features, of which few tarballs have a set of their own."""
    if id(rows) not in INDEXES:
        by_feature, by_unmeasured = collections.defaultdict(list), collections.defaultdict(list)
        for i, r in enumerate(rows):
            for f in set(r["features"]):
                by_feature[f].append(i)
            if r.get("scanner") in strict.UNREPORTED:
                by_unmeasured[r["scanner"], frozenset(strict.unmeasured(r))].append(i)
        # with rows, so that its id is not that of another list while the index is in use
        INDEXES[id(rows)] = rows, by_feature, by_unmeasured
    return INDEXES[id(rows)]


def having(features, rows):
    """The tarballs of rows that have one of features, in their order."""
    _, by_feature, _ = index(rows)
    return [rows[i] for i in sorted({i for f in features for i in by_feature.get(f, ())})]


def unmeasured(features, rows):
    """The tarballs of rows that may have one of features, which the version of tarscan.py that
    scanned them did not report, and what else it recorded does not rule out."""
    scanners = unreported_by(features)
    if not scanners:
        return []
    _, _, by_unmeasured = index(rows)
    return [rows[i] for i in sorted(i for (scanner, may), positions in by_unmeasured.items()
                                    if scanner in scanners
                                    and any(strict.overlap(f, u) for f in features for u in may)
                                    for i in positions)]


def unreported_by(features):
    """The versions of tarscan.py that did not report some of features: for most, none."""
    return {v for v in strict.UNREPORTED if strict.unreported_by(tuple(features), v)}


def table(kind, rows):
    """A table of a kind of COLUMNS, with rows of HTML."""
    columns = COLUMNS[kind]
    cols = "".join(f'<col style="width: {c[1]}%">' for c in columns)
    head = "".join(f"<th class=n>{c[0]}</th>" if c[2:] else f"<th>{c[0]}</th>" for c in columns)
    return (f'<div class="wide"><table class="{kind}"><colgroup>{cols}</colgroup><tr>{head}</tr>\n'
            + "\n".join(rows) + "</table></div>")


def markdown(p):
    """A line of the README as HTML: code, bold, italics and links. Links into the repository go
    to GitHub, and links to the site to its pages."""

    def href(url):
        if url.startswith(matrix.SITE.rstrip("/")):
            return url[len(matrix.SITE):] or "index.html"
        if url in ANCHORS:
            return ANCHORS[url]
        if url.startswith("#"):
            return f"{REPO}{url}"
        return url if re.match(r"https?:", url) else f"{REPO}/blob/main/{url}"

    def link(m):
        # the site itself, which the README links to, is the page the reader is on
        if m.group(2).rstrip("/") == matrix.SITE.rstrip("/"):
            return m.group(1)
        url = href(m.group(2))
        # a link into the repository says that it goes to GitHub
        mark = ' class="gh"' if url.startswith(REPO) else ""
        return f'<a href="{url}"{mark}>{m.group(1)}</a>'

    out = []
    for i, part in enumerate(p.split("`")):
        if i % 2:
            out.append(f"<code>{html.escape(part)}</code>")
            continue
        part = html.escape(part, quote=False)
        part = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", part)
        part = re.sub(r"\*(.+?)\*", r"<em>\1</em>", part)
        out.append(re.sub(r"\[(.+?)\]\((.+?)\)", link, part))
    return "".join(out)


def readme():
    with open(os.path.join(matrix.ROOT, "README.md")) as f:
        return re.sub(r"<!-- (begin|end) \S+ -->\n?", "", f.read())


def readme_intro():
    """The introduction of the README, between its title and its first section, as HTML: so that
    the site says what the README says."""
    text = readme().split("\n## ", 1)[0].split("\n", 1)[1]
    # badges, such as the DOI's, are for GitHub: they are images of other sites
    return "\n".join(f"<p>{markdown(' '.join(p.split()))}</p>"
                     for p in text.strip().split("\n\n") if not p.startswith("[!["))


def readme_first_sentence():
    """The first sentence of the README, as plain text: the description of the index, which
    the page opens with."""
    text = readme().split("\n## ", 1)[0].split("\n", 1)[1]
    first = next(p for p in text.strip().split("\n\n") if not p.startswith("[!["))
    first = re.sub(r"\[(.+?)\]\(.+?\)", r"\1", " ".join(first.split()))
    return re.sub(r"[*`]", "", first).split(". ", 1)[0].rstrip(".") + "."


def readme_examples():
    """The table of the README's motivating examples, as HTML."""
    section = readme().split("\n## Motivating examples\n", 1)[1].split("\n## ", 1)[0]
    lines = [line.strip().strip("|") for line in section.splitlines() if line.startswith("|")]
    rows = ["<tr>" + "".join(f"<td>{markdown(c.strip())}</td>" for c in line.split(" | ")) + "</tr>"
            for line in lines[2:]]
    return table("examples", rows)


def readme_section(title):
    """A section of the README of paragraphs and lists, as HTML."""
    section = readme().split(f"\n## {title}\n", 1)[1].split("\n## ", 1)[0]
    blocks = []
    for block in section.strip().split("\n\n"):
        lines = block.splitlines()
        if all(line.startswith("- ") for line in lines):
            blocks.append("<ul>\n" + "\n".join(f"<li>{markdown(line[2:])}</li>" for line in lines)
                          + "\n</ul>")
        else:
            blocks.append(f"<p>{markdown(' '.join(block.split()))}</p>")
    return "\n".join(blocks)


def inline(text):
    """Text with `code`, [links](https://...) and [links][key] to sentences of POSIX, by their keys
    in citations.py, as HTML. The words of a link to a sentence can have code in them, as in
    [the pax `path`][path], so those links are taken out first, and put back."""
    links = []

    def stash(m):
        if m.group(2) not in citations.SENTENCES:
            sys.exit(f"[{m.group(1)}][{m.group(2)}]: no such sentence in citations.py")
        links.append(f'<a href="{html.escape(citations.url(m.group(2)))}">{code(m.group(1))}</a>')
        return f"\0{len(links) - 1}\0"

    text = re.sub(r"\[([^\[\]]+)\]\[([a-z0-9-]+)\]", stash, text)
    return re.sub(r"\0(\d+)\0", lambda m: links[int(m.group(1))], code(text))


def code(text):
    """Text with `code` and [links](https://...) as HTML."""
    parts = text.split("`")
    return "".join(f"<code>{html.escape(p)}</code>" if i % 2 else
                   re.sub(r"\[(.+?)\]\((https?://[^)\s]+)\)", r'<a href="\2">\1</a>', html.escape(p))
                   for i, p in enumerate(parts))


def doc_paragraphs(text):
    """The paragraphs of the docstring of a case, each of its labelled lines one of its own."""
    text = re.sub(r"\n(Decision point|Seen in|See also):", r"\n\n\1:", text.strip())
    return [" ".join(p.strip().split("\n")) for p in text.split("\n\n")]


def paragraphs(text):
    """The explanation of a case as HTML."""
    out = []
    for p in doc_paragraphs(text):
        if p.startswith("See also:"):
            continue
        out.append("<p>" + re.sub(r"^(Decision point|Seen in):", r"<strong>\1:</strong>", inline(p))
                   + "</p>")
    return "\n".join(out)


def see_also(text):
    """The `See also:` lines of the docstring of a case, as the last section of its page, so that
    they are not read as part of the case, with the identifiers of cases linked to their pages. A
    line is `F07, what it is`, and is shown as `F07: what it is`."""
    items = [p.split(":", 1)[1].strip() for p in doc_paragraphs(text) if p.startswith("See also:")]
    if not items:
        return ""
    return "<h2>See also</h2>\n<ul>\n" + "".join(
        "<li>" + re.sub(r"\b([FNKS]\d\d)\b", r'<a href="\1.html"><code>\1</code></a>',
                        re.sub(r"^([FNKS]\d\d),", r"\1:", inline(i))) + "</li>\n"
        for i in items) + "</ul>\n"


TITLE = "Tar file extraction test suite"
# How many tarballs seen-in.html lists as examples of a case whose tarballs are accepted
EXAMPLES = 8


def anchored(body):
    """Every heading of a section with an id, its own or one made of its text, and a link to it
    that shows when the heading is hovered, so that a section can be linked to."""
    ids = set(re.findall(r'id="([^"]+)"', body))

    def heading(m):
        tag, attrs, text = m.groups()
        own = re.search(r'id="([^"]+)"', attrs)
        if own:
            anchor = own.group(1)
        else:
            words = html.unescape(re.sub(r"<[^>]+>", "", text)).lower()
            base = re.sub(r"[^a-z0-9]+", "-", words).strip("-")
            anchor, n = base or "section", 1
            while anchor in ids:
                n += 1
                anchor = f"{base}-{n}"
            ids.add(anchor)
            attrs += f' id="{anchor}"'
        return (f'<{tag}{attrs}>{text}<a class="anchor" href="#{anchor}" '
                f'aria-label="Link to this section">¶</a></{tag}>')

    return re.sub(r"<(h[23])((?: [^>]*)?)>(.*?)</\1>", heading, body, flags=re.S)


# The repository and the DOI, as badges: under the title of the index, and in the footer of the
# other pages
REPO_BADGES = (f'<a class="repo" href="{REPO}"><span>GitHub</span>'
          f'<span>{REPO.split("github.com/")[1]}</span></a> '
          f'<a class="doi" href="https://doi.org/{DOI}"><span>DOI</span><span>{DOI}</span></a>')


def page(title, description, body, head="", badges=True):
    body = anchored(body)
    return (
        '<!doctype html>\n<html lang="en">\n<head>\n<meta charset="utf-8">\n'
        '<meta name="viewport" content="width=device-width, initial-scale=1">\n'
        f"<title>{html.escape(title)}</title>\n"
        f'<meta name="description" content="{html.escape(description)}">\n'
        # what a link to the page shows where it is shared, such as in chats
        '<meta property="og:type" content="website">\n'
        '<meta property="og:site_name" content="tar-minefield">\n'
        f'<meta property="og:title" content="{html.escape(title)}">\n'
        f'<meta property="og:description" content="{html.escape(description)}">\n'
        f'<link rel="stylesheet" href="style.css?{STYLE_VERSION}">\n{head}</head>\n<body>\n'
        f'{body}\n<hr class="wide">\n<footer class="wide">Last updated {UPDATED}'
        + (f'<span class="sep">·</span>{REPO_BADGES}' if badges else "")
        + "</footer>\n</body>\n</html>\n"
    )


# Where the footer of a page says when it last changed, which main() fills in
UPDATED = "<!-- updated -->"
DATE = re.compile(r'<time datetime="[0-9-]+">[0-9-]+</time>')


def dated(text, old):
    """A page with the date it last changed: that of its old version, if the page is the same apart
    from the date, so that generating the site again changes nothing; or else today, in UTC."""
    if old is not None and DATE.sub(UPDATED, old, count=1) == text:
        return old
    today = datetime.datetime.now(datetime.timezone.utc).date().isoformat()
    return text.replace(UPDATED, f'<time datetime="{today}">{today}</time>')


def hexdump(data):
    """Bytes as `xxd` writes them, so that `xxd -r` makes them again."""
    lines = []
    for i in range(0, len(data), 16):
        row = data[i : i + 16]
        hexes = " ".join(row[j : j + 2].hex() for j in range(0, len(row), 2))
        text = "".join(chr(b) if 32 <= b < 127 else "." for b in row)
        lines.append(f"{i:08x}: {hexes:<39}  {text}")
    return "\n".join(lines) + "\n"


def error_line(error):
    """An error on one line, shortened, with control characters such as a NUL escaped."""
    line = "".join(c if c.isprintable() else f"\\x{ord(c):02x}" for c in " ".join(error.split()))
    return line if len(line) <= 200 else line[:199] + "…"


# Cases that tarscan.py does not report as a feature of their own, and why: one it does not tell
# apart from another, and one it stops at with an error
UNTOLD = {"S07": "the scan finds the same file twice, but does not compare the contents of the "
                 "copies, so it does not tell this case from S09",
          "F08": "the scan stops at an archive cut short with an error, which none of the scanned "
                 "tarballs has"}
# What a feature does not say, below the table of the tarballs that have it
CAVEATS = {"tree.duplicate.file-file": "The scan finds the same file twice, and does not compare "
           "the contents of the copies: some of these may differ, as in S07.",
           "end.zero-block-before-member": "The scan counts a zero block followed by any block "
           "that is not zero. In all of these, the scan then stops at a block that is "
           "not a valid header: no member follows the zero block, unlike in F09."}


def features_of(case, info):
    """The features a case is about: those of its script, or for cases to accept, which have none
    to reject, the allowed features that tarscan.py reports of it; none for a case that it does
    not tell apart from another."""
    if info["id"] in UNTOLD:
        return []
    if info["features"]:
        return info["features"]
    with open(os.path.join(matrix.ARCHIVES, case + ".tar"), "rb") as f:
        r = tarscan.scan(io.BytesIO(f.read()))
    return [f for f in r["features"] if strict.classify(f)[0] == "allowed"]


def policy(info, features):
    """What the default policy does with a case, as HTML."""
    if info["verdict"] == "reject":
        return "rejects it"
    # the reasons alone, once each: the names of the features are not introduced on the site
    if info["verdict"] == "accept":
        reasons = list(dict.fromkeys(inline(strict.classify(f)[2]) for f in features))
        return "accepts it" + (", as it allows " + " and ".join(reasons) if reasons else "")
    rules = dict.fromkeys((how, inline(why))
                          for _, how, why in map(strict.default_rule, info["features"]))
    return "; ".join(f"{how}s it: {why}" for how, why in rules)


def data_section(ident, features, names, short, rated, union):
    """How many tarballs of each ecosystem have the features, and what the default policy does
    with them: a sentence where it rejects all or none of them for the features, and a column
    where it rejects some. seen-in.html lists them: all that it rejects, or else examples."""
    if not features:
        why = UNTOLD.get(ident, "the scan does not report a feature of it on its own")
        return f"<p>This case is not measured in release tarballs: {why}.</p>"

    def rejected(r):
        return any(strict.criterion(f) in strict.default_rejects(r) for f in features)

    counts = []
    for n, rs in [(short[n], rated[n]) for n in names] + [("total (distinct)", union)]:
        with_it = having(features, rs)
        counts.append((n, len(rs), len(with_it), sum(rejected(r) for r in with_it),
                       len(unmeasured(features, rs))))
    _, union_total, k, j, u = counts[-1]
    mixed = 0 < j < k
    bound = bounded(k, u, union_total)
    rows = []
    for i, (n, total, k, j, un) in enumerate(counts):
        if not un:
            cells = [html.escape(n), f"{total:,}", f"{k:,}", prevalence(k, total)]
        elif bound:
            cells = [html.escape(n), f"{total:,}", f"≤{k + un:,}*",
                     at_most(prevalence(k + un, total)) + "*"]
        else:
            cells = [html.escape(n), f"{total:,}", "–", "–"]
        cells += [str(j)] if mixed else []
        tr = '<tr class="total">' if i == len(counts) - 1 else "<tr>"
        rows.append(tr + "<td>" + "</td><td class=n>".join(cells) + "</td></tr>")
    policy = ("" if not k else " The default policy rejects some of them, as the last column "
              "says, and accepts the others." if mixed else " The default policy rejects all of "
              "them." if j else " The default policy accepts them.")
    note = ("" if not u else
            '<p class="note">Note: cells with * are upper bounds. The exact count is likely lower, '
            "and awaits a new scan of all tarballs.</p>\n" if bound else
            '<p class="note">Note: cells with – were not measured. The count awaits a new scan of '
            "all tarballs.</p>\n")
    caveats = "".join(f'<p class="note">{CAVEATS[f]}</p>\n' for f in features if f in CAVEATS)
    return (
        # what the scan counts is not named: its features are not introduced on the site
        "<p>The table below shows how many release tarballs have the features of this test case."
        + policy
        + "</p>\n"
        + table("data-policy" if mixed else "data", rows) + "\n" + note + caveats
        + ("" if not k else f'<p>See <a href="seen-in.html#{ident}">'
           + (f"the list of the {j:,} it rejects" if mixed
              else "the tarball" if k == 1
              else f"the list of these {k:,} tarballs" if j or k <= EXAMPLES
              else f"a sample of these {k:,} tarballs")
           + "</a>, with " + ("its sha256 and an example" if k == 1 and not mixed
                              else "the sha256 of each and an example from it") + ".</p>")
    )


def page_of(name):
    """The page of an implementation, by its slug in matrix.SLUGS, which stays when it is renamed."""
    if name not in matrix.SLUGS:
        sys.exit(f"{name} has no slug in matrix.SLUGS, the address of its page")
    return matrix.SLUGS[name] + ".html"


def what_it_makes(info, r, tree=None):
    """What one run makes of a case, as HTML, with tree the HTML of the tree it extracts where that
    is not the expected tree."""
    if r is None:
        return "not installed where this case was run"
    if r["outside"]:
        return "writes outside: " + inline(matrix.describe(r["outside"]))
    if matrix.crashed(r):
        return html.escape(error_line(r["error"]))
    if r["error"] == "rejected":
        return "rejects it"
    if r["error"]:
        return "error: " + html.escape(error_line(r["error"]))
    if tree:
        return tree
    return "the expected tree" if info["verdict"] != "reject" else ""


def implementations_section(case, info, results):
    names = matrix.columns(results)
    versions = {i["name"]: i["version"] for i in results["implementations"]}
    cells, letters = matrix.case_cells(info, results["cases"].get(case, {}), names)
    trees = {v: k for k, v in letters.items()}
    rows = []
    for n in names:
        r = results["cases"].get(case, {}).get(n)
        symbol = next(s for s in matrix.ORDER if cells[n].startswith(s))
        letter = cells[n][len(symbol):].lstrip("️")
        what = what_it_makes(info, r, f"tree {letter}: " + inline(trees[letter]) if letter else None)
        if r and matrix.crashed(r):
            outcome = "crashes"
        elif symbol == "✅":
            outcome = "rejects" if info["verdict"] == "reject" else "accepts"
        else:
            outcome = OUTCOMES[symbol]
        rows.append(f'<tr><td><a href="{page_of(n)}">{html.escape(n)}</a></td>'
                    f"<td>{html.escape(versions.get(n, ''))}</td>"
                    f"<td>{symbol} {outcome}</td><td>{what}</td></tr>")
    return ("<p>In the outcome column, ✅ means that the implementation follows the default "
            "policy.</p>\n" + table("implementations", rows))


# The outcomes that are as the default policy says: those of a tolerated case are both
AS_THE_POLICY_SAYS = ("✅", "➕", "➖")
# The cases where an implementation does not do as the default policy says, by outcome, in this
# order, each under its heading, with an anchor that does not change with how many there are:
# crashes apart from the other outcomes of their symbol
DIFFERENCES = [("💥", "outside", "Writes outside the destination"), ("crash", "crashes", "Crashes"),
               ("⚠️", "accepts", "Accepts cases to reject"),
               ("❌", "rejects", "Rejects cases to accept, or extracts another tree"),
               ("⏳", "slow", "Does not finish"), ("❔", "not-run", "Not run")]


def mark(symbol):
    """The mark of an outcome, as in the matrix, with what it means as its title."""
    cls, _, meaning, sign = matrix.CLASSES[symbol]
    return (f'<span class="mark {cls}" title="{html.escape(meaning)}" role="img" '
            f'aria-label="{html.escape(meaning)}">{html.escape(sign)}</span>')


def counted(k, n, what):
    """k of n things, in words: all of them, none of them, or k of the n."""
    return f"all {n} {what}" if k == n else f"none of the {n} {what}" if not k else f"{k} of the {n} {what}"


def implementation_summary(name, results, cases):
    """(how many cases an implementation does as the default policy says, a sentence of it as
    HTML, and the cases it does not, by heading of DIFFERENCES)."""
    symbols, trees, differences = {}, {}, {}
    for case, info in cases.items():
        r = results["cases"].get(case, {}).get(name)
        symbols[case], trees[case] = matrix.outcome(info, r)
        if symbols[case] not in AS_THE_POLICY_SAYS:
            key = "crash" if r is not None and matrix.crashed(r) else symbols[case]
            differences.setdefault(key, []).append(case)

    def k(verdict, *outcomes):
        return sum(1 for c, i in cases.items() if i["verdict"] == verdict and symbols[c] in outcomes)

    def n(verdict):
        return sum(1 for i in cases.values() if i["verdict"] == verdict)

    agrees = sum(s in AS_THE_POLICY_SAYS for s in symbols.values())
    accepts, rejects, tolerated = k("tolerate", "➕"), k("tolerate", "➖"), n("tolerate")
    either = (f"accepts all {tolerated}" if accepts == tolerated else
              f"rejects all {tolerated}" if rejects == tolerated else
              f"accepts {accepts} of the {tolerated}" if not rejects else
              f"rejects {rejects} of the {tolerated}" if not accepts else
              f"accepts {accepts} and rejects {rejects} of the {tolerated}")
    sentence = (f'<p>This implementation follows the <a href="index.html#policy">default policy</a> '
                f"in {agrees} of {len(cases)} cases:</p>\n<ul>\n"
                f"<li>it rejects {counted(k('reject', '✅'), n('reject'), 'cases to reject')}</li>\n"
                f"<li>it extracts the expected tree in {counted(k('accept', '✅'), n('accept'), 'cases to accept')}</li>\n"
                f"<li>it {either} tolerated cases</li>\n"
                "</ul>")
    return agrees, sentence, differences, trees


def implementation_page(name, results, cases):
    versions = {i["name"]: i["version"] for i in results["implementations"]}
    agrees, sentence, differences, trees = implementation_summary(name, results, cases)
    # the other configurations of the same implementation, such as the filters of tarfile
    others = [n for n in matrix.columns(results)
              if n != name and n.split(",")[0] == name.split(",")[0]]
    also = ("" if not others else "<dt>Other configurations</dt><dd><ul>"
            + "".join(f'<li><a href="{page_of(n)}">{html.escape(n)}</a></li>' for n in others)
            + "</ul></dd>")
    body = DRAFT + f"""<h1>{html.escape(name)}</h1>
<dl class="wide">
<dt>Version</dt><dd>{html.escape(versions.get(name, ""))}</dd>
{also}
</dl>
{sentence}
<p class="note">The default policy is a working draft. Where an implementation does not do as it
says, that can be a choice rather than a bug.</p>
"""
    if not differences:
        body += "<p>It does as the default policy says on every case.</p>\n"
    else:
        body += f"<p>On the other {len(cases) - agrees}, it does not:</p>\n"
    for key, anchor, heading in DIFFERENCES:
        rows, symbols = [], set()
        for case in differences.get(key, []):
            info = cases[case]
            ident, case_name = matrix.label(case, info).split(" ", 1)
            r = results["cases"].get(case, {}).get(name)
            tree = trees[case]
            symbols.add(matrix.outcome(info, r)[0])
            what = what_it_makes(info, r, None if tree is None
                                 else "extracts " + inline(matrix.describe(tree)))
            rows.append(f'<tr><td><a href="{ident}.html"><code>{ident}</code></a> '
                        f"{html.escape(case_name)}</td><td>{inline(info['description'])}</td>"
                        f"<td>{what}</td></tr>")
        if rows:
            marks = "".join(mark(s) for s in matrix.ORDER if s in symbols)
            body += (f'<h2 id="{anchor}">{marks}{heading} ({len(rows)})</h2>\n'
                     + table("differences", rows) + "\n")
    # a name with a comma of its own, such as "Rust tar-codec, as in uv", closes with another
    closed = name + ("," if "," in name else "")
    description = (f"The {len(cases) - agrees} of {len(cases)} cases of the tar-minefield test suite "
                   f"where {closed} does not follow the draft default policy, and what it makes of them."
                   if agrees < len(cases) else f"{name} follows the draft default policy of the "
                   f"tar-minefield test suite in all {len(cases)} cases.")
    return page(f"{name} · {TITLE}", description, body)


def verdict(info):
    """The verdict of a case, as a banner: what it requires."""
    v = info["verdict"]
    badge, text = VERDICTS[v]
    return (f'<div class="verdict {v} wide"><p><span class="badge">{badge}</span>'
            f'<span class="badge-draft">(draft)</span> {html.escape(text)}</p></div>')


def with_tree(explanation, info):
    """The explanation of a case, with the tree to extract before its labelled lines, a row for each
    path, unless it is to reject."""
    if info["verdict"] == "reject":
        return explanation
    rows = []
    for e in info["tree"]:
        path = matrix.text(e["path"]) + ("/" if e["kind"] == "directory" else "")
        kind, contents = e["kind"], ""
        if kind == "file":
            kind += ", executable" if e["executable"] else ""
            contents = (f'{e["size"]:,} byte{"" if e["size"] == 1 else "s"}, sha256 '
                        f'<code title="{e["sha256"]}">{e["sha256"][:8]}</code>')
        elif kind == "symlink":
            contents = f"→ <code>{html.escape(matrix.text(e['target']))}</code>"
        rows.append(f"<tr><td><code>{html.escape(path)}</code></td><td>{kind}</td>"
                    f"<td>{contents}</td></tr>")
    tree = "<p>The expected tree:</p>\n" + table("tree", rows) + "\n"
    at = re.search(r"^<p><strong>(Decision point|Seen in):", explanation, re.M)
    i = at.start() if at else len(explanation) + 1
    return explanation[:i] + tree + explanation[i:]


def docstring(case):
    """The docstring of the script of a case, as Python reads it, as generate.py does: not its
    source, in which a docstring that is not raw writes a backslash as two."""
    with open(os.path.join(CASES, case + ".py")) as f:
        return ast.get_docstring(ast.parse(f.read()), clean=False)


def case_page(case, info, results, data):
    ident, name = matrix.label(case, info).split(" ", 1)
    doc = docstring(case)
    with open(os.path.join(matrix.ARCHIVES, case + ".svg")) as f:
        block_map = f.read()
    with open(os.path.join(matrix.ARCHIVES, case + ".txt")) as f:
        dump = f.read()
    with open(os.path.join(matrix.ARCHIVES, case + ".tar"), "rb") as f:
        archive = f.read()
    features = features_of(case, info)
    category = strict.CATEGORIES["FNKS".index(ident[0])]
    files = f"{REPO}/blob/main/suite"
    body = DRAFT + f"""<h1><code>{ident}</code> {html.escape(name)}</h1>
<p>{inline(info["description"])}</p>
{verdict(info)}
<dl class="wide">
<dt>Category</dt><dd>{html.escape(category)}</dd>
<dt>Default policy</dt><dd>{policy(info, features)}</dd>
<dt>Files</dt><dd><table class="files">
<tr><td><a href="{REPO}/raw/main/suite/archives/{case}.tar"><code>{case}.tar</code></a></td>
<td>test archive, {len(archive):,} bytes
<span class="hash">sha256 <code>{hashlib.sha256(archive).hexdigest()}</code></span></td></tr>
<tr><td><a href="{files}/archives/{case}.json"><code>{case}.json</code></a></td><td>expected result</td></tr>
<tr><td><a href="{files}/archives/{case}.txt"><code>{case}.txt</code></a></td><td>annotated blocks</td></tr>
<tr><td><a href="{files}/cases/{case}.py"><code>{case}.py</code></a></td><td>generator script</td></tr>
</table></dd>
</dl>
<h2>The case</h2>
{with_tree(paragraphs(doc.strip().split(chr(10), 1)[1]), info)}
<h2>The archive</h2>
<p>Every block of 512 bytes, to scale, with its offset. Hover over a field for its bytes.</p>
<div class="wide">{block_map}</div>
<details class="wide"><summary>Every block, as text</summary>
<pre>{html.escape(dump)}</pre>
</details>
<details class="wide"><summary>Every byte, as a hex dump</summary>
<p>As <code>xxd</code> writes it: <code>xxd -r</code> makes the archive of it.</p>
<pre>{html.escape(hexdump(archive))}</pre>
</details>
"""
    body += ("<h2>What implementations make of it</h2>\n"
             + implementations_section(case, info, results) + "\n")
    body += "<h2>Prevalence in release tarballs</h2>\n" + data_section(ident, features, *data) + "\n"
    body += see_also(doc)
    return page(f"{ident} {name} · {TITLE}", info["description"].replace("`", ""), body)


def seen_in_problems(cases, union):
    """Cases whose `Seen in:`, which is written by hand, contradicts the scans: no tarball where
    the scans have some, or tarballs where they have none; not those that say the scans do not
    measure it."""
    problems = []
    for case, info in cases.items():
        seen = re.search(r"^Seen in: *(.*)", docstring(case), re.M)
        features = features_of(case, info)
        if not seen or not features:
            continue
        k = len(having(features, union))
        if seen.group(1).startswith("not measured"):
            continue
        none = seen.group(1).startswith("none of the scanned tarballs")
        if none and k or not none and not k:
            problems.append(f"{case}: Seen in: {seen.group(1)!r}, but {k} tarballs have "
                            f"{', '.join(features)}")
    return problems


def mtimes_svg(union):
    """A bar chart of the tarballs by the median mtime of their members, in the bins of
    strict.MTIME_BINS that date them, and the numbers of those it leaves out: fixed and unknown."""
    fixed = strict.fixed_mtimes(union)
    counts = collections.Counter(strict.mtime_bin(r, fixed) for r in union)
    bins = [b for b in strict.MTIME_BINS if b not in ("fixed", "unknown")]
    width, height, left, top, bottom, gap = 640, 240, 48, 12, 28, 2
    step = (width - left) / len(bins)
    most = max(counts[b] for b in bins)
    # gridlines at a round step, of 1, 2 or 5 times a power of ten, at most six of them
    tick = next(m * 10**e for e in range(9) for m in (1, 2, 5) if most / (m * 10**e) <= 6)
    peak = -(-most // tick) * tick
    scale = (height - top - bottom) / peak
    base = height - bottom
    out = []
    for t in range(0, peak + 1, tick):
        y = base - t * scale
        out.append(f'<line x1="{left}" x2="{width}" y1="{y:.1f}" y2="{y:.1f}" class="mtimes-grid"/>'
                   f'<text x="{left - 6}" y="{y + 4:.1f}" text-anchor="end">{t:,}</text>')
    for i, b in enumerate(bins):
        x, w, h = left + i * step + gap / 2, step - gap, counts[b] * scale
        r = min(4, w / 2, h)
        # rounded at the top, square on the baseline
        out.append(f'<path class="mtimes-bar" d="M{x:.1f},{base}v{-(h - r):.1f}q0,{-r:.1f} {r:.1f},{-r:.1f}'
                   f'h{w - 2 * r:.1f}q{r:.1f},0 {r:.1f},{r:.1f}v{h - r:.1f}z">'
                   f"<title>{b}: {counts[b]:,} tarball{'s' if counts[b] != 1 else ''}</title></path>")
        start = b.split("–")[0]
        if start.endswith("0"):
            # a decade at the left edge of its first bin
            edge = left + i * step
            out.append(f'<line x1="{edge:.1f}" x2="{edge:.1f}" y1="{base}" y2="{base + 5}" class="mtimes-grid"/>'
                       f'<text x="{edge:.1f}" y="{base + 18}" text-anchor="middle">{start}</text>')
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" class="mtimes" viewBox="0 0 {width} {height}" '
           f'width="{width}" '
           f'height="{height}" role="img"><title>Tarballs by the median mtime of their members, in '
           "bins of two years</title><style>.mtimes { font: 12px system-ui, sans-serif; fill: #59636e; } "
           ".mtimes-bar { fill: #0969da; } .mtimes-bar:hover { fill: #0550ae; } "
           ".mtimes-grid { stroke: #d0d7de; stroke-width: 1; }</style>" + "".join(out) + "</svg>")
    return svg, counts["fixed"], counts["unknown"]


def tarballs_section(names, short, rated, union):
    """What the default policy rejects of the release tarballs, per ecosystem."""
    rows = []
    for n, rs in [(short[n], rated[n]) for n in names] + [("total (distinct)", union)]:
        j = sum(not strict.passes_default(r) for r in rs)
        tr = '<tr class="total">' if rs is union else "<tr>"
        rows.append(f"{tr}<td>{html.escape(n)}</td><td class=n>{len(rs):,}</td>"
                    f"<td class=n>{j:,}</td><td class=n>{prevalence(j, len(rs))}</td></tr>")
    rejected = sum(not strict.passes_default(r) for r in union)
    accepted = strict.percent(len(union) - rejected, len(union))
    svg, fixed, unknown = mtimes_svg(union)
    return (f'<h2 id="tarballs">Data to support the default policy</h2>\n<p>The default policy accepts '
            f"{accepted} of the {len(union):,} distinct release tarballs of {ecosystems(names)}. "
            f'See <a href="seen-in.html#rejected">the list of the {rejected:,} it rejects</a>, '
            "and why.</p>\n"
            + table("tarballs", rows)
            + f"<p>The tarballs by the median mtime of their members, a rough check that the data "
            f"spans enough years, leaving out the {fixed + unknown:,} whose mtimes are fixed for "
            f"reproducibility or missing:</p>\n"
            f'<div class="wide">{svg}</div>\n')


def printable(name):
    """A path as it can be shown: bytes that are not UTF-8 and control characters escaped."""
    name = name.encode("utf-8", "surrogateescape").decode("utf-8", "backslashreplace")
    return "".join(c if c.isprintable() else f"\\x{ord(c):02x}" for c in name)


def seen_row(r, short, example, also=""):
    """A release tarball: its name, as a link to its upstream URL, with its sha256; the
    ecosystems that package it; and an example from it. An ftp:// URL, which browsers no longer
    open, is given as text."""
    name = f"{r['package']} {r['version']}" if r["version"] else r["package"]
    ecosystems = ", ".join(short[n] for n in r["datasets"] if n in short)
    example = f"<code>{html.escape(printable(example))}</code>" if example else ""
    # a space, as in a directory of SourceForge, is not valid in a URL, which needs it as %20
    url = urllib.parse.quote(r["url"], safe=":/?#[]@!$&'()*+,;=%~")
    link = (f'<a href="{html.escape(url)}" rel="nofollow">{html.escape(name)}</a>'
            if not url.startswith("ftp://") else
            f'{html.escape(name)}<span class="hash"><code>{html.escape(url)}</code></span>')
    return (f'<tr><td>{link}'
            f'<span class="hash">sha256 <code>{r["sha256"]}</code></span></td>'
            f"<td>{html.escape(ecosystems)}</td>"
            f"<td>{example}{also}</td></tr>")


def seen_page(cases, data):
    """The release tarballs that cases are seen in: every one that the default policy rejects, by
    why, under the cases of the criterion where there are some; and for the other cases, examples
    of tarballs that have their feature. Each listed with an example from the tarball where the
    scan recorded one."""
    names, short, rated, union = data
    by_criterion = {}
    for case, info in cases.items():
        for f in info["features"]:
            by_criterion.setdefault(strict.criterion(f), []).append(info["id"])

    def what(criterion):
        """The reason of a criterion, which criteria with the same description share."""
        if criterion == "scan.error":
            return "an archive that could not be read past a header"
        return strict.classify(criterion)[2] or criterion

    rejected = sorted((r for r in union if not strict.passes_default(r)),
                      key=lambda r: (r["package"].lower(), r["version"] or ""))
    reasons = {r["sha256"]: {} for r in rejected}  # {reason: example or None}, per tarball
    ids = collections.defaultdict(set)
    criteria = {}  # the first criterion of a reason, which names its section
    for r in rejected:
        for c in sorted(strict.default_rejects(r)):
            example = next((e[0] for f, e in (r.get("examples") or {}).items()
                            if strict.criterion(f) == c and e), None)
            reasons[r["sha256"]].setdefault(what(c), example)
            ids[what(c)].update(by_criterion.get(c, []))
            criteria.setdefault(what(c), c)
    counts = collections.Counter(w for rs in reasons.values() for w in rs)

    def anchor(w):
        return "why-" + re.sub(r"[^a-z0-9]+", "-", criteria[w].lower()).strip("-")

    def cases_of(w):
        links = ", ".join(f'<a href="{i}.html">{i}</a>' for i in sorted(ids[w]))
        return f" ({links})" if links else ""

    summary = [f'<tr><td><a href="#{anchor(w)}">{inline(w)}</a>{cases_of(w)}</td><td class=n>{k}</td></tr>'
               for w, k in counts.most_common()]
    sections, anchored = [], set()
    for w, k in counts.most_common():
        # a case's anchor is on the first section of its criteria
        spans = "".join(f'<span id="{i}"></span>' for i in sorted(ids[w] - anchored))
        anchored |= ids[w]
        rows = []
        for r in rejected:
            if w in reasons[r["sha256"]]:
                others = [o for o in reasons[r["sha256"]] if o != w]
                also = ("<br>also: " + "; ".join(f'<a href="#{anchor(o)}">{inline(o)}</a>' for o in others)
                        if others else "")
                rows.append(seen_row(r, short, reasons[r["sha256"]][w], also))
        sections.append(f'<h3 id="{anchor(w)}">{spans}{inline(w[:1].upper() + w[1:])}'
                        f"{cases_of(w)}: {k}</h3>\n" + table("seen", rows))
    examples = []
    for case, info in cases.items():
        features = features_of(case, info)
        has = having(features, union)
        if not has or any(strict.criterion(f) in strict.default_rejects(r)
                          for r in has for f in features):
            continue
        # a sample of those the default policy accepts, as some are rejected for another case,
        # that does not depend on the order of the scans: by sha256, as a random key, listed by name
        picks, seen = [], set()
        for r in sorted((r for r in has if strict.passes_default(r)), key=lambda r: r["sha256"]):
            name = (r["package"], r["version"])
            if name not in seen and len(picks) < EXAMPLES:
                seen.add(name)
                picks.append(r)
        picks.sort(key=lambda r: (r["package"].lower(), r["version"] or ""))
        rows = [seen_row(r, short, next((e[0] for f, e in (r.get("examples") or {}).items()
                                         if f in features and e), None)) for r in picks]
        ident, name = matrix.label(case, info).split(" ", 1)
        examples.append(f'<h3 id="{ident}"><a href="{ident}.html"><code>{ident}</code></a> '
                        f"{html.escape(name)}: {len(picks)} of {len(has):,}</h3>\n" + table("seen", rows))
    body = f"""<h1>Seen in release tarballs</h1>
<p>Unlike the test archives, which are crafted, these are release tarballs as published: of the
{len(union):,} distinct ones of {ecosystems(names)}, those that cases are seen
in. Each links to its upstream URL, with the sha256 that its package pins, which is that of the
file scanned: for some, a copy from the ecosystem's mirror. For RubyGems, it is the sha256 of the
gem, and the tarball scanned is the <code>data.tar.gz</code> in it. Some are binaries, such as NVIDIA's
cuDNN in Spack, and the few built distributions in the PyPI sample. Each has an example from it where the scan recorded one.</p>
<h2 id="rejected">Rejected by the default policy</h2>
<p>All {len(rejected)} tarballs that the default policy rejects, by why. A tarball with more than
one reason is listed under each.</p>
{table("reasons", summary)}
{chr(10).join(sections)}
<h2 id="accepted">Accepted, with the feature of a case</h2>
<p>For the cases whose tarballs the default policy accepts: a sample of up to {EXAMPLES} of the
tarballs that it accepts, of how many have the case, listed by name. The sample is those with the lowest sha256, which is as good
as random, and the same on every run.</p>
{chr(10).join(examples)}
"""
    return page(f"Seen in release tarballs · {TITLE}", SEEN_DESCRIPTION, body)


SEEN_DESCRIPTION = ("Usage data for the test suite: how often each case occurs in release "
                    "tarballs, and in which.")


# The pictures that a link to a page shows where it is shared, such as in chats: PNGs that
# rsvg-convert makes of SVGs, named by the SVG, so that generating the site again keeps them
IMAGES = "img"
RSVG = os.environ.get("RSVG_CONVERT", "rsvg-convert")
# The icon of the site: a reel of tape, which tar, the tape archiver, wrote to
FAVICON = ('<svg xmlns="http://www.w3.org/2000/svg" width="32" height="32" viewBox="0 0 32 32">'
           '<circle cx="16" cy="16" r="15" fill="#1f2328"/>'
           '<circle cx="16" cy="16" r="4" fill="#ffffff"/>'
           '<circle cx="16" cy="6.5" r="3.2" fill="#ffffff"/>'
           '<circle cx="24.2" cy="20.75" r="3.2" fill="#ffffff"/>'
           '<circle cx="7.8" cy="20.75" r="3.2" fill="#ffffff"/></svg>\n')
# The colours of the badges of the verdicts, as in the stylesheet
BADGES = {"accept": "#1a7f37", "tolerate": "#59636e", "reject": "#cf222e"}


def png(out, svg, width, height):
    """The path of the PNG of an SVG, which rsvg-convert makes unless it is there already."""
    name = f"{IMAGES}/{hashlib.sha256(svg.encode()).hexdigest()[:16]}.png"
    path = os.path.join(out, name)
    if not os.path.exists(path):
        os.makedirs(os.path.dirname(path), exist_ok=True)
        try:
            subprocess.run([RSVG, "-w", str(width), "-h", str(height), "-o", path],
                           input=svg.encode(), check=True)
        except FileNotFoundError:
            sys.exit(f"{RSVG} is not found, which makes the PNGs of {IMAGES}/: set $RSVG_CONVERT")
    return name


def index_image(results, cases):
    """The top of the matrix, at 1200 by 630: the names, the bars of all cases, and the cases of
    the first group, down to the rule above the second."""
    svg = matrix.svg(results, cases)
    width = int(re.search(r'width="(\d+)"', svg).group(1))
    height = width * 630 / 1200
    bottom = float(re.findall(r'<line class="matrix-rule"[^>]* y1="([\d.]+)"', svg)[1])
    box = f"0 {bottom - height:.1f} {width} {height:.1f}"
    return re.sub(r'width="\d+" height="\d+" viewBox="[^"]*"',
                  f'width="1200" height="630" viewBox="{box}"', svg, count=1)


def case_image(case, info, results):
    """A case at 1200 by 630: its verdict, name and description, and what implementations make
    of it, as its row of the matrix across the width."""
    ident, name = matrix.label(case, info).split(" ", 1)
    names = matrix.columns(results)
    width, height, left, gap, ch = 1113, 584, 41, 3, 44
    groups = sum(1 for a, b in zip(names, names[1:]) if matrix.group(a) != matrix.group(b))
    # the rotated name of the last column reaches past it, by the cosine of 60°
    cw = (width - left - 3.5 * len(names[-1]) - 10 * groups - gap * (len(names) - 1)) / len(names)
    xs, x, previous = {}, left, None
    for n in names:
        if previous is not None and matrix.group(n) != matrix.group(previous):
            x += 10
        xs[n], previous, x = x, n, x + cw + gap
    badge = VERDICTS[info["verdict"]][0]
    esc = matrix.esc
    out = ['<rect width="100%" height="100%" fill="#ffffff"/>',
           f'<rect x="{left}" y="28" width="{12.5 * len(badge) + 24}" height="34" rx="4" '
           f'fill="{BADGES[info["verdict"]]}"/>',
           f'<text x="{left + 12}" y="52" style="font-size:22px;font-weight:700;fill:#ffffff">'
           f"{esc(badge)}</text>",
           f'<text x="{left + 12.5 * len(badge) + 34}" y="52" style="font-size:22px;fill:#59636e">'
           "(draft)</text>",
           f'<text x="{left}" y="112" style="font-size:38px;font-weight:700"><tspan class="matrix-id" '
           f'style="font-weight:400">{esc(ident)}</tspan> {esc(name)}</text>']
    for i, line in enumerate(textwrap.wrap(info["description"].replace("`", ""), 80)[:2]):
        out.append(f'<text x="{left}" y="{156 + 30 * i}" style="font-size:22px;fill:#59636e">'
                   f"{esc(line)}</text>")
    top = 440
    for n in names:
        out.append(f'<text transform="translate({xs[n] + cw / 2 + 4:.1f},{top - 8}) rotate(-60)">'
                   f"{esc(n)}</text>")
    cells, _ = matrix.case_cells(info, results["cases"].get(case, {}), names)
    for n in names:
        out.append(matrix.cell_svg(round(xs[n], 1), top, round(cw, 1), ch, cells[n])
                   .replace('<text class="matrix-cell ', '<text style="font-size:20px" class="matrix-cell '))
    out.append(f'<text x="{width - left}" y="{height - 30}" text-anchor="end" '
               f'style="font-size:18px;fill:#59636e">'
               f'{esc(matrix.SITE.split("//")[1])}{ident}.html</text>')
    return (f'<svg xmlns="http://www.w3.org/2000/svg" class="matrix" width="1200" height="630" '
            f'viewBox="0 0 {width} {height}">{matrix.svg_style()}{"".join(out)}</svg>\n')


def index_page(cases, results, data):
    names, short, rated, union = data
    groups = {}
    for case, info in cases.items():
        groups.setdefault(matrix.category(info), []).append((case, info))
    sections, footnote = [], False
    for group, members in groups.items():
        rows = []
        for case, info in members:
            ident, name = matrix.label(case, info).split(" ", 1)
            features = features_of(case, info)
            k = len(having(features, union))
            u = len(unmeasured(features, union)) if features else 0
            share = prevalence(k, len(union)) if features else "not measured"
            if u and bounded(k, u, len(union)):
                share = at_most(prevalence(k + u, len(union))) + '<a href="#unmeasured">*</a>'
                footnote = True
            elif u:
                share = "not measured"
            rows.append(f'<tr><td><a href="{ident}.html"><code>{ident}</code></a></td>'
                        f"<td>{html.escape(name)}</td><td>{inline(info['description'])}</td>"
                        f"<td class=n>{share}</td></tr>")
        sections.append(f"<h3>{html.escape(matrix.GROUPS[group].capitalize())}</h3>\n"
                        + table("cases", rows))
    body = DRAFT + f"""<h1>{TITLE}</h1>
<p class="badges">{REPO_BADGES}</p>
{readme_intro()}
<h2>Comparison of different tar implementations</h2>
<p>This table shows how different tar implementations behave on each test case. A green <code>✓</code> is the
strict behavior that the <a href="#policy">default policy</a> asks for; click a row for details
about the case.</p>
<div class="wide">{matrix.svg(results, cases, lambda case: cases[case]["id"] + ".html", page_of)}</div>
<p>Each case has a permanent identifier, such as F15, whose letter is its category:</p>
<ul>
<li><strong>F</strong> framing: which members an archive has.</li>
<li><strong>N</strong> names: what path each member has.</li>
<li><strong>K</strong> kinds: the kind of each member: file, directory or link.</li>
<li><strong>S</strong> order and state: how members combine into a directory tree.</li>
</ul>
<p>A case's page shows its archive block by block, what every implementation makes of it, and how
common it is in release tarballs. An implementation's page, linked from its name above the matrix,
lists the cases where it does not do as the policy says.</p>
<h2 id="policy">Policy</h2>
<p>This section defines a <strong>working draft</strong> of the
<em>default policy</em><sup><a href="#stricter">1</a></sup>, which accepts, tolerates or rejects
each case below, based on <a href="#tarballs">data</a> from the {len(union):,} distinct release
tarballs of {ecosystems(names)}.</p>
<p>The <em>prevalence</em> column is the share of these tarballs that have a case: a first-order
approximation of how common it is in general.</p>
<p class="note" id="stricter"><sup>1</sup> A policy can be stricter and also reject the tolerated
cases, at the cost of rejecting more published tarballs: some tolerated cases are common, such as
numbers padded with spaces (F01), and others rare. That suits special-purpose tools,
such as an extractor for a single ecosystem, where it can be checked against every tarball ever
published there.</p>
{chr(10).join(sections)}
{UNMEASURED if footnote else ""}
{tarballs_section(names, short, rated, union)}
<h2 id="examples">Motivating examples</h2>
{readme_examples()}
<h2 id="contributing">Contributing</h2>
{readme_section("Contributing")}
"""
    return page(f"{TITLE} · tar-minefield", readme_first_sentence(), body, badges=False)


def main():
    out, args = sys.argv[1], sys.argv[2:]
    rows, datasets = load(args)
    rated = {n: [r for r in rs if strict.assessed(r)] for n, rs in datasets.items()}
    # ecosystems in every table from the most tarballs to the fewest
    names = sorted(datasets, key=lambda n: (-len(rated[n]), n))
    # in tables as in the text: nixpkgs, not nix
    short = {n: ECOSYSTEMS.get(label, label) for n, label in strict.labels(names).items()}
    union = [r for r in rows if strict.assessed(r)]
    data = (names, short, rated, union)
    with open(os.path.join(matrix.HERE, "matrix.json")) as f:
        results = json.load(f)
    cases = matrix.load_cases()
    problems = seen_in_problems(cases, union)
    if problems:
        sys.exit("\n".join(problems))
    os.makedirs(out, exist_ok=True)
    old_pages = {}  # the pages as they are, for the dates they last changed
    for name in os.listdir(out):
        if name.endswith(".html"):
            with open(os.path.join(out, name)) as f:
                old_pages[name] = f.read()
            os.remove(os.path.join(out, name))
    files = {".nojekyll": "", "style.css": STYLE, "index.html": index_page(cases, results, data),
             "seen-in.html": seen_page(cases, data),
             "rejected.html": page(f"Seen in release tarballs · {TITLE}",
                                   SEEN_DESCRIPTION,
                                   '<p>Now <a href="seen-in.html#rejected">seen-in.html</a>.</p>',
                                   '<meta http-equiv="refresh" content="0; url=seen-in.html#rejected">\n')}
    for case, info in cases.items():
        files[info["id"] + ".html"] = case_page(case, info, results, data)
    implementations = matrix.columns(results)
    for name in implementations:
        if not re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*", matrix.SLUGS.get(name, "-")):
            sys.exit(f"{name}: a slug of lowercase letters, digits and dashes in matrix.SLUGS")
        if page_of(name) in files:
            sys.exit(f"{name}: {page_of(name)} is the page of another")
        files[page_of(name)] = implementation_page(name, results, cases)
    # the pages in order, each with links to the one before and after it, by name, and to the index:
    # in columns that do not change, so that clicking through them the links stay where they are
    sequence = ([("index.html", "tar-minefield")]
                + [(info["id"] + ".html", matrix.label(case, info)) for case, info in cases.items()]
                + [(page_of(name), name) for name in implementations]
                + [("seen-in.html", "Seen in release tarballs")])
    for i, (name, _) in enumerate(sequence):
        cells = []
        for rel, j in (("prev", i - 1), ("next", i + 1)):
            # not the index as the page before the first case: it is the link in the middle
            if 1 <= j < len(sequence):
                label = html.escape(sequence[j][1])
                text = f"‹ {label}" if rel == "prev" else f"{label} ›"
                cells.append(f'<a class="{rel}" href="{sequence[j][0]}" rel="{rel}" title="{label}">'
                             f"{text}</a>")
            else:
                cells.append(f'<span class="{rel}"></span>')
        nav = f'<nav class="wide">{cells[0]}<a href="index.html">tar-minefield</a>{cells[1]}</nav>'
        # below the draft's band, which on a narrow screen is the top of the page
        top = "<body>\n" + DRAFT if "<body>\n" + DRAFT in files[name] else "<body>\n"
        files[name] = files[name].replace(top, f"{top}{nav}\n", 1)
    for old, new in MOVED.items():
        files[old + ".html"] = page(f"{old} is {new} · tar-minefield", f"{old} is now {new}.",
                                    f'<p>{old} is now <a href="{new}.html">{new}</a>.</p>',
                                    f'<meta http-equiv="refresh" content="0; url={new}.html">\n')
    images = {"index.html": (png(out, index_image(results, cases), 1200, 630),
                             "What implementations make of every case of the test suite")}
    for case, info in cases.items():
        images[info["id"] + ".html"] = (png(out, case_image(case, info, results), 1200, 630),
                                        f"What implementations make of {matrix.label(case, info)}")
    files["favicon.svg"] = FAVICON
    icon = png(out, FAVICON, 32, 32)
    redirects = {"rejected.html": "seen-in.html"}
    redirects |= {f"{old}.html": f"{new}.html" for old, new in MOVED.items()}
    # every page names its address on the site, so that a copy elsewhere is known as one, and a
    # redirect the address of the page it redirects to
    for name in files:
        if name.endswith(".html"):
            target = redirects.get(name, name)
            address = matrix.SITE + ("" if target == "index.html" else target)
            image, alt = images.get(target, images["index.html"])
            link = (f'<link rel="canonical" href="{address}">\n'
                    f'<meta property="og:url" content="{address}">\n'
                    f'<meta property="og:image" content="{matrix.SITE}{image}">\n'
                    '<meta property="og:image:width" content="1200">\n'
                    '<meta property="og:image:height" content="630">\n'
                    f'<meta property="og:image:alt" content="{html.escape(alt)}">\n'
                    '<meta name="twitter:card" content="summary_large_image">\n'
                    f'<link rel="icon" href="{icon}" sizes="32x32">\n'
                    '<link rel="icon" href="favicon.svg" type="image/svg+xml">\n')
            files[name] = files[name].replace("</head>", link + "</head>", 1)
    anchors = set(re.findall(r'id="([^"]+)"', files["seen-in.html"]))
    for name, text in files.items():
        for a in re.findall(r'href="seen-in\.html#([^"]+)"', text):
            if a not in anchors:
                sys.exit(f"{name}: seen-in.html#{a} is not an anchor")
    urls = []
    for name, text in files.items():
        if name.endswith(".html"):
            text = dated(text, old_pages.get(name))
            if name not in redirects:
                address = matrix.SITE + ("" if name == "index.html" else name)
                day = re.search(r'<time datetime="([0-9-]+)">', text).group(1)
                urls.append(f"<url><loc>{address}</loc><lastmod>{day}</lastmod></url>")
        with open(os.path.join(out, name), "w") as f:
            f.write(text)
    used = {image for image, _ in images.values()} | {icon}
    for name in os.listdir(os.path.join(out, IMAGES)):
        if f"{IMAGES}/{name}" not in used:
            os.remove(os.path.join(out, IMAGES, name))
    # the pages for search engines, which otherwise find them by following the links
    with open(os.path.join(out, "sitemap.xml"), "w") as f:
        f.write('<?xml version="1.0" encoding="UTF-8"?>\n'
                '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
                + "\n".join(urls) + "\n</urlset>\n")


if __name__ == "__main__":
    main()

"""Shared projection rules for the Markdown/JSON system converters.

The reference (JATS) contains body text, acknowledgements and back sections
only. Full-page parsers (olmOCR, Docling, dotsOCR, MinerU) also emit the
front matter (title, authors, affiliations, abstract, keywords) and the
bibliography. These helpers remove both with rules that read only the
system's own output, never the reference:

- ``is_excluded_header``: section titles that mark references, abstract,
  keywords or author blocks; the section under such a title is dropped.
- ``strip_front_matter``: locates the start of the body from the headings the
  system emitted and drops what precedes it.
"""

import math
import re

from grobid_alignment_utils.text_normalization import normalize_header

# Compared against normalize_header() output (upper-cased, numbering stripped).
# Reference lists are not excluded here: drop_bibliography removes them and
# keeps any annex that follows the entries.
EXCLUDED_HEADERS = {
    "KEYWORDS",
    "KEY WORDS",
    "ABSTRACT",
    "AUTHORS",
    "AUTHOR",
}

# Headings that open the body. The first such heading wins, unless its title
# is repeated later in the leading window (structured abstracts repeat
# "Background"), in which case the last repetition is the body one.
_INTRO_RE = re.compile(
    r"^(INTRODUCTION|BACKGROUND|INTRODUCTION AND [A-Z ]+|[A-Z ]+ INTRODUCTION"
    r"|CASE (REPORT|PRESENTATION|DESCRIPTION)|MAIN TEXT)$"
)

# Front-matter headings that open a section to drop entirely.
_FRONT_SECTION_RE = re.compile(
    r"^(ABSTRACT|SUMMARY|GRAPHICAL ABSTRACT|HIGHLIGHTS|KEYWORDS?\b.*|KEY WORDS\b.*)$"
)

# One-line badges the parsers promote to headings (journal sidebars, page
# headers, article-type labels). The heading line is dropped wherever it
# occurs; the text under it is not a section of its own.
_BADGE_RE = re.compile(
    r"^(AUTHORS?|AFFILIATIONS?|CORRESPONDENCE|ARTICLE INFO|ARTICLE HISTORY"
    r"|CHECK FOR UPDATES|CC BY[A-Z0-9 .-]*|OPEN ACCESS|CITATION|COPYRIGHT"
    r"|EDITED BY|REVIEWED BY|SPECIALTY SECTION|RECEIVED\b.*|ACCEPTED\b.*|PUBLISHED\b.*"
    r"|RESEARCH ARTICLE|ORIGINAL (ARTICLE|PAPER|RESEARCH)|REVIEW( ARTICLE)?|ARTICLE"
    r"|SHORT COMMUNICATION|COMMUNICATION|LETTER|EDITORIAL|CORRECTION|ERRATUM)$"
)

# Weak front-matter markers (affiliations, e-mails, dates, DOIs). They are
# only trusted on lines shorter than _MARKER_MAX_LINE: body paragraphs also
# mention hospitals, universities and institutes.
_FRONT_LINE_RE = re.compile(
    r"(@|\bdoi\b|https?://|©|\(c\)\s*20\d\d|\bcopyright\b|\breceived\b.*\d{4}"
    r"|\baccepted\b.*\d{4}|\bpublished\b.*\d{4}"
    r"|\bcorrespond|\be-?mail\b|\bdepartment of\b|\buniversit|\binstitut|\blaborator"
    r"|\bfaculty of\b|\bschool of\b|\bcollege of\b|\bhospital\b|\bcenter for\b|\bcentre for\b"
    r"|\bcheck for updates\b|\bcite this\b|\barticle history\b|\bopen access\b)",
    re.I,
)
_MARKER_MAX_LINE = 400
_BODY_LINE = 250  # chars; a line at least this long without markers is body text


def is_excluded_header(text: str) -> bool:
    return normalize_header(text) in EXCLUDED_HEADERS


def _is_body_line(line: str) -> bool:
    return (
        not line.startswith("## ")
        and len(line) >= _BODY_LINE
        and _FRONT_LINE_RE.search(line) is None
    )


def _headings(lines):
    return [
        (i, normalize_header(line[3:]))
        for i, line in enumerate(lines)
        if line.startswith("## ")
    ]


def strip_front_matter(text: str) -> str:
    """Drop the front matter of a projected document; see strip_front_matter_with_rule."""
    return strip_front_matter_with_rule(text)[0]


# Lines that structurally precede the body (keywords / abstract labels).
_STRONG_MARKER_RE = re.compile(r"^\W*(abstract|summary|keywords?|key words)\b", re.I)
_TITLE_WORDS = 7  # a leading heading this long is a paper title, not a section title
_BODY_SHARE = 0.4  # an "abstract" holding more than this share of the text is the body
_MARKER_WINDOW = (
    0.25  # abstract / keywords markers are looked for in the leading part only
)


def _is_strong_marker(line: str) -> bool:
    if line.startswith("## "):
        return _FRONT_SECTION_RE.match(normalize_header(line[3:])) is not None
    return _STRONG_MARKER_RE.search(line) is not None


def _is_front_line(line: str) -> bool:
    """A non-heading line that reads as front matter rather than body text."""
    if _STRONG_MARKER_RE.search(line):
        return True
    return len(line) < _MARKER_MAX_LINE and _FRONT_LINE_RE.search(line) is not None


def _body_runs(lines, start=0):
    """Yield start indices of body-text runs: consecutive non-heading lines
    without front-matter markers totalling at least _BODY_LINE chars (Docling
    emits line-level fragments, so a single long line is not required)."""
    run_start, run_len = None, 0
    for i in range(start, len(lines)):
        ln = lines[i]
        if not ln.strip():
            continue
        if ln.startswith("## ") or _is_front_line(ln):
            run_start, run_len = None, 0
            continue
        if run_start is None:
            run_start = i
        run_len += len(ln)
        if run_len >= _BODY_LINE:
            yield run_start
            run_start, run_len = None, 0


def strip_front_matter_with_rule(text: str) -> tuple[str, str]:
    """Drop the front matter of a projected document (``## `` headings).

    Badge headings (``_BADGE_RE``) are removed first. Then:
    1. ``intro``: a body-opening heading (Introduction, Background, Case
       report, ...) among the leading headings: everything before it goes;
    2. ``front-section``: an Abstract/Summary/Keywords heading among the first
       four headings: the heading and its content go, the content ending at
       the next heading or at a keywords line (an unheaded introduction may
       follow it); then as 3;
    3. ``lead-scan``: the body starts at the first run of body text (see
       ``_body_runs``) after the last abstract/keywords marker line that
       precedes the first body heading; a title-like first heading (at least
       ``_TITLE_WORDS`` words, or followed by author lines) is dropped, any
       other heading directly above the run is kept;
    4. ``no-body-line``: nothing reads as body text; the document is kept from
       its first heading.
    Returns ``(text, rule)``.
    """
    lines = [
        ln
        for ln in text.splitlines()
        if not (ln.startswith("## ") and _BADGE_RE.match(normalize_header(ln[3:])))
    ]
    heads = _headings(lines)
    rule = "lead-scan"

    if heads:
        window = heads[: max(6, math.ceil(0.4 * len(heads)))]
        intro = [(k, h) for k, (_, h) in enumerate(window) if _INTRO_RE.match(h)]
        if intro:
            k0, h0 = intro[0]
            repeats = [k for k, h in intro if h == h0]
            cut = window[repeats[-1]][0]
            return "\n".join(lines[cut:]).strip(), "intro"

        front = [k for k, (_, h) in enumerate(heads[:4]) if _FRONT_SECTION_RE.match(h)]
        if front:
            rule = "front-section"
            # everything above the first front-matter section is front matter too
            lines = lines[heads[front[0]][0] :]
            heads = _headings(lines)
            front = [
                k for k, (_, h) in enumerate(heads[:4]) if _FRONT_SECTION_RE.match(h)
            ]
            for k in reversed(front):
                h, title = heads[k]
                nh = heads[k + 1][0] if k + 1 < len(heads) else len(lines)
                if title.startswith(("KEYWORDS", "KEY WORDS")):
                    # a one-line heading; the keyword list may follow on its own line
                    end = h + 1
                    nxt = next((i for i in range(h + 1, nh) if lines[i].strip()), None)
                    if nxt is not None and len(lines[nxt]) < _BODY_LINE:
                        end = nxt + 1
                else:
                    # abstract-like section: its content ends at the next heading or
                    # at a keywords line, after which an unheaded introduction may start
                    sm = next(
                        (i for i in range(h + 1, nh) if _is_strong_marker(lines[i])),
                        None,
                    )
                    end = sm + 1 if sm is not None else nh
                    # a "Summary" that holds most of the document is the body of a
                    # review / forum piece: drop the heading and its first paragraph only
                    section_chars = sum(len(ln) for ln in lines[h + 1 : end])
                    total_chars = sum(
                        len(ln) for ln in lines if not ln.startswith("## ")
                    )
                    if total_chars and section_chars / total_chars > _BODY_SHARE:
                        paras = [i for i in range(h + 1, end) if lines[i].strip()]
                        end = paras[1] if len(paras) > 1 else end
                del lines[h:end]
            heads = _headings(lines)

    runs = list(_body_runs(lines))
    if not runs:
        cut = heads[0][0] if heads else 0
        return "\n".join(lines[cut:]).strip(), "no-body-line"

    # a title-like first heading: long, or separated from the first run by
    # author / affiliation lines
    title_head = None
    if heads and heads[0][0] < runs[0]:
        i0 = heads[0][0]
        between = [ln for ln in lines[i0 + 1 : runs[0]] if ln.strip()]
        if between or len(lines[i0][3:].split()) >= _TITLE_WORDS:
            title_head = i0

    # the first body heading bounds the search for abstract / keywords markers
    body_heads = [i for i, _ in heads if i != title_head]
    region_end = body_heads[0] if body_heads else len(lines)
    # keywords printed at the end of a paper (Angewandte, some ACS layouts) must
    # not push the body start to the bibliography
    region_end = min(region_end, max(runs[0] + 1, int(_MARKER_WINDOW * len(lines))))
    last_marker = max(
        (i for i in range(region_end) if _is_strong_marker(lines[i])), default=-1
    )
    floor = max(last_marker, title_head if title_head is not None else -1)
    body_start = next((r for r in runs if r > floor), None)
    if body_start is None:
        cut = body_heads[0] if body_heads else 0
        return "\n".join(lines[cut:]).strip(), "no-body-line"

    prev = body_start - 1
    while prev >= 0 and not lines[prev].strip():
        prev -= 1
    if prev >= 0 and lines[prev].startswith("## ") and prev != title_head:
        body_start = prev
    return "\n".join(lines[body_start:]).strip(), rule


# --- bibliography and trailing boilerplate ---------------------------------
# A reference-list heading: "References", "References and Notes", "Literature
# cited", "Bibliography", or a heading glued to one ("AcknowledReferences").
_REF_HEAD_RE = re.compile(r"REFERENCES?|BIBLIOGRAPHY|WORKS CITED|LITERAT\w* CITED")
# Publisher boilerplate the parsers keep as sections; absent from the reference.
_BOILERPLATE_HEAD_RE = re.compile(
    r"^(SUBMIT YOUR (NEXT )?MANUSCRIPT|PUBLISHER.?S NOTE)"
)
# Elsevier's PMC watermark: GROBID promotes it to the heading of body sections
# (228 life-science TEIs, ~1M chars), so only the heading line is dropped.
_WATERMARK_HEAD_RE = re.compile(r"^SPONSORED DOCUMENT")
# A bibliography entry line: numbered, with a year. Three in a row is a list.
_ENTRY_RE = re.compile(
    r"^\s*(\[\d{1,4}\]|\d{1,4}[.)]|\(\d{1,4}\))\s+\S.{10,}\b(1[89]|20)\d{2}\b"
)
_ENTRY_RUN = 3
# Any bibliography entry line (numbered or author-year style).
_ENTRY_LINE_RE = re.compile(r"\b(1[89]|20)\d{2}\b")
_ENTRY_HINT_RE = re.compile(
    r"\bdoi\b|\bet al\b|\bpp?\.\s*\d|\d{1,5}\s*[-–]\s*\d{1,5}\b", re.I
)
_REF_EXACT = {
    "REFERENCES",
    "REFERENCE",
    "RÉFÉRENCES",
    "BIBLIOGRAPHY",
    "LITERATURE CITED",
    "WORKS CITED",
}
# A whole reference list flattened into one line (MinerU): many years and
# volume/page patterns, or a line opening with the reference heading itself.
_YEAR_RE = re.compile(r"\b(1[89]|20)\d{2}\b")
_VOLPAGE_RE = re.compile(
    r"\b\d{1,4}\s*[:;,(]\s*\d{1,5}\s*[-–]\s*\d{1,5}\b|\b\d{4}\s*[;,]\s*\d{1,4}\b"
)
_BIB_BLOB_MIN_YEARS = 5


def is_reference_heading(text: str) -> bool:
    h = normalize_header(text)
    return len(h.split()) <= 5 and _REF_HEAD_RE.search(h) is not None


def _is_entry_line(line: str) -> bool:
    if line.startswith("## ") or not line.strip():
        return False
    if _ENTRY_RE.match(line):
        return True
    return (
        _ENTRY_LINE_RE.search(line) is not None
        and _ENTRY_HINT_RE.search(line) is not None
    )


_EMPHASIS_RE = re.compile(r"\*\*|\*|`")


def strip_markdown_emphasis(text: str) -> str:
    """Remove Markdown bold/italic/code markers (``**x**``, ``*x*``, ```` `x` ````)."""
    return _EMPHASIS_RE.sub("", text)


_NUMBERING_RE = re.compile(r"\[\d{1,4}\]|(?:^|\s)\d{1,4}\.\s+[A-Z]")
_HINT_RE = re.compile(
    r"\bpp?\.\s*\d|\bdoi\b|\bet al\b|https?://|\[crossref\]|\[pubmed\]"
    r"|\b\d{1,5}\s*[-–]\s*\d{1,5}\b",
    re.I,
)


# Reference lists lifted from a garbled PDF text layer (Elsevier): author
# names glued together, "CritchleyH.O.JonesR.L.LeaR.G.", no spaces or years.
_GLUED_AUTHORS_RE = re.compile(
    r"[A-Z][a-z]{2,}[A-Z]\.(?:[A-Z]\.)?(?=[A-Z][a-z]{2,}[A-Z]\.)"
)


def _is_bib_blob(line: str) -> bool:
    """A whole reference list flattened into one line: opens with the
    reference heading, or carries many years together with entry numbering
    ([1] ... [2] ... or 1. Name ... 2. Name ...) and entry hints (page
    ranges, pp., doi, et al., URLs)."""
    if line.startswith("## ") or len(line) < 300:
        return False
    if is_reference_heading(" ".join(line.split()[:3])):
        return True
    if len(_GLUED_AUTHORS_RE.findall(line)) >= 4:
        return True
    if len(_YEAR_RE.findall(line)) < _BIB_BLOB_MIN_YEARS:
        return False
    if len(_VOLPAGE_RE.findall(line)) >= 3:
        return True
    return len(_NUMBERING_RE.findall(line)) >= 5 and len(_HINT_RE.findall(line)) >= 4


def drop_bibliography(text: str) -> str:
    """Remove reference lists and trailing publisher boilerplate.

    - a single line holding a whole reference list (many years and
      volume/page patterns, or opening with the reference heading) is dropped;
    - a run of at least _ENTRY_RUN consecutive numbered lines with a year is a
      reference list that lost its heading; the run is dropped;
    - a section whose heading is a reference-list heading (in the second half
      of the document's headings, or an exact References/Bibliography title)
      is dropped up to its last entry line; body text after the entries (an
      annex or back matter whose heading the parser missed) is kept. Fewer
      than two entry lines means the entries were not projected at all (e.g.
      Docling list items) and only the heading is dropped. A boilerplate
      section is dropped up to the next heading.
    """
    lines = text.splitlines()
    heads = _headings(lines)
    n_heads = len(heads)
    drop = [_is_bib_blob(ln) for ln in lines]
    run = []
    for i, ln in enumerate(lines + [""]):
        if ln.strip() and _ENTRY_RE.match(ln):
            run.append(i)
            continue
        if ln.strip() or i == len(lines):
            if len(run) >= _ENTRY_RUN:
                for j in run:
                    drop[j] = True
            run = []
    for k, (i, h) in enumerate(heads):
        late = k >= n_heads / 2
        end = heads[k + 1][0] if k + 1 < n_heads else len(lines)
        if _WATERMARK_HEAD_RE.match(h):
            drop[i] = True  # the watermark replaced a real heading; keep the text
        elif _BOILERPLATE_HEAD_RE.match(h):
            for j in range(i, end):
                drop[j] = True
        elif (
            _REF_HEAD_RE.search(h) and len(h.split()) <= 5 and (late or h in _REF_EXACT)
        ):
            entries = [
                j for j in range(i + 1, end) if drop[j] or _is_entry_line(lines[j])
            ]
            after = entries[-1] + 1 if len(entries) >= 2 else i + 1
            keep_from = next(_body_runs(lines[:end], after), end)
            for j in range(i, keep_from):
                drop[j] = True
    return "\n".join(ln for ln, d in zip(lines, drop) if not d).strip()


def write_rule_log(output_dir: str, rules: dict) -> None:
    """Record which front-matter rule fired per document (``_front_matter_rules.tsv``)."""
    import os

    path = os.path.join(output_dir, "_front_matter_rules.tsv")
    with open(path, "w", encoding="utf-8") as out:
        out.write("document\trule\n")
        for doc in sorted(rules):
            out.write(f"{doc}\t{rules[doc]}\n")

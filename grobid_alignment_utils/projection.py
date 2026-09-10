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
EXCLUDED_HEADERS = {
    "REFERENCES",
    "REFERENCE",
    "RÉFÉRENCES",
    "REFERENCES AND NOTES",
    "BIBLIOGRAPHY",
    "LITERATURE CITED",
    "WORKS CITED",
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
    r"^(SUBMIT YOUR (NEXT )?MANUSCRIPT|PUBLISHER.?S NOTE|SPONSORED DOCUMENT)"
)
# A bibliography entry line: numbered, with a year. Three in a row is a list.
_ENTRY_RE = re.compile(
    r"^\s*(\[\d{1,4}\]|\d{1,4}[.)]|\(\d{1,4}\))\s+\S.{10,}\b(1[89]|20)\d{2}\b"
)
_ENTRY_RUN = 3
# A whole reference list flattened into one line (MinerU): many years and
# volume/page patterns, or a line opening with the reference heading itself.
_YEAR_RE = re.compile(r"\b(1[89]|20)\d{2}\b")
_VOLPAGE_RE = re.compile(
    r"\b\d{1,4}\s*[:;,(]\s*\d{1,5}\s*[-–]\s*\d{1,5}\b|\b\d{4}\s*[;,]\s*\d{1,4}\b"
)
_BIB_BLOB_MIN_YEARS = 4


def is_reference_heading(text: str) -> bool:
    h = normalize_header(text)
    return len(h.split()) <= 5 and _REF_HEAD_RE.search(h) is not None


def drop_bibliography(text: str) -> str:
    """Remove reference lists and trailing publisher boilerplate.

    - a section whose heading is a reference-list heading (in the second half
      of the document's headings, or an exact References/Bibliography title)
      or a boilerplate heading is dropped up to the next heading;
    - a run of at least _ENTRY_RUN consecutive numbered lines with a year is a
      reference list that lost its heading; the run is dropped.
    """
    lines = text.splitlines()
    heads = _headings(lines)
    n_heads = len(heads)
    drop = [False] * len(lines)
    for k, (i, h) in enumerate(heads):
        late = k >= n_heads / 2
        if _BOILERPLATE_HEAD_RE.match(h) or (
            _REF_HEAD_RE.search(h)
            and len(h.split()) <= 5
            and (late or h in EXCLUDED_HEADERS)
        ):
            end = heads[k + 1][0] if k + 1 < n_heads else len(lines)
            for j in range(i, end):
                drop[j] = True
    for i, ln in enumerate(lines):
        if drop[i] or ln.startswith("## ") or len(ln) < 300:
            continue
        head_start = is_reference_heading(" ".join(ln.split()[:3]))
        if head_start or (
            len(_YEAR_RE.findall(ln)) >= _BIB_BLOB_MIN_YEARS
            and len(_VOLPAGE_RE.findall(ln)) >= 3
        ):
            drop[i] = True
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
    return "\n".join(ln for ln, d in zip(lines, drop) if not d).strip()


def write_rule_log(output_dir: str, rules: dict) -> None:
    """Record which front-matter rule fired per document (``_front_matter_rules.tsv``)."""
    import os

    path = os.path.join(output_dir, "_front_matter_rules.tsv")
    with open(path, "w", encoding="utf-8") as out:
        out.write("document\trule\n")
        for doc in sorted(rules):
            out.write(f"{doc}\t{rules[doc]}\n")

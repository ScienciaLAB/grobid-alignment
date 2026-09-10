# Projection fix, 2026-09-10

*Scope: the converters that project the JATS reference and the six systems'
outputs onto the common `## heading` / one-paragraph-per-line text format used
by `evaluation/pmc/evaluation_script.py` and `structure_eval.py`. Branch
`fix/projection-converters` in this repo and in the data submodule.*

## 1. What was wrong

| # | Where | Defect | Effect |
|---|---|---|---|
| 1 | `extract_txt.py` (reference) and `convert_grobid_tei_xml.py` | inline markup flattened with a space separator: `α<sub>2</sub>-integrin (<xref>1</xref>, <xref>2</xref>)` → `α 2 -integrin ( 1 , 2 )`; GROBID `(1, 2) .` | every citation and every sub/superscript mismatched on both sides; WER on the first paragraph of the AAPS example 0.119 → 0.043 after the fix |
| 2 | `extract_txt.py` | Springer `<tex-math>` kept verbatim, LaTeX preamble included; `<disp-formula>` kept | 82 life-science references carried `\documentclass…` boilerplate (1,267 occurrences, ~5% of the AAPS document) that no system can emit |
| 3 | `extract_txt.py` | `<ack>` always titled "Acknowledgments"; licence-only acks (Open Access / Creative Commons) kept as body | 444 life-science references contained a licence paragraph under a fake heading |
| 4 | Docling, dotsOCR, MinerU converters | sections accumulated in a dict keyed by title | non-adjacent sections with the same title merged, the later one's paragraphs moved up; 256 LS reference documents have a repeated heading |
| 5 | Docling converter | `items` assigned inside the loop | NameError on an empty body |
| 6 | dotsOCR, MinerU converters | blocks with embedded newlines written verbatim | 12% / 4% of blocks counted as several paragraphs by the line-based scorers |
| 7 | olmOCR converter | any line starting with `Table N` / `Fig` dropped together with the following line | body paragraphs such as "Table 2 lists…" deleted; only 2% of such reference paragraphs survived |
| 8 | olmOCR, dotsOCR, Docling converters | inline LaTeX not normalised | reference and MinerU in Unicode, others in `\( \alpha_2 \)` |
| 9 | `txt_files_processing.py` (all GPU systems) | front matter cut at the first model line fuzzy-matching the reference's first seven words | gold-informed post-processing applied to four systems and not to GROBID, contradicting the paper's "never the reference" |
| 10 | stored olmOCR txt (life science) | produced by the March 2026 title-keyed converter, never regenerated | the published LS olmOCR structure numbers did not correspond to any tracked converter; LS dotsOCR txt was also truncated in 178 documents |

Items 1 to 3 and 6 to 9 were found by auditing the code and the data after
the user noticed the licence "Acknowledgments" section and the LaTeX preamble
in `AAPS_J_2011_Mar_9_13(2)_230-239_12248_2011_Article_9260`.

## 2. What changed

Reference (`extract_txt.py`): no-separator join with a space inserted around
block-level children (`list-item`, `disp-quote`, `def`, `fn`, …) and around
removed subtrees; `disp-formula`, `disp-formula-group` and `array` removed;
`tex-math` rendered to Unicode with `grobid_alignment_utils/latex_normalization.py`
(preamble stripped, `\frac`/`\over` → `a/b`, Greek and operators mapped);
graphic-only inline formulas leave a space; `<ack>` keeps its own title,
licence paragraphs are dropped, `<ack><sec>` subsections are emitted.

GROBID (`convert_grobid_tei_xml.py`): no-separator join.

Markdown/JSON systems: ordered sections (no title-keyed dict); one block = one
line; shared `EXCLUDED_HEADERS` (references, bibliography, abstract, keywords,
authors); inline LaTeX normalised for every system; olmOCR captions detected as
`Fig./Table N` followed by an upper-case word and dropped as a block only.

Front matter (`grobid_alignment_utils/projection.py::strip_front_matter`),
reference-free, applied inside each Markdown/JSON converter:

1. `intro`: an Introduction / Background / Case report heading among the
   leading headings (first 40%, at least six): everything before it is
   removed. The first such heading wins unless its title repeats in the window
   (structured abstracts), in which case the last repetition is the body one.
2. `front-section`: an Abstract / Summary / Keywords heading among the first
   four: everything above it, the heading and its content are removed; the
   content of an abstract ends at the next heading or at a keywords line, so
   an unheaded introduction after it survives.
3. `lead-scan`: the body starts at the first run of body text (consecutive
   non-heading lines without front-matter markers totalling ≥ 250 chars; Docling
   emits line fragments) after the last abstract/keywords marker line that
   precedes the first body heading. A title-like first heading (≥ 7 words, or
   separated from the run by author lines) is dropped; any other heading
   directly above the run is kept.
4. `no-body-line`: nothing reads as body text; the document is kept from its
   first heading.

Badge headings the parsers promote from sidebars and page headers (Open
Access, Check for updates, CC BY, Received/Accepted/Published, Editorial,
Research Article, …) are removed wherever they occur. Weak markers
(affiliation, e-mail, DOI, date words) are trusted only on lines shorter than
400 characters because body paragraphs also mention hospitals and universities.

Each converter writes `_front_matter_rules.tsv` next to its txt files.

## 3. Validation of the front-matter rule

Per system, whether the reference's first body paragraph (first eight words)
is present in the projected text, and whether the paper title appears in the
first 600 characters, for the former gold-anchored trim (old) and the
reference-free rule (new). Documents with a first paragraph shorter than 60
characters or a title shorter than six words are not counted.

| corpus / system | docs | first paragraph kept old → new | title left old → new |
|---|---|---|---|
| LS olmOCR | 1,942 | 1,826 → 1,769 of 1,930 | 104 → 83 of 1,867 |
| LS Docling | 1,943 | 1,670 → 1,585 of 1,931 | 72 → 49 of 1,868 |
| LS dotsOCR | 1,943 | 1,712 → 1,692 of 1,931 | 29 → 16 of 1,868 |
| LS MinerU | 1,940 | 1,741 → 1,719 of 1,928 | 97 → 16 of 1,865 |
| CS olmOCR | 2,595 | 2,563 → 2,558 of 2,590 | 42 → 51 of 2,408 |
| CS Docling | 2,595 | 2,407 → 2,404 of 2,590 | 54 → 44 of 2,408 |
| CS dotsOCR | 2,595 | 2,478 → 2,485 of 2,590 | 39 → 33 of 2,408 |
| CS MinerU | 2,594 | 2,538 → 2,533 of 2,589 | 40 → 27 of 2,407 |

In an earlier, less refined run, 64 of the LS olmOCR documents that lost the
first paragraph did not contain the reference's opening words anywhere in the
projected text before the cut, so most of the remaining gap is olmOCR
transcription rather than the rule. Rule distribution (LS):
`intro` 78–82%, `lead-scan` 17–47% (olmOCR highest: it emits fewer
headings), `front-section` under 7%, `no-body-line` under 3%.

## 3b. Tail of the document: bibliography and boilerplate

Probe: the title of each document's third bibliography entry (from the JATS
`<ref-list>`, seven or more words) searched in the projected text. Before
the tail rules, olmOCR leaked the bibliography into 577 / 1,836 life-science
and 1,919 / 2,525 chem/phys documents: olmOCR writes "References" on its own
line directly above the first entry with no blank line, so the converter saw a
multi-line block, not a heading. MinerU flattens whole reference lists into
one line (up to 18k characters); dotsOCR and MinerU also used headings such
as "References and Notes", "Literature cited" or "AcknowledReferences" that the
exact title filter missed. Docling and MinerU kept BMC's "Submit your next
manuscript" advertisement as a section, GROBID kept Elsevier's "Sponsored
Document" watermark as a body div.

`drop_bibliography` (all six converters, reference-free):

- a single line holding a whole reference list is dropped: it opens with the
  reference heading, or has five or more years with three volume/page
  patterns, or five numbering marks (`[n]` / `n. Name`) with four entry hints
  (page ranges, pp., doi, et al., URLs), or four glued author names
  (`CritchleyH.O.JonesR.L.`, the garbled Elsevier text layer that every
  Markdown system reproduces);
- a run of three or more numbered lines carrying a year is a list that lost
  its heading and is dropped;
- a section under a References/Bibliography/Literature-cited heading (five
  words at most; in the second half of the headings or an exact title) is
  dropped up to its **last entry line**: the annex or back matter that the
  PDF places after the bibliography and whose heading the parser missed is
  kept from its first run of body text. A References heading with fewer than
  two projected entry lines (Docling files entries as list items, which are
  not projected) loses only the heading;
- "Submit your next manuscript", "Publisher's note" and "Sponsored Document"
  sections are dropped up to the next heading.

The olmOCR converter turns a lone "References" line inside a block into a
heading; the Markdown converters strip `**`, `*` and backtick emphasis, which
otherwise hides the volume/page patterns.

| corpus | GROBID | olmOCR | Docling | dotsOCR | MinerU |
|---|---|---|---|---|---|
| LS bibliography leaked, before → after | 13 → 7 | 577 → 30 | 7 → 9 | 30 → 30 | 68 → 46 |
| CS bibliography leaked, before → after | 9 → 9 | 1,919 → 14 | 16 → 18 | 39 → 30 | 47 → 16 |

Appendix survival (JATS `<app-group>` first paragraph present in the raw
output → present in the projected txt): LS 42→37 olmOCR, 36→38 dotsOCR,
39→35 MinerU, 36→29 Docling, 43→38 GROBID of 57; CS 210→210, 208→198,
210→202, 217→200, 212→209 of 489. The remaining Docling losses are appendix
captions and footnotes, correctly excluded.

Projected size after all rules (reference LS 54.1M chars, CS 83.3M): GROBID
53.4M / 82.8M, olmOCR 54.0M / 81.4M, dotsOCR 52.8M / 82.5M, MinerU 52.7M /
92.8M, Docling 51.1M / 103.4M. The Docling and MinerU excess on chem/phys is
not projection: Docling emits overlapping layout regions whose text is
repeated (on a typical document 16% of its 6-word shingles occur more often
than in the reference, from adjacent text items with overlapping bounding
boxes on the same page), and MinerU repeats sentences inside a paragraph.
Both are genuine system behaviours and are left in.

## 3c. dotsOCR page order

The dotsOCR deployment (`lm-inference/deployments/dots_ocr/inference_dots_ocr.py`,
line 181, October 2025) assembled the per-page JSON files written by the
dots.ocr parser (`<doc>_page_<i>.json`, 0-based) with a plain `sorted()`, i.e.
in lexicographic order: page_0, page_1, page_10, page_11, …, page_2, … Every
document with more than ten pages therefore had its blocks out of order
(47% of the life-science PDFs, 72% of chem/phys). This is also what
truncated the old dotsOCR life-science projections: the March 2026 converter
stopped at the first "References" heading, which in the scrambled order sat
in the middle of the file.

The converter now restores the order (`--pdf_dir` gives the page count):
blocks are segmented into pages at the strongest y-resets (relative to the
page height, no move to a right-hand column, Page-header / Page-footer
bonuses, consecutive header lines excluded), the n−1 best breaks give n
segments, and the known permutation is inverted. `_page_order.tsv` records
pages and status per document.

| corpus | reordered | References heading in the last quarter | body headings after References |
|---|---|---|---|
| LS | 914 of 1,943 | 386 → 652 of 896 | 395 → 99 |
| CS | 1,860 of 2,595 | 365 → 1,843 of 1,853 | 976 → 1 |

Most of the remaining life-science cases are appendices, supplementary
sections and Elsevier PMC covers that legitimately follow the bibliography.

## 4. Paper text (proposed)

Replace the sentences on the title filter and on "never the reference" in
the projection paragraph with:

> Full-page parsers also emit the front matter and the bibliography, which the
> reference does not contain. Both are removed with rules that read only the
> system's own output: sections titled References, Abstract, Keywords or
> Authors are dropped, reference lists that lost their heading are recognised
> by their numbered, dated entries, and the front matter is cut at the first
> Introduction-like heading or, for papers that open without one, at the
> first run of body text after the abstract and keywords markers, discarding a
> title-like leading heading. The rule that fired is recorded per document.
> GROBID needs neither step because its TEI marks the body structurally.
> Inline mathematics is mapped from LaTeX to Unicode with the same normaliser
> for the reference (Springer `<tex-math>`) and for every system.

## 5. Protocol decisions taken (2026-09-10, evening)

The projection converts what a system labelled and does not repair its
mistakes. Consequences applied to the code:

- reference lists are removed only when the system put them under a
  References / Bibliography / Literature-cited heading; a list emitted as
  body text without such a heading stays and is scored as the system's error
  (the content-based detectors, the annex recovery and the boilerplate /
  "Sponsored Document" handling described in §3b were removed again);
- the reference keeps everything the systems keep: paragraphs nested in
  lists, quotations, boxes and statements; back-matter `<notes>` (author
  contributions, funding, conflicts, data availability) and `<app-group>`
  appendices, as sections in document order. Docling and dotsOCR keep list
  items. `<fn-group>` footnotes and `<glossary>` stay out of the reference;
  systems that emit footnotes as text are scored on them;
- Docling's line-level fragments are Docling's, left in;
- the olmOCR caption test checks the case of the word after "Fig./Table N"
  explicitly: the earlier regex flag made it drop every "Figure 4 compares…"
  paragraph (527 transcribed, 17 kept on chem/phys before the fix);
- converters no longer skip abstract / keywords / author sections themselves;
  the shared front-matter rule decides how far an abstract extends, so an
  unheaded introduction written under "Abstract" survives.

Still open: parenthetical numeric citations `(1, 2)` stay on both sides
(`[1, 2]` only is stripped); corrections, editorials and reviewer lists
score 0 for every system and could be reported separately.

## 6. Results

Written to `evaluation/pmc/results/projfix/` by the scratchpad `reeval.sh`;
comparison against `results/eacl/body-text/` in the session report.

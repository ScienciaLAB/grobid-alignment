"""
Extract all body text (including subsections, subtitles, and paragraphs)
from PMC JATS XML files into simple structured text files.

Projection rules (kept in step with the system converters):
- figures, tables, display equations and their captions/labels are removed;
- inline formulas keep only their rendered text: MathML text nodes as-is,
  <tex-math> payloads with the LaTeX preamble stripped and the math mapped to
  Unicode with the same normaliser used for MinerU output;
- inline markup (<italic>, <sub>, <xref>, ...) is flattened without inserting
  spaces, so "α<sub>2</sub>-integrin (<xref>1</xref>)" stays "α2-integrin (1)";
- <ack> keeps its own <title> when it has one ("Acknowledgments" otherwise) and
  drops Open Access / Creative Commons licence paragraphs, which are not text
  a PDF parser is expected to emit as body text;
- paragraphs nested in lists, quotations, boxes and statements belong to their
  section like any other paragraph (every system keeps that text);
- back-matter <notes> (author contributions, funding, conflicts, data
  availability) and <app-group> appendices are kept as sections, in document
  order, because the systems keep them; <fn-group> footnotes and <glossary>
  are not.
"""

import os
import re
import argparse
from bs4 import BeautifulSoup
from tqdm import tqdm

from grobid_alignment_utils.latex_normalization import tex_math_to_text
from grobid_alignment_utils.text_normalization import (
    normalize_text_light as normalize_text,
)

# Elements whose whole subtree is non-body text (paragraphs inside them are
# never scored, on either side of the comparison).
REMOVED_SUBTREES = [
    "fig",
    "fig-group",
    "table-wrap",
    "table-wrap-group",
    "table",
    "disp-formula",
    "disp-formula-group",
    "array",
]

# Block-level elements that may sit inside a <p>; a space is inserted around
# them so the no-separator join does not glue "...end of sentence" to the first
# word of a list item or quotation.
BLOCK_LEVEL = [
    "p",
    "title",
    "label",
    "list",
    "list-item",
    "def-list",
    "def-item",
    "term",
    "def",
    "disp-quote",
    "statement",
    "boxed-text",
    "supplementary-material",
    "caption",
    "fn",
    "break",
]

LICENCE_RE = re.compile(r"^open access\b|creative commons", re.I)


def is_not_real_text(tag):
    """
    Returns True if tag is inside:
    - figure
    - table, table-wrap, rows, cells
    - captions
    """
    bad_tags = {
        "fig",
        "fig-group",
        "table-wrap",
        "table",
        "tbody",
        "thead",
        "tr",
        "td",
        "th",
        "caption",
        "graphic",
        "media",
    }
    parent = tag.parent
    while parent:
        if parent.name in bad_tags:
            return True
        parent = parent.parent
    return False


def _flatten_formulas(soup):
    """Replace inline formulas by their plain-text rendering.

    <inline-formula><alternatives><tex-math/><inline-graphic/></alternatives>
    becomes one text node holding the normalised math; MathML-only formulas are
    left alone (their text nodes already read as the rendered symbols).
    """
    for tm in soup.find_all("tex-math"):
        rendered = tex_math_to_text(tm.get_text())
        holder = tm.parent if tm.parent.name == "alternatives" else tm
        holder.replace_with(soup.new_string(rendered))
    # A formula with no text left (graphic-only) must still separate its
    # neighbouring words.
    for f in soup.find_all("inline-formula"):
        if not f.get_text().strip():
            f.replace_with(soup.new_string(" "))
    # A remaining <alternatives> (e.g. mml:math + inline-graphic) keeps only its
    # first textual alternative so the graphic's alt text is not scored twice.
    for alt in soup.find_all("alternatives"):
        keep = alt.find(["math", "mml:math", "textual-form"])
        if keep is not None:
            alt.replace_with(keep)


def _section_paragraphs(sec):
    """Paragraphs of a section in document order: direct <p> children and <p>
    nested in lists, quotations, boxes, statements, definitions -- but not
    those of a nested <sec> (emitted with that section) nor of figures/tables."""
    out = []
    for p in sec.find_all("p"):
        if is_not_real_text(p):
            continue
        parent = p.parent
        nested = False
        while parent is not None and parent is not sec:
            if parent.name in ("sec", "p", "ack", "notes", "app"):
                nested = True
                break
            parent = parent.parent
        if not nested:
            out.append(p)
    return out


def _text(tag) -> str:
    """Text of a paragraph or title with inline markup flattened, no separator."""
    return normalize_text(tag.get_text(""))


def xml_to_full_body_text(xml_path: str) -> str:
    with open(xml_path, "r", encoding="utf-8") as f:
        soup = BeautifulSoup(f, "xml")

    # Remove unwanted structures (leaving a space so neighbours stay apart)
    for tag in soup.find_all(REMOVED_SUBTREES):
        tag.replace_with(soup.new_string(" "))
    _flatten_formulas(soup)
    for tag in soup.find_all(BLOCK_LEVEL):
        tag.insert_before(soup.new_string(" "))
        tag.insert_after(soup.new_string(" "))

    body = soup.find("body")
    if body is None:
        return ""
    parts = []

    # Top-level paragraphs (including those nested in lists / boxes at body level)
    for p in _section_paragraphs(body):
        txt = _text(p)
        if txt:
            parts.append(txt)
    parts.append("")

    def extract_from_section(sec):
        if sec is None:
            return

        title = sec.find("title", recursive=False)
        if title:
            section_title = _text(title)
            parts.append(f"## {section_title}")

        for p in _section_paragraphs(sec):
            txt = _text(p)
            if txt:
                parts.append(txt)

        for subsec in sec.find_all("sec", recursive=False):
            extract_from_section(subsec)

        parts.append("")

    # Sections
    for sec in body.find_all("sec", recursive=False):
        extract_from_section(sec)

    # Include back-matter sections (e.g., acknowledgments, license, declarations),
    def extract_back(back):
        if back is None:
            return
        # Skip references entirely
        for ref in back.find_all("ref-list"):
            ref.decompose()
        # Acknowledgments
        for ack in back.find_all("ack", recursive=False):
            title = ack.find("title", recursive=False)
            heading = _text(title) if title else "Acknowledgments"
            paras = []
            for p in ack.find_all("p", recursive=False):
                if is_not_real_text(p):
                    continue
                txt = _text(p)
                if txt and not LICENCE_RE.search(txt):
                    paras.append(txt)
            if paras:
                parts.append(f"## {heading}")
                parts.extend(paras)
                parts.append("")
            for subsec in ack.find_all("sec", recursive=False):
                extract_from_section(subsec)

        # <sec>, <notes> and <app-group>/<app> in back behave like body <sec>,
        # in document order
        for el in back.find_all(["sec", "notes", "app-group"], recursive=False):
            if el.name == "app-group":
                for app in el.find_all("app", recursive=False):
                    extract_from_section(app)
            else:
                extract_from_section(el)

    back = soup.find("back")
    extract_back(back)
    body_text = "\n".join(parts)
    body_text = re.sub(r"\n{3,}", "\n\n", body_text).strip()
    return body_text


def extract_all(input_dir: str, output_dir: str):
    os.makedirs(output_dir, exist_ok=True)
    xml_files = []
    for root, _, files in os.walk(input_dir):
        for f in files:
            if f.lower().endswith((".xml", ".nxml")):
                xml_files.append(os.path.join(root, f))
    print(f"Found {len(xml_files)} XML files")
    for xml_path in tqdm(xml_files, desc="Extracting full BODY text"):
        try:
            txt = xml_to_full_body_text(xml_path)
            base = os.path.splitext(os.path.basename(xml_path))[0]
            out_path = os.path.join(output_dir, base + ".txt")
            with open(out_path, "w", encoding="utf-8") as out:
                out.write(txt)
        except Exception as e:
            print(f"Error processing {xml_path}: {e}")
    print(f"\n Done Extracted texts saved to: {output_dir}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Extract full body text from PMC JATS XML files"
    )
    parser.add_argument("input_dir", help="Path to directory containing XML files")
    parser.add_argument(
        "output_dir", help="Path to directory where text files will be saved"
    )

    args = parser.parse_args()

    extract_all(args.input_dir, args.output_dir)

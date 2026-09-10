import os
import json
import argparse

from grobid_alignment_utils.latex_normalization import normalize_latex
from grobid_alignment_utils.projection import (
    drop_bibliography,
    is_excluded_header,
    strip_markdown_emphasis,
    strip_front_matter_with_rule,
    write_rule_log,
)


# --- page order -------------------------------------------------------------
# The dotsOCR deployment concatenated the per-page JSON files with a plain
# sorted(), i.e. in lexicographic order of "page_0, page_1, page_10, page_11,
# ..., page_2, ...". Documents with more than ten pages therefore have their
# blocks out of order. The blocks carry no page number, so pages are
# re-segmented from the bounding boxes (a page starts where the y coordinate
# resets to the top without moving to a right-hand column; Page-header /
# Page-footer blocks mark the boundary) and the known permutation is undone.
_PAGE_ORDER_THRESHOLD = 10  # lexicographic == numeric order up to page_9
_MIN_PAGE_DROP = 0.02  # of the page height (a figure may end the previous page high up)


def _page_count(pdf_path):
    try:
        from pypdf import PdfReader

        return len(PdfReader(pdf_path).pages)
    except Exception:
        return None


def _page_breaks(blocks):
    """Candidate page breaks, best first: (score, index of first block of page)."""
    # bbox units are image pixels and page sizes vary, so thresholds are
    # relative to the page height seen in this document
    height = max((b["bbox"][3] for b in blocks), default=0) or 1
    width = max((b["bbox"][2] for b in blocks), default=0) or 1
    cand = []
    for i in range(1, len(blocks)):
        prev, cur = blocks[i - 1], blocks[i]
        y0, y1 = prev["bbox"][1], cur["bbox"][1]
        x0, x1 = prev["bbox"][0], cur["bbox"][0]
        drop = (y0 - y1) / height
        if drop < _MIN_PAGE_DROP:
            continue
        pc, cc = prev.get("category"), cur.get("category")
        if pc == cc and cc in ("Page-header", "Page-footer"):
            continue  # consecutive header (or footer) lines of the same page
        score = drop
        if x1 > x0 + 0.1 * width:  # jump to a right-hand column, not a new page
            score -= 1.0
        if cur.get("category") == "Page-header":
            score += 1.0
        if prev.get("category") == "Page-footer":
            score += 1.0
        cand.append((score, i))
    return sorted(cand, reverse=True)


def restore_page_order(blocks, n_pages):
    """Undo the lexicographic page concatenation. Returns (blocks, status)."""
    if not n_pages or n_pages <= _PAGE_ORDER_THRESHOLD:
        return blocks, "unchanged"
    cand = _page_breaks(blocks)
    if len(cand) < n_pages - 1:
        return blocks, "too-few-breaks"
    starts = sorted(i for _, i in cand[: n_pages - 1])
    bounds = [0] + starts + [len(blocks)]
    segments = [blocks[a:b] for a, b in zip(bounds, bounds[1:])]
    # segment j in the file holds the page whose name sorts j-th lexicographically
    order = sorted(range(n_pages), key=lambda k: f"page_{k}")
    by_page = {order[j]: seg for j, seg in enumerate(segments)}
    return [blk for k in range(n_pages) for blk in by_page[k]], "reordered"


def process_dotsOcr_json(input_dir, output_dir, pdf_dir=None):
    os.makedirs(output_dir, exist_ok=True)
    total_files = 0
    rules = {}
    page_log = {}

    for filename in os.listdir(input_dir):
        if not filename.endswith(".json"):
            continue

        json_path = os.path.join(input_dir, filename)
        total_files += 1

        try:
            with open(json_path, "r", encoding="utf-8") as f:
                data = json.load(f)
        except Exception as e:
            print(f"[ERROR] Reading {filename}: {e}")
            continue

        stem = os.path.splitext(filename)[0]
        if pdf_dir:
            n_pages = _page_count(os.path.join(pdf_dir, stem + ".pdf"))
            data, status = restore_page_order(data, n_pages)
            page_log[stem] = f"{n_pages}\t{status}"

        # ordered list of [heading, [paragraphs]] (heading None = text before
        # the first header); never keyed by title, so repeated headings are
        # kept as separate sections in document order
        sections = [[None, []]]
        in_excluded_section = False

        for block in data:
            category = block.get("category", "").strip()
            # one block = one paragraph = one output line (the scorers split on
            # newlines), so internal line breaks are collapsed
            text = strip_markdown_emphasis(
                normalize_latex(" ".join((block.get("text") or "").split()))
            )

            if not text:
                continue

            # Skip non-body categories entirely
            if category not in ("Section-header", "Text"):
                continue

            if category == "Section-header":
                if is_excluded_header(text):
                    in_excluded_section = True
                    continue

                # Strip markdown heading markers (e.g. "# ", "## ", "### ")
                clean_header = text.lstrip("# ").strip()
                in_excluded_section = False
                sections.append([clean_header, []])
                continue

            if category == "Text":
                # Skip text belonging to an excluded section
                if in_excluded_section:
                    continue
                sections[-1][1].append(text)
                continue

        output_lines = []

        for head, paras in sections:
            if head is None:
                if not paras:
                    continue
                output_lines.append("\n".join(paras))
                output_lines.append("")
            else:
                output_lines.append(f"## {head}")
                output_lines.append("\n".join(paras))
                output_lines.append("")

        full_text, rules[os.path.splitext(filename)[0]] = strip_front_matter_with_rule(
            "\n".join(output_lines)
        )
        full_text = drop_bibliography(full_text)

        output_path = os.path.join(output_dir, f"{os.path.splitext(filename)[0]}.txt")

        with open(output_path, "w", encoding="utf-8") as out:
            out.write(full_text)

        print(f"[OK] Saved: {output_path}")

    write_rule_log(output_dir, rules)
    if pdf_dir:
        with open(
            os.path.join(output_dir, "_page_order.tsv"), "w", encoding="utf-8"
        ) as out:
            out.write("document\tpages\tstatus\n")
            for doc in sorted(page_log):
                out.write(f"{doc}\t{page_log[doc]}\n")
    print(f"\nAll files processed successfully. Total processed: {total_files}")


def main():
    parser = argparse.ArgumentParser(
        description="Extract structured text from DOTS-OCR JSON files (references removed)."
    )
    parser.add_argument("--input", "-i", required=True, help="Input JSON directory")
    parser.add_argument("--output", "-o", required=True, help="Output TXT directory")
    parser.add_argument(
        "--pdf_dir",
        help="Source PDFs (for page counts); restores the page order the "
        "deployment scrambled for documents with more than ten pages",
    )
    args = parser.parse_args()

    process_dotsOcr_json(args.input, args.output, args.pdf_dir)


if __name__ == "__main__":
    main()

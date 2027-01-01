"""Write OCR words as an invisible text layer on a scanned PDF, like Tesseract.

GROBID reads text, not images. OCR engines other than Tesseract give lines and
words with their boxes, not a PDF, so this script writes those words, in
invisible ink, at their place on the page image.

The words are written the way Tesseract's own PDF renderer writes them
- Tesseract's invisible font (GlyphLessFont), taken from a PDF Tesseract makes
  of a blank page;
- text size = height of the line's box in points, rounded to a whole number;
- each word starts at its box and is stretched or squeezed to its width;
- a space after every word but the last of the line;
- the baseline at BASELINE_SHARE of the line's height above its bottom.

Only boxes are used, so every OCR engine goes through the same steps.

Right-to-left text (--rtl): a PDF holds its letters as they are drawn, from left
to right, and GROBID's PDF reader turns Arabic words around. OCR gives letters in
reading order, so without --rtl every Arabic word comes out backwards.

Usage:
  text_layer.py <scan.pdf> <words.json> <out.pdf> [--height-scale 1.0] [--rtl]
words.json holds one list of lines per page, boxes in pixels of the page image:
  [[{"box": [x0, y0, x1, y1], "words": [{"box": [...], "text": "..."}]}]]
"""

import argparse
import io
import json
import re
import subprocess
import tempfile
from functools import cache
from pathlib import Path

import pikepdf
from PIL import Image

BASELINE_SHARE = 0.238
FONT = "/f-0-0"
RTL_LETTER = re.compile("[\u0590-\u08ff\ufb1d-\ufdff\ufe70-\ufefc]")
# numbers and Latin text stay left to right inside a right-to-left word
LTR_RUN = re.compile(
    r"[0-9A-Za-z\u0660-\u0669]+(?:[.,:/@_-][0-9A-Za-z\u0660-\u0669]+)*"
)


@cache
def _font_pdf():
    with tempfile.TemporaryDirectory() as folder:
        blank = Path(folder) / "blank.png"
        Image.new("L", (64, 64), 255).save(blank)
        subprocess.run(
            ["tesseract", blank, Path(folder) / "font", "--dpi", "300", "pdf"],
            capture_output=True,
            check=True,
        )
        return (Path(folder) / "font.pdf").read_bytes()


def _hex(text):
    return text.encode("utf-16-be").hex().upper()


def drawn_order(text):
    """Letters of a right-to-left word in the order they are drawn on the page."""
    if not RTL_LETTER.search(LTR_RUN.sub("", text)):
        return text
    return LTR_RUN.sub(lambda m: m.group()[::-1], text)[::-1]


def _num(value):
    return f"{value:.2f}".rstrip("0").rstrip(".")


def page_text_ops(lines, img_w, img_h, page_w, page_h, height_scale=1.0, rtl=False):
    """PDF drawing instructions for the text layer of one page."""
    sx, sy = page_w / img_w, page_h / img_h
    ops = []
    for line in lines:
        words = [w for w in line["words"] if w["text"].strip()]
        if not words:
            continue
        _, y0, _, y1 = line["box"]
        height = y1 - y0
        size = max(1, round(height * height_scale * sy))
        base_y = page_h - (y1 - BASELINE_SHARE * height) * sy
        ops.append("BT\n3 Tr")  # 3 Tr: invisible ink
        prev_x = None
        for i, word in enumerate(words):
            text = word["text"].strip()
            if rtl:
                text = drawn_order(text)
            wx0, _, wx1, _ = word["box"]
            x = wx0 * sx
            # every glyph of the font is half an em wide: stretch to the box
            stretch = 100.0 * max(wx1 - wx0, 1) * sx / (size * 0.5 * len(text))
            if prev_x is None:
                ops.append(f"1 0 0 1 {_num(x)} {_num(base_y)} Tm {FONT} {size} Tf")
            else:
                ops.append(f"{_num(x - prev_x)} 0 Td")
            prev_x = x
            glyphs = text + (" " if i < len(words) - 1 else "")
            ops.append(f"{stretch:.3f} Tz [ <{_hex(glyphs)}> ] TJ")
        ops.append("ET")
    return "\n".join(ops)


def _image_size(page):
    """Pixel size of the page's full-page scan image."""
    for xobject in page.obj.Resources.XObject.values():
        if xobject.get("/Subtype") == "/Image":
            return int(xobject.Width), int(xobject.Height)
    raise ValueError("page has no image")


def add_text_layer(scan_pdf, pages, out_pdf, height_scale=1.0, rtl=False):
    """Write `pages` (lines and words per page) on `scan_pdf` into `out_pdf`."""
    pdf = pikepdf.open(scan_pdf)
    if len(pages) != len(pdf.pages):
        raise ValueError(f"OCR for {len(pages)} pages, PDF has {len(pdf.pages)}")
    with pikepdf.open(io.BytesIO(_font_pdf())) as font_pdf:
        font = pdf.copy_foreign(font_pdf.pages[0].Resources.Font[FONT])
    for page, lines in zip(pdf.pages, pages):
        img_w, img_h = _image_size(page)
        x0, y0, x1, y1 = (float(v) for v in page.mediabox)
        ops = page_text_ops(lines, img_w, img_h, x1 - x0, y1 - y0, height_scale, rtl)
        if not ops:
            continue
        if "/Font" not in page.obj.Resources:
            page.obj.Resources.Font = pikepdf.Dictionary()
        page.obj.Resources.Font[FONT] = font
        page.contents_add(pikepdf.Stream(pdf, ops.encode("latin-1")), prepend=False)
    pdf.save(out_pdf)


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("scan_pdf", type=Path)
    ap.add_argument("words_json", type=Path)
    ap.add_argument("out_pdf", type=Path)
    ap.add_argument("--height-scale", type=float, default=1.0)
    ap.add_argument("--rtl", action="store_true", help="right-to-left text")
    a = ap.parse_args()
    pages = json.loads(a.words_json.read_text())
    add_text_layer(a.scan_pdf, pages, a.out_pdf, a.height_scale, a.rtl)


if __name__ == "__main__":
    main()

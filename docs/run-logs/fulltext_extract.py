import sys
import os
import glob
import re
import warnings

warnings.filterwarnings("ignore")

# Cut a trailing reference/bibliography section so these tools aren't unfairly
# penalised vs the structure-aware converters (which also drop references).
_REF_RE = re.compile(r"^\s*(references|bibliography|literature cited)\s*$", re.I)


def cut_references(text):
    lines = text.split("\n")
    last = None
    for i, ln in enumerate(lines):
        if _REF_RE.match(ln):
            last = i
    if last is not None and last > len(lines) * 0.4:  # only if in the back part
        lines = lines[:last]
    return "\n".join(lines)


def normalize(text):
    text = cut_references(text)
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def extract_pymupdf(pdf):
    import fitz

    doc = fitz.open(pdf)
    t = "\n".join(page.get_text("text") for page in doc)
    doc.close()
    return t


def extract_pypdf(pdf):
    from pypdf import PdfReader

    reader = PdfReader(pdf)
    return "\n".join((p.extract_text() or "") for p in reader.pages)


def run(tool, pdf_dir, out_dir):
    os.makedirs(out_dir, exist_ok=True)
    fn = extract_pymupdf if tool == "pymupdf" else extract_pypdf
    pdfs = sorted(glob.glob(os.path.join(pdf_dir, "*.pdf")))
    ok = 0
    for p in pdfs:
        stem = os.path.splitext(os.path.basename(p))[0]
        outp = os.path.join(out_dir, stem + ".txt")
        if os.path.exists(outp):
            ok += 1
            continue
        try:
            txt = normalize(fn(p))
        except Exception:
            txt = ""
        with open(outp, "w", encoding="utf-8") as f:
            f.write(txt)
        ok += 1
    print(f"[{tool}] wrote {ok} txt files to {out_dir}")


if __name__ == "__main__":
    tool, pdf_dir, out_dir = sys.argv[1:4]
    run(tool, pdf_dir, out_dir)

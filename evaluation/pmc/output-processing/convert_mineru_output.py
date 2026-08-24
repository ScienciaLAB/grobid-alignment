import os
import json
import glob
import re
import argparse

from grobid_alignment_utils.text_normalization import normalize_header

# Headers to exclude: metadata (keywords), abstract and references.
# Compared against normalize_header() output (uppercase, stripped of numbering).
EXCLUDED_HEADERS = {"REFERENCES", "KEYWORDS", "ABSTRACT"}

# --- Inline-LaTeX normalization -------------------------------------------
# MinerU emits inline math as spaced-out LaTeX inside plain text blocks, e.g.
# "$5 0 \\%$" for "50%", "$\\alpha _ { 2 }$" for "α2", "$T _ { c }$" for "Tc".
# The JATS-derived ground truth is plain Unicode with flattened subscripts
# (percentages as "50%", greek as unicode, "IC50"/"Tc"), so we map MinerU's
# LaTeX to the same convention before scoring; otherwise raw markup mismatches
# the reference character-by-character and unfairly depresses every text metric.
_GREEK = {
    r"\alpha": "α",
    r"\beta": "β",
    r"\gamma": "γ",
    r"\delta": "δ",
    r"\epsilon": "ε",
    r"\varepsilon": "ε",
    r"\zeta": "ζ",
    r"\eta": "η",
    r"\theta": "θ",
    r"\vartheta": "θ",
    r"\iota": "ι",
    r"\kappa": "κ",
    r"\lambda": "λ",
    r"\mu": "μ",
    r"\nu": "ν",
    r"\xi": "ξ",
    r"\pi": "π",
    r"\rho": "ρ",
    r"\sigma": "σ",
    r"\tau": "τ",
    r"\upsilon": "υ",
    r"\phi": "φ",
    r"\varphi": "φ",
    r"\chi": "χ",
    r"\psi": "ψ",
    r"\omega": "ω",
    r"\Gamma": "Γ",
    r"\Delta": "Δ",
    r"\Theta": "Θ",
    r"\Lambda": "Λ",
    r"\Xi": "Ξ",
    r"\Pi": "Π",
    r"\Sigma": "Σ",
    r"\Phi": "Φ",
    r"\Psi": "Ψ",
    r"\Omega": "Ω",
}
_SYM = {
    r"\%": "%",
    r"\times": "×",
    r"\div": "÷",
    r"\pm": "±",
    r"\mp": "∓",
    r"\leq": "≤",
    r"\le": "≤",
    r"\geq": "≥",
    r"\ge": "≥",
    r"\neq": "≠",
    r"\approx": "≈",
    r"\sim": "~",
    r"\propto": "∝",
    r"\cdot": "·",
    r"\circ": "°",
    r"\deg": "°",
    r"\prime": "′",
    r"\infty": "∞",
    r"\rightarrow": "→",
    r"\to": "→",
    r"\leftarrow": "←",
    r"\ldots": "…",
    r"\cdots": "…",
    r"\bullet": "•",
    r"\ast": "*",
}
# Longest command names first so e.g. \varepsilon wins over \epsilon.
_TOKENS = sorted({**_GREEK, **_SYM}.items(), key=lambda kv: -len(kv[0]))
_WRAPPERS = re.compile(
    r"\\(?:mathrm|mathbf|mathit|mathsf|mathtt|mathcal|mathbb|mathfrak"
    r"|boldsymbol|operatorname|text|textrm|textbf|rm|bf|it)\b"
)
_FRAC = re.compile(r"\\[dt]?frac\s*\{([^{}]*)\}\s*\{([^{}]*)\}")
_SPACING = re.compile(r"\\quad|\\qquad|\\,|\\;|\\:|\\!|\\ |~|\\left|\\right")
_CMD = re.compile(r"\\[a-zA-Z]+")
_MATH = re.compile(r"\$\$(.+?)\$\$|\$(.+?)\$", re.DOTALL)


def _normalize_span(body: str) -> str:
    """Turn one inner LaTeX math string into plain Unicode text."""
    s = body
    for cmd, rep in _TOKENS:
        s = s.replace(cmd, rep)
    s = _WRAPPERS.sub("", s)
    s = _FRAC.sub(r"\1/\2", s)
    s = _SPACING.sub("", s)
    s = _CMD.sub("", s)  # drop any remaining commands, keep their braced args
    # flatten braces, sub/superscript markers, stray backslashes
    for ch in ("{", "}", "^", "_", "\\"):
        s = s.replace(ch, "")
    # MinerU space-separates every atom inside math; collapse those spaces
    return re.sub(r"\s+", "", s)


def normalize_latex(text: str) -> str:
    """Replace every ``$...$`` / ``$$...$$`` span with its plain-text rendering."""
    if "$" not in text:
        return text

    def repl(m: "re.Match") -> str:
        return _normalize_span(m.group(1) if m.group(1) is not None else m.group(2))

    return _MATH.sub(repl, text)


def is_excluded_header(text: str) -> bool:
    """True if the header should be excluded from output (references/keywords/abstract)."""
    return normalize_header(text) in EXCLUDED_HEADERS


def content_list_to_text(data, normalize_math: bool = True) -> str:
    """Convert a MinerU *_content_list.json (a flat list of blocks) to body text.

    MinerU blocks carry a ``type`` (text/table/image/equation) and, for text
    blocks, a ``text_level`` (an int for headings, absent/None for body). This
    mirrors convert_dotsOcr_output.py's Section-header/Text handling: keep only
    text blocks, treat text_level blocks as headers, and drop everything under an
    excluded header (references/keywords/abstract) and all non-text blocks
    (tables, figures, equations).
    """
    sections = {}
    current_section = None
    in_excluded_section = False

    for block in data:
        if block.get("type") != "text":
            # Skip tables, images, equations, etc.
            continue

        text = (block.get("text") or "").strip()
        if not text:
            continue

        if normalize_math:
            text = normalize_latex(text)

        if block.get("text_level"):  # truthy int -> heading
            if is_excluded_header(text):
                in_excluded_section = True
                continue
            clean_header = text.lstrip("# ").strip()
            current_section = clean_header
            in_excluded_section = False
            sections.setdefault(current_section, [])
        else:  # body paragraph
            if in_excluded_section:
                continue
            sections.setdefault(current_section, []).append(text)

    output_lines = []
    for head, paras in sections.items():
        if head is None:
            output_lines.append("\n".join(paras))
        else:
            output_lines.append(f"## {head}")
            output_lines.append("\n".join(paras))
        output_lines.append("")

    return "\n".join(output_lines).strip()


def process_mineru_output(input_dir, output_dir, normalize_math: bool = True):
    """Walk a MinerU output tree and write one <doc>.txt per document.

    MinerU writes <input_dir>/<doc>/auto/<doc>_content_list.json, so we glob
    recursively rather than listing a flat directory.
    """
    os.makedirs(output_dir, exist_ok=True)
    json_files = sorted(
        glob.glob(os.path.join(input_dir, "**", "*_content_list.json"), recursive=True)
    )
    total_files = 0

    for json_path in json_files:
        filename = os.path.basename(json_path)
        # <doc>_content_list.json -> <doc>
        doc_name = filename[: -len("_content_list.json")]

        try:
            with open(json_path, "r", encoding="utf-8") as f:
                data = json.load(f)
        except Exception as e:
            print(f"[ERROR] Reading {json_path}: {e}")
            continue

        full_text = content_list_to_text(data, normalize_math=normalize_math)

        output_path = os.path.join(output_dir, f"{doc_name}.txt")
        with open(output_path, "w", encoding="utf-8") as out:
            out.write(full_text)

        total_files += 1
        print(f"[OK] Saved: {output_path}")

    print(f"\nAll files processed successfully. Total processed: {total_files}")


def main():
    parser = argparse.ArgumentParser(
        description="Extract structured text from MinerU output "
        "(*_content_list.json), references/abstract/keywords removed."
    )
    parser.add_argument(
        "--input",
        "-i",
        required=True,
        help="MinerU output root (contains <doc>/auto/<doc>_content_list.json)",
    )
    parser.add_argument("--output", "-o", required=True, help="Output TXT directory")
    parser.add_argument(
        "--keep-latex",
        action="store_true",
        help="Keep inline LaTeX verbatim (default: normalize $...$ math to "
        "plain Unicode so it matches the plain-text ground truth).",
    )
    args = parser.parse_args()

    process_mineru_output(args.input, args.output, normalize_math=not args.keep_latex)


if __name__ == "__main__":
    main()

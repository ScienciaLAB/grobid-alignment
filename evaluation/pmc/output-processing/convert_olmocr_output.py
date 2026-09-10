import os
import argparse
import re

from grobid_alignment_utils.latex_normalization import normalize_latex
from grobid_alignment_utils.text_normalization import normalize_header

EXCLUDED_HEADERS = {
    "REFERENCES",
    "KEYWORDS",
    "ABSTRACT",
    "AUTHORS",
    "AUTHOR",
}


def is_excluded_header(text: str) -> bool:
    return normalize_header(text) in EXCLUDED_HEADERS


_INLINE_MATH = re.compile(r"\\\((.+?)\\\)|\\\[(.+?)\\\]", re.DOTALL)


def normalize_inline_math(text: str) -> str:
    """olmOCR writes inline math as \\( ... \\) (and \\[ ... \\]); render it as
    plain Unicode with the same normaliser used for MinerU and the reference."""
    text = _INLINE_MATH.sub(lambda m: "$" + (m.group(1) or m.group(2)) + "$", text)
    return normalize_latex(text)


def is_header(text: str) -> bool:
    if "\n" in text.strip() or len(text) > 200:
        return False
    text = text.strip()
    if text.startswith("#"):
        return True

    # Section numbers like "1 Introduction", "1.1 Something", "I. Something"
    if re.match(r"^(\d+(\.\d+)*|[A-Z]\.|[IVX]+\.)\s+[A-Z]", text):
        return True

    if text.isupper() and len(text) > 3:
        return True

    # Many document sections (like References, Funding) are just title-cased.
    if is_excluded_header(text):
        return True

    return False


def is_standalone_title(text: str) -> bool:
    """Check if text looks like a standalone title based on length only.
    Since blocks are already split by empty lines, a single short line = title."""
    text = text.strip()
    words = text.split()
    return (
        len(words) <= 10
        and len(text) <= 100
        and not text.endswith((".", ",", ";", ":", "?", "!"))
    )


def remove_html_tables_and_figures(content: str) -> str:
    """Remove all HTML tables and figures from content."""
    # Remove <table>...</table>
    content = re.sub(
        r"<table[^>]*>.*?</table>", "", content, flags=re.DOTALL | re.IGNORECASE
    )
    # Remove <figure>...</figure>
    content = re.sub(
        r"<figure[^>]*>.*?</figure>", "", content, flags=re.DOTALL | re.IGNORECASE
    )
    return content


def is_html_tag_line(line: str) -> bool:
    """Check if line is an HTML table or figure related tag."""
    patterns = [
        r"^</?table[^>]*>",
        r"^</?tr[^>]*>",
        r"^</?td[^>]*>",
        r"^</?th[^>]*>",
        r"^</?thead[^>]*>",
        r"^</?tbody[^>]*>",
        r"^</?figure[^>]*>",
        r"^</?figcaption[^>]*>",
        r"^</?img[^>]*>",
    ]
    return any(re.match(p, line, re.IGNORECASE) for p in patterns)


def is_markdown_table_line(line: str) -> bool:
    """Check if line is a markdown table line."""
    line = line.strip()
    # Pipe tables
    if "|" in line and line.count("|") >= 2:
        return True
    # Separator lines with pipes
    if re.match(r"^[\s|:\-]+$", line) and "-" in line and "|" in line:
        return True
    return False


def process_olmocr_md(input_dir, output_dir):
    os.makedirs(output_dir, exist_ok=True)
    total_files = 0

    # Regex to match FIGURE X, TABLE X, etc.
    fig_table_re = re.compile(r"^(FIGURE|TABLE|Fig\.|Table)\s+\d+", re.IGNORECASE)

    for filename in os.listdir(input_dir):
        if not filename.endswith(".md"):
            continue

        md_path = os.path.join(input_dir, filename)
        total_files += 1

        with open(md_path, "r", encoding="utf-8") as f:
            content = f.read()

        # Remove HTML tables and figures first
        content = remove_html_tables_and_figures(content)

        # Split markdown into structural blocks by double newlines
        # Each block is already isolated by empty lines - used for title detection
        blocks = re.split(r"\n\s*\n", content)

        output_lines = []
        in_excluded_section = False

        for block in blocks:
            block_stripped = block.strip()
            if not block_stripped:
                continue

            # Skip equation blocks entirely
            if block_stripped.startswith(r"\[") and block_stripped.endswith(r"\]"):
                continue

            lines = block.split("\n")
            new_lines = []
            skip_next = False

            for line in lines:
                line_stripped = line.strip()
                if not line_stripped:
                    continue

                if skip_next:
                    skip_next = False
                    continue

                # Skip image embedding tags (markdown)
                if line_stripped.startswith("!["):
                    continue

                # Skip HTML tags for tables/figures
                if is_html_tag_line(line_stripped):
                    continue

                # Skip markdown table lines
                if is_markdown_table_line(line_stripped):
                    continue

                # Skip inline math display block markers if they are on their own line
                if (
                    line_stripped == r"\["
                    or line_stripped == r"\]"
                    or line_stripped == "$$"
                ):
                    continue

                # Skip markdown tables (original check)
                if (
                    line_stripped.startswith("|")
                    or line_stripped.startswith(":-")
                    or line_stripped.startswith("---")
                ):
                    continue

                # If we hit a Figure or Table label, skip it and assume the NEXT line is the caption
                if fig_table_re.match(line_stripped):
                    skip_next = True
                    continue

                new_lines.append(line_stripped)

            if not new_lines:
                continue

            # Join the remaining lines into a single text body
            new_lines = [normalize_inline_math(line) for line in new_lines]
            block_text = " ".join(new_lines)

            is_hdr = False
            # We consider a block a header if it was originally just 1 line
            if len(new_lines) == 1:
                single_line = new_lines[0]
                if is_header(single_line):
                    is_hdr = True
                # Since blocks are split by empty lines, a single short line = standalone title
                elif is_standalone_title(single_line):
                    is_hdr = True

            if is_hdr:
                clean_header = re.sub(r"^#+\s*", "", new_lines[0]).strip()
                if is_excluded_header(clean_header):
                    in_excluded_section = True
                    continue
                else:
                    in_excluded_section = False
                    output_lines.append(f"## {clean_header}")
                    output_lines.append("")
            else:
                if in_excluded_section:
                    continue
                output_lines.append(block_text)
                output_lines.append("")

        output_path = os.path.join(output_dir, f"{os.path.splitext(filename)[0]}.txt")

        full_text = "\n".join(output_lines).strip()
        with open(output_path, "w", encoding="utf-8") as out:
            out.write(full_text)

        print(f"[OK] Saved: {output_path}")

    print(f"\nAll files processed successfully. Total processed: {total_files}")


def main():
    parser = argparse.ArgumentParser(
        description="Extract structured text from olmOCR MD files while filtering figures/tables/references."
    )
    parser.add_argument("--input", "-i", required=True, help="Input MD directory")
    parser.add_argument("--output", "-o", required=True, help="Output TXT directory")
    args = parser.parse_args()

    process_olmocr_md(args.input, args.output)


if __name__ == "__main__":
    main()

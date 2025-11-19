"""
Extract all body text (including subsections, subtitles, and paragraphs)
from PMC JATS XML files into simple structured text files.
"""

import os
import re
import unicodedata
import argparse
from bs4 import BeautifulSoup
from tqdm import tqdm


def normalize_text(t: str) -> str:
    t = unicodedata.normalize("NFKC", t)
    t = re.sub(r"\s+", " ", t)
    return t.strip()

def is_not_real_text(tag):
    """
    Returns True if tag is inside:
    - figure
    - table, table-wrap, rows, cells
    - captions
    - supplementary materials
    - boxed sidebars
    - permissions block
    — anything that should NOT appear in the final text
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
        "supplementary-material",
        "boxed-text",
        "permissions",
        "attrib",
        "label"
    }
    parent = tag.parent
    while parent:
        if parent.name in bad_tags:
            return True
        parent = parent.parent
    return False

def extract_abstract(soup) -> str:
    abstract = soup.find("abstract")
    if not abstract:
        return ""
    parts = ["## Abstract"]
    secs = abstract.find_all("sec", recursive=False)
    if secs:
        for sec in secs:
            title = sec.find("title", recursive=False)
            if title:
                title_txt = normalize_text(title.get_text(" ", strip=True))
                if title_txt:
                    parts.append(title_txt)

            for p in sec.find_all("p", recursive=False):
                if is_not_real_text(p):
                    continue  # skip figure/table captions

                txt = normalize_text(p.get_text(" ", strip=True))
                if txt:
                    parts.append(txt)

        return "\n".join(parts) + "\n\n"

    for p in abstract.find_all("p", recursive=False):
        txt = normalize_text(p.get_text(" ", strip=True))
        if txt:
            parts.append(txt)

    return "\n".join(parts) + "\n\n"




def xml_to_full_body_text(xml_path: str) -> str:
    with open(xml_path, "r", encoding="utf-8") as f:
        soup = BeautifulSoup(f, "xml")
    # REMOVE unwanted structures BEFORE processing anything
    for tag in soup.find_all(["fig", "fig-group", "table-wrap", "table", "boxed-text", "supplementary-material"]):
        tag.decompose()

    # Extract abstract (NEW)
    abstract_text = extract_abstract(soup)

    parts = []
    body = soup.find("body")

    if not body:
        return abstract_text  # return only abstract if no body exists
    # FIRST: extract top-level paragraphs inside <body>
    for p in body.find_all("p", recursive=False):
        if is_not_real_text(p):
            continue
        txt = normalize_text(p.get_text(" ", strip=True))
        if txt:
            parts.append(txt)
    parts.append("")

    def extract_from_section(sec):
        title = sec.find("title", recursive=False)
        if title:
            section_title = normalize_text(title.get_text(' ', strip=True))
            parts.append(f"## {section_title}")
        for p in sec.find_all("p", recursive=False):
            if is_not_real_text(p):
                continue
            txt = normalize_text(p.get_text(" ", strip=True))
            if txt:
                parts.append(txt)

        for subsec in sec.find_all("sec", recursive=False):
            extract_from_section(subsec)

        parts.append("")

    for sec in body.find_all("sec", recursive=False):
        extract_from_section(sec)

    if not parts:
        for p in body.find_all("p"):
            if is_not_real_text(p):
                continue

            txt = normalize_text(p.get_text(" ", strip=True))
            if txt:
                parts.append(txt)


    body_text = "\n".join(parts)
    body_text = re.sub(r"\n{3,}", "\n\n", body_text).strip()

    return abstract_text + body_text  # NEW: prepend abstract


def extract_all(input_dir: str, output_dir: str):
    os.makedirs(output_dir, exist_ok=True)
    xml_files = []

    for root, _, files in os.walk(input_dir):
        for f in files:
            if f.lower().endswith((".xml", ".nxml")):
                xml_files.append(os.path.join(root, f))

    print(f"🔍 Found {len(xml_files)} XML files")

    for xml_path in tqdm(xml_files, desc="Extracting full BODY text + ABSTRACT"):
        try:
            txt = xml_to_full_body_text(xml_path)
            base = os.path.splitext(os.path.basename(xml_path))[0]
            out_path = os.path.join(output_dir, base + ".txt")
            with open(out_path, "w", encoding="utf-8") as out:
                out.write(txt)
        except Exception as e:
            print(f"Error processing {xml_path}: {e}")

    print(f"\n Done! Extracted texts saved to: {output_dir}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Extract full body text + abstract from PMC JATS XML files"
    )
    parser.add_argument("input_dir", help="Path to directory containing XML files")
    parser.add_argument("output_dir", help="Path to directory where text files will be saved")

    args = parser.parse_args()

    extract_all(args.input_dir, args.output_dir)

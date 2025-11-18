"""
Extract all body text (including subsections, subtitles, and paragraphs)
from PMC JATS XML files into simple structured text files.

Output example:

    [Introduction]
    Paragraph 1
    Paragraph 2

    [2. Results]
    Paragraphs...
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


def xml_to_full_body_text(xml_path: str) -> str:
    with open(xml_path, "r", encoding="utf-8") as f:
        soup = BeautifulSoup(f, "xml")

    parts = []
    body = soup.find("body")

    if not body:
        return ""

    def extract_from_section(sec):
        title = sec.find("title", recursive=False)
        if title:
            section_title = normalize_text(title.get_text(' ', strip=True))
            parts.append(f"## {section_title}")
        for p in sec.find_all("p", recursive=False):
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
            txt = normalize_text(p.get_text(" ", strip=True))
            if txt:
                parts.append(txt)

    text = "\n".join(parts)
    text = re.sub(r"\n{3,}", "\n\n", text).strip()
    return text


def extract_all(input_dir: str, output_dir: str):
    os.makedirs(output_dir, exist_ok=True)
    xml_files = []

    for root, _, files in os.walk(input_dir):
        for f in files:
            if f.lower().endswith((".xml", ".nxml")):
                xml_files.append(os.path.join(root, f))

    print(f"🔍 Found {len(xml_files)} XML files")

    for xml_path in tqdm(xml_files, desc="Extracting full BODY text"):
        try:
            txt = xml_to_full_body_text(xml_path)
            base = os.path.splitext(os.path.basename(xml_path))[0]
            out_path = os.path.join(output_dir, base + ".txt")
            with open(out_path, "w", encoding="utf-8") as out:
                out.write(txt)
        except Exception as e:
            print(f"Error processing {xml_path}: {e}")

    print(f"\n Done! Extracted BODY texts saved to: {output_dir}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Extract full body text from PMC JATS XML files"
    )
    parser.add_argument("input_dir", help="Path to directory containing XML files")
    parser.add_argument("output_dir", help="Path to directory where text files will be saved")

    args = parser.parse_args()

    extract_all(args.input_dir, args.output_dir)

import os
import argparse
from lxml import etree

NS = {"tei": "http://www.tei-c.org/ns/1.0"}

SKIP_SECTIONS = {
    "references",
    "acknowledgment",
    "acknowledgements",
    "supplementary material",
}


def extract_clean_text(xml_path):
    parser = etree.XMLParser(remove_blank_text=True)
    tree = etree.parse(xml_path, parser)
    root = tree.getroot()

    output_lines = []

    divs = root.xpath("//tei:text/tei:body/tei:div", namespaces=NS)

    for div in divs:
        #  Section title
        head = div.find("tei:head", namespaces=NS)
        if head is not None:
            heading = "".join(head.itertext()).strip()
            if heading.lower() in SKIP_SECTIONS:
                continue
            output_lines.append(f"## {heading}")

        #  Paragraphs (exclude figures/tables/formulas)
        paragraphs = div.xpath(
            ".//tei:p[not(ancestor::tei:figure) "
            "and not(ancestor::tei:table) "
            "and not(ancestor::tei:formula)]",
            namespaces=NS,
        )

        for p in paragraphs:
            text = " ".join(p.itertext()).strip()
            if text:
                output_lines.append(text)
                output_lines.append("")

    return "\n".join(output_lines).strip()


def process_directory(input_dir, output_dir):
    os.makedirs(output_dir, exist_ok=True)

    files = [f for f in os.listdir(input_dir) if f.endswith(".xml")]
    print(f"Processing {len(files)} TEI files...\n")

    for f in files:
        in_path = os.path.join(input_dir, f)

        # Remove ALL known suffixes
        stem = f
        for suffix in [".xml", ".tei", ".grobid"]:
            if stem.lower().endswith(suffix):
                stem = stem[: -len(suffix)]

        out_path = os.path.join(output_dir, f"{stem}.txt")

        try:
            text = extract_clean_text(in_path)
            with open(out_path, "w", encoding="utf-8") as out:
                out.write(text)
            print(f"✓ {f} → {stem}.txt")
        except Exception as e:
            print(f"✗ {f} — {e}")

    print("\nDone.")


def main():
    parser = argparse.ArgumentParser(description="Professional GROBID TEI cleaner")
    parser.add_argument(
        "-i", "--input", required=True, help="Directory with TEI XML files"
    )
    parser.add_argument(
        "-o", "--output", required=True, help="Output directory for TXT files"
    )
    args = parser.parse_args()

    process_directory(args.input, args.output)


if __name__ == "__main__":
    main()

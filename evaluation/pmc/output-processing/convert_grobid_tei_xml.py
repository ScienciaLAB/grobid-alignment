import os
import argparse
from lxml import etree

NS = {"tei": "http://www.tei-c.org/ns/1.0"}

# Sections to skip entirely
SKIP_SECTIONS = {
    "references",
}


def extract_tei_text(xml_path):
    parser = etree.XMLParser(remove_blank_text=True)
    tree = etree.parse(xml_path, parser)
    root = tree.getroot()

    output_lines = []

    #  BODY
    for div in root.xpath("//tei:text/tei:body//tei:div", namespaces=NS):
        head = div.find("tei:head", namespaces=NS)
        skip_this_div = False
        heading = None
        if head is not None:
            heading = "".join(head.itertext()).strip()
            if heading.lower() in SKIP_SECTIONS:
                skip_this_div = True  # skip heading + paragraphs

        if skip_this_div:
            continue
        if heading is not None:
            output_lines.append(f"## {heading}")
        for p in div.xpath(
            ".//tei:p[not(ancestor::tei:figure) "
            "and not(ancestor::tei:table) "
            "and not(ancestor::tei:formula)]",
            namespaces=NS,
        ):
            text = " ".join(p.itertext()).strip()
            text = " ".join(text.split())
            if text:
                output_lines.append(text)
                output_lines.append("")

    #  BACK
    back = root.find(".//tei:text/tei:back", namespaces=NS)
    if back is not None:
        # Get ALL divs in back (including nested)
        for div in back.xpath(".//tei:div", namespaces=NS):
            div_type = div.get("type", "").lower()

            # Skip references
            if div_type in SKIP_SECTIONS:
                continue

            # Skip listOrg (just org IDs)
            if div_type == "funding":
                list_org = div.find(".//{http://www.tei-c.org/ns/1.0}listOrg")
                if list_org is not None:
                    continue

            head = div.find("tei:head", namespaces=NS)
            heading = None
            if head is not None:
                heading = "".join(head.itertext()).strip()
                if heading.lower() in SKIP_SECTIONS:
                    continue
                output_lines.append(f"## {heading}")

            for p in div.xpath(
                ".//tei:p[not(ancestor::tei:figure) "
                "and not(ancestor::tei:table) "
                "and not(ancestor::tei:formula)]",
                namespaces=NS,
            ):
                text = " ".join(p.itertext()).strip()
                text = " ".join(text.split())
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
        stem = f
        for suffix in [".xml", ".tei", ".grobid"]:
            if stem.lower().endswith(suffix):
                stem = stem[: -len(suffix)]
        out_path = os.path.join(output_dir, f"{stem}.txt")

        try:
            text = extract_tei_text(in_path)
            with open(out_path, "w", encoding="utf-8") as out:
                out.write(text)
            print(f"✓ {f} → {stem}.txt")
        except Exception as e:
            print(f"✗ {f} — {e}")

    print("\nDone.")


def main():
    parser = argparse.ArgumentParser(description="Extract text from TEI XML")
    parser.add_argument("-i", "--input", required=True, help="Input directory")
    parser.add_argument("-o", "--output", required=True, help="Output directory")
    args = parser.parse_args()
    process_directory(args.input, args.output)


if __name__ == "__main__":
    main()

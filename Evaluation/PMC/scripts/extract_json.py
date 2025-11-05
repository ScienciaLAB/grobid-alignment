"""
Enhanced JATS XML → Structured JSON

Usage:
    python extract_json.py --input_dir ./pmc_sample --output_dir ./json_from_xml
"""

import json
import argparse
from pathlib import Path
from bs4 import BeautifulSoup


def parse_jats(xml_path):
    with open(xml_path, "r", encoding="utf-8") as f:
        soup = BeautifulSoup(f, "xml")
    biblio = {}
    # Title
    title = soup.find("article-title")
    if title:
        biblio["title"] = title.get_text(" ", strip=True)

    # Authors
    authors = []
    for contrib in soup.find_all("contrib", {"contrib-type": "author"}):
        name_tag = contrib.find("name")
        if name_tag:
            surname = name_tag.find("surname")
            given = name_tag.find("given-names")
            full_name = f"{surname.text if surname else ''} {given.text if given else ''}".strip()
            authors.append(full_name)
    biblio["authors"] = authors

    # DOI
    doi_tag = soup.find("article-id", {"pub-id-type": "doi"})
    if doi_tag:
        biblio["doi"] = doi_tag.text.strip()

    # Publication date
    pub_date = soup.find("pub-date")
    if pub_date:
        year = pub_date.find("year")
        month = pub_date.find("month")
        day = pub_date.find("day")
        biblio["publication_date"] = "-".join(
            filter(None, [
                year.text if year else "",
                month.text.zfill(2) if month else "",
                day.text.zfill(2) if day else ""
            ])
        )

    # Journal and publisher
    journal = soup.find("journal-title")
    if journal:
        biblio["journal"] = journal.text.strip()

    publisher = soup.find("publisher-name")
    if publisher:
        biblio["publisher"] = publisher.text.strip()

    # Affiliations
    affs = []
    for aff in soup.find_all("aff"):
        affs.append(aff.get_text(" ", strip=True))
    if affs:
        biblio["affiliations"] = affs

    # Keywords
    keywords = [kw.get_text(" ", strip=True) for kw in soup.find_all("kwd")]
    if keywords:
        biblio["keywords"] = keywords

    # Abstracts
    abstract_list = []
    for abs_tag in soup.find_all("abstract"):
        abs_text = " ".join(abs_tag.stripped_strings)
        if abs_text:
            abstract_list.append({
                "id": len(abstract_list),
                "text": abs_text,
                "coords": [],
                "refs": []
            })

    # Sections and paragraphs
    body_paragraphs = []
    for sec in soup.find_all("sec"):
        sec_title = sec.find("title")
        sec_name = sec_title.get_text(" ", strip=True) if sec_title else None
        for p in sec.find_all("p"):
            txt = " ".join(p.stripped_strings)
            if txt:
                body_paragraphs.append({
                    "id": f"p_{len(body_paragraphs):04d}",
                    "section": sec_name,
                    "text": txt,
                    "coords": [],
                })

    # References
    refs = []
    for ref in soup.find_all("ref"):
        ref_text = ref.get_text(" ", strip=True)
        label = ref.find("label")
        refs.append({
            "id": ref.get("id", f"ref_{len(refs):04d}"),
            "label": label.text if label else None,
            "text": ref_text
        })

    # Acknowledgments
    ack_section = soup.find("ack")
    ack_text = ack_section.get_text(" ", strip=True) if ack_section else None

    result = {
        "level": "paragraph",
        "biblio": biblio,
        "abstract": abstract_list,
        "body_text": body_paragraphs,
        "references": refs,
    }

    if ack_text:
        result["acknowledgements"] = ack_text

    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--input_dir", required=True, help="Path to folder containing .nxml/.xml files (recursively)")
    parser.add_argument("--output_dir", required=True, help="Path to save JSON files")
    args = parser.parse_args()

    input_dir = Path(args.input_dir)
    output_dir = Path(args.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    xml_files = list(input_dir.rglob("*.nxml")) + list(input_dir.rglob("*.xml"))

    if not xml_files:
        print(f"⚠️ No XML files found in {input_dir}")
    else:
        print(f"📄 Found {len(xml_files)} XML files. Processing...")

    for xml_path in xml_files:
        try:
            data = parse_jats(xml_path)
            out_path = output_dir / (xml_path.stem + ".json")
            with open(out_path, "w", encoding="utf-8") as f:
                json.dump(data, f, indent=2, ensure_ascii=False)
            print(f"✅ Saved: {out_path.name}")
        except Exception as e:
            print(f"❌ Error processing {xml_path.name}: {e}")

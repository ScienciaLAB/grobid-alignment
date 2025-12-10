import os
import csv
import xml.etree.ElementTree as ET

PMC_DIR = "/Users/mandamac1/Downloads/grobid-alignment/data/evaluation/pmc_oa/nxml_2000_PMC"
OUTPUT_CSV = "pmc_pubnet_dois.csv"
FAILED_CSV = "pmc_missing_dois.csv" 


def extract_pmc_metadata(xml_path):
    try:
        tree = ET.parse(xml_path)
        root = tree.getroot()
        namespaces = {}
        if root.tag.startswith('{'):
            uri = root.tag.split('}')[0][1:]
            namespaces['ns'] = uri
            title_el = root.find(".//ns:article-title", namespaces)
            doi_elements = root.findall(".//ns:article-id[@pub-id-type='doi']", namespaces)
        else:
            title_el = root.find(".//article-title")
            doi_elements = root.findall(".//article-id[@pub-id-type='doi']")
        if (title_el is None or title_el.text is None) and not doi_elements:
            try:
                title_el = root.find(".//*[local-name()='article-title']")
                doi_elements = root.findall(".//*[local-name()='article-id'][@pub-id-type='doi']")
            except Exception:
                pass  

        title = ""
        if title_el is not None and title_el.text:
            title_parts = [title_el.text or ""]
            for child in title_el:
                if child.text:
                    title_parts.append(child.text)
                if child.tail:
                    title_parts.append(child.tail)
            title = "".join(title_parts).strip()

        # Extract DOIs
        dois = []
        for el in doi_elements:
            if el.text and el.text.strip():
                dois.append(el.text.strip())

        return title, dois

    except ET.ParseError as e:
        print(f"XML parse error in {xml_path}: {e}")
        return "", []
    except Exception as e:
        print(f"Unexpected error parsing {xml_path}: {e}")
        return "", []


def main():
    if not os.path.isdir(PMC_DIR):
        print(f"Error: PMC_DIR does not exist: {PMC_DIR}")
        return

    rows = []
    failed_files = []  

    xml_files = [f for f in os.listdir(PMC_DIR) if f.endswith(".nxml")]

    if not xml_files:
        print(f"Warning: No .nxml files found in {PMC_DIR}")
        return

    for fname in xml_files:
        file_path = os.path.join(PMC_DIR, fname)
        title, dois = extract_pmc_metadata(file_path)

        if not dois:
            failed_files.append([fname, title]) 
            rows.append([fname, title, ""])
        else:
            for doi in dois:
                rows.append([fname, title, doi])

    try:
        with open(OUTPUT_CSV, "w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow(["file_name", "article_title", "extracted_dois"])
            writer.writerows(rows)
        print(f"Successfully saved {len(rows)} row(s) to: {OUTPUT_CSV}")
        if rows:
            print(f"Example: {rows[0]}")
    except Exception as e:
        print(f"Failed to write CSV: {e}")

    if failed_files:
        try:
            with open(FAILED_CSV, "w", newline="", encoding="utf-8") as f:
                writer = csv.writer(f)
                writer.writerow(["file_name", "article_title"])
                writer.writerows(failed_files)
            print(f"\nSaved {len(failed_files)} files with NO DOI to: {FAILED_CSV}")
        except Exception as e:
            print(f"Failed to write failed CSV: {e}")

    # Print summary
    print("\n DOI Extraction Failures ")
    print(f"Number of files with NO DOI: {len(failed_files)}")
    for fname, _ in failed_files:
        print(fname)


if __name__ == "__main__":
    main()

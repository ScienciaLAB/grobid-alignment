import os
import tarfile
import shutil
import requests
from pathlib import Path

BASE_DIR = Path("../data/pmc_oa")
TAR_DIR = BASE_DIR / "tar"
EXTRACTED_DIR = BASE_DIR / "extracted_tar"
PDF_DIR = BASE_DIR / "PDFs"
XML_DIR = BASE_DIR / "XMLs"

BASE_URL = "https://ftp.ncbi.nlm.nih.gov/pub/pmc/oa_package/00/00/"


def download_pmc_tar_files(limit=100):
    TAR_DIR.mkdir(parents=True, exist_ok=True)
    print(f"Downloading up to {limit} PMC tar.gz files from {BASE_URL}")
    try:
        resp = requests.get(BASE_URL)
        resp.raise_for_status()
    except Exception as e:
        print(f"Failed to access {BASE_URL}: {e}")
        return
    # Extract .tar.gz
    links = [line.split('"')[1] for line in resp.text.splitlines() if ".tar.gz" in line]
    if not links:
        print("No .tar.gz links found.")
        return

    for i, tar_name in enumerate(links[:limit]):
        url = BASE_URL + tar_name
        save_path = TAR_DIR / tar_name
        print(f"({i + 1}/{min(limit, len(links))}) Downloading: {url}")
        try:
            r = requests.get(url, stream=True)
            r.raise_for_status()
            with open(save_path, "wb") as f:
                for chunk in r.iter_content(chunk_size=8192):
                    f.write(chunk)
        except Exception as e:
            print(f"Failed to download {tar_name}: {e}")
            continue

    print(f"✅ Download complete. Files saved in {TAR_DIR}\n")


def extract_tar_files():
    """Extract all .tar.gz files into separate subfolders."""
    if not TAR_DIR.exists():
        print(f"Directory not found: {TAR_DIR}")
        return

    EXTRACTED_DIR.mkdir(parents=True, exist_ok=True)
    PDF_DIR.mkdir(parents=True, exist_ok=True)
    XML_DIR.mkdir(parents=True, exist_ok=True)

    for tar_path in TAR_DIR.glob("*.tar.gz"):
        folder_name = tar_path.stem.replace(".tar", "")
        dest_folder = EXTRACTED_DIR / folder_name
        dest_folder.mkdir(parents=True, exist_ok=True)

        print(f"Extracting {tar_path.name} → {dest_folder}")
        try:
            with tarfile.open(tar_path, "r:gz") as tar:
                tar.extractall(path=dest_folder)
        except Exception as e:
            print(f"Failed to extract {tar_path}: {e}")

    print("Extraction complete.\n")


def collect_pdfs_and_xmls():
    """Collect all PDFs and NXMLs into dedicated folders."""
    count_pdf = 0
    count_xml = 0

    for root, _, files in os.walk(EXTRACTED_DIR):
        for file in files:
            src_path = Path(root) / file
            if file.lower().endswith(".pdf"):
                shutil.copy2(src_path, PDF_DIR / file)
                count_pdf += 1
            elif file.lower().endswith(".nxml"):
                shutil.copy2(src_path, XML_DIR / file)
                count_xml += 1

    print(f"Collected {count_pdf} PDFs and {count_xml} NXMLs.")
    print(f"PDFs in: {PDF_DIR}")
    print(f"XMLs in: {XML_DIR}\n")


def match_pdf_to_xml():
    """Remove PDFs without a matching .nxml file."""
    pdf_files = list(PDF_DIR.glob("*.pdf"))
    xml_basenames = {xml.stem for xml in XML_DIR.glob("*.nxml")}
    deleted = 0

    for pdf in pdf_files:
        if pdf.stem not in xml_basenames:
            print(f"Deleting unmatched PDF: {pdf.name}")
            pdf.unlink()
            deleted += 1

    print(f"Cleanup complete. Removed {deleted} unmatched PDFs.")
    print("Only matched PDFs remain.\n")


def main():
    print("Starting PMC OA Download + Extraction + Matching pipeline...\n")
    download_pmc_tar_files(limit=100)
    extract_tar_files()
    collect_pdfs_and_xmls()
    match_pdf_to_xml()
    print("Pipeline finished successfully.")


if __name__ == "__main__":
    main()


PDF_DIR="./pmc_oa/PDFs"
XML_DIR="./pmc_oa/XMLs"

for pdf in "$PDF_DIR"/*.pdf; do
    base=$(basename "$pdf" .pdf)
    if [ ! -f "$XML_DIR/$base.nxml" ]; then
        echo "Deleting unmatched PDF: $pdf"
        rm "$pdf"
    fi
done

echo "Cleanup complete. Only PDFs with matching XMLs remain."

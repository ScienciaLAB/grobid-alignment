
# Directory where tar files are located
TAR_DIR="./pmc_oa/tar"

BASE_DIR="./pmc_oa"

if [ ! -d "$TAR_DIR" ]; then
    echo "Directory $TAR_DIR not found!"
    exit 1
fi

mkdir -p "$BASE_DIR/extracted_tar" "$BASE_DIR/PDFs" "$BASE_DIR/XMLs"

# Extract each tar.gz into its own folder under extracted_tar
for tarfile in "$TAR_DIR"/*.tar.gz; do
    folder_name=$(basename "${tarfile%.tar.gz}")   
    mkdir -p "$BASE_DIR/extracted_tar/$folder_name"

    echo "Extracting $tarfile into $BASE_DIR/extracted_tar/$folder_name..."
    tar -xvzf "$tarfile" -C "$BASE_DIR/extracted_tar/$folder_name"
done

# Recursively copy PDFs and XMLs from all extracted folders to main PDF/XML folders
find "$BASE_DIR/extracted_tar" -type f -name "*.pdf" -exec cp -n {} "$BASE_DIR/PDFs/" \;
find "$BASE_DIR/extracted_tar" -type f -name "*.nxml" -exec cp -n {} "$BASE_DIR/XMLs/" \;

echo "Extraction and sorting complete."
echo "All PDFs are in $BASE_DIR/PDFs"
echo "All XMLs are in $BASE_DIR/XMLs"

import pandas as pd
import argparse


def normalize_doi(doi):
    return doi.strip().lower().rstrip(".;,")


def load_dois(csv_file):
    df = pd.read_csv(csv_file)
    doi_set = set()
    for dois in df["extracted_dois"]:
        if pd.isna(dois):
            continue
        for d in str(dois).split(","):
            if d.strip():
                doi_set.add(normalize_doi(d))
    return doi_set


def main():
    parser = argparse.ArgumentParser(
        description="Check DOI overlap between evaluation and training datasets."
    )
    parser.add_argument("pmc_csv", help="Path to PMC CSV file (evaluation dataset).")
    parser.add_argument(
        "model_doi_csv", help="Path to model CSV file (training dataset)."
    )
    args = parser.parse_args()

    # Load DOIs
    pmc_dois = load_dois(args.pmc_csv)
    model_dois = load_dois(args.model_doi_csv)

    # Compute overlap intersection between dois list
    overlap = pmc_dois.intersection(model_dois)

    print(" DOI Contamination Check")
    print(f"Total PMC DOIs: {len(pmc_dois)}")
    print(f"Total model DOIs: {len(model_dois)}")
    print(f"Number of overlapping DOIs: {len(overlap)}")
    if overlap:
        print("\nOverlapping DOIs:")
        for doi in overlap:
            print(doi)
    else:
        print("No overlap detected. Evaluation set is clean.")


if __name__ == "__main__":
    main()

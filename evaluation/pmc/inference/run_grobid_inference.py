import os
import logging
import argparse
import time
import tempfile
from pathlib import Path
from dotenv import load_dotenv
from grobid_client.grobid_client import GrobidClient

from grobid_alignment_utils.formatting import format_seconds


def main():
    parser = argparse.ArgumentParser(
        description="Run GROBID fulltext processing on a folder of PDFs and measure runtime."
    )
    parser.add_argument(
        "--input",
        "-i",
        required=True,
        help="Path to the input directory containing PDF files.",
    )
    parser.add_argument(
        "--output",
        "-o",
        required=True,
        help="Path to the output directory for GROBID results.",
    )
    parser.add_argument(
        "--threads",
        "-n",
        type=int,
        default=2,
        help="Number of parallel threads for processing (default: 2).",
    )
    parser.add_argument(
        "--force",
        action="store_true",
        help="Reprocess all files even if output already exists.",
    )
    args = parser.parse_args()

    load_dotenv()
    GROBID_SERVER = os.getenv("GROBID_SERVER")

    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s - %(levelname)s - %(message)s",
        handlers=[logging.StreamHandler()],
    )
    logger = logging.getLogger(__name__)

    try:
        logger.info("Starting GROBID processing setup...")

        os.makedirs(args.output, exist_ok=True)

        # Count number of PDFs
        input_path = Path(args.input)
        output_path = Path(args.output)
        pdf_files = sorted(input_path.glob("*.pdf"))
        num_total = len(pdf_files)
        if num_total == 0:
            logger.warning("No PDF files found in the input directory.")
            return

        # Skip already-processed files unless --force
        input_dir_to_use = args.input
        tmp_dir = None
        if not args.force:
            remaining = [
                p for p in pdf_files if not (output_path / f"{p.stem}.json").exists()
            ]
            skipped = num_total - len(remaining)
            if skipped:
                logger.info(
                    f"Skipping {skipped} already-processed files "
                    f"(use --force to reprocess)"
                )
            if not remaining:
                logger.info("Nothing to process.")
                return
            if skipped > 0:
                # Create temp dir with symlinks to unprocessed PDFs
                tmp_dir = tempfile.mkdtemp(prefix="grobid_input_")
                for p in remaining:
                    os.symlink(p.resolve(), os.path.join(tmp_dir, p.name))
                input_dir_to_use = tmp_dir
            pdf_files = remaining

        num_docs = len(pdf_files)

        client = GrobidClient(grobid_server=GROBID_SERVER, timeout=300)

        logger.info(
            f"Initialized GROBID client with server: {client.config['grobid_server']}"
        )
        logger.info(f"Found {num_docs} PDF files to process.")
        logger.info(f"Threads: {args.threads}")

        # Start timer
        start_time = time.perf_counter()

        client.process(
            service="processFulltextDocument",
            input_path=input_dir_to_use,
            output=args.output,
            json_output=True,
            n=args.threads,
        )

        # Clean up temp dir
        if tmp_dir:
            import shutil

            shutil.rmtree(tmp_dir, ignore_errors=True)

        # Stop timer
        end_time = time.perf_counter()
        total_time = end_time - start_time
        avg_time = total_time / num_docs if num_docs else 0

        logger.info("=======================================")
        logger.info(" GROBID processing completed successfully.")
        logger.info(f" Total documents processed: {num_docs}")
        logger.info(
            f" Total runtime: {format_seconds(total_time)} ({total_time:.2f} seconds)"
        )
        logger.info(
            f" Average time per document: {format_seconds(avg_time)} ({avg_time:.2f} seconds)"
        )
        logger.info("=======================================")

    except Exception as e:
        logger.error(f"Error during GROBID processing: {e}", exc_info=True)
        raise


if __name__ == "__main__":
    main()

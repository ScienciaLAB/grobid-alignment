import os
import logging
import argparse
import time
from datetime import timedelta
from dotenv import load_dotenv
from grobid_client.grobid_client import GrobidClient


def format_seconds(seconds):
    """Convert seconds to hh:mm:ss format."""
    return str(timedelta(seconds=int(seconds)))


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
        pdf_files = [f for f in os.listdir(args.input) if f.lower().endswith(".pdf")]
        num_docs = len(pdf_files)
        if num_docs == 0:
            logger.warning("No PDF files found in the input directory.")
            return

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
            input_path=args.input,
            output=args.output,
            json_output=True,
            n=args.threads,
        )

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

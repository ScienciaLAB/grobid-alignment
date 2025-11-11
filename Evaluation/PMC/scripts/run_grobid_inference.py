import os
import logging
import argparse
from dotenv import load_dotenv
from grobid_client.grobid_client import GrobidClient

def main():
    parser = argparse.ArgumentParser(
        description="Run GROBID fulltext processing on a folder of PDFs."
    )
    parser.add_argument(
        "--input", "-i",
        required=True,
        help="Path to the input directory containing PDF files."
    )
    parser.add_argument(
        "--output", "-o",
        required=True,
        help="Path to the output directory for GROBID results."
    )
    parser.add_argument(
        "--threads", "-n",
        type=int,
        default=2,
        help="Number of parallel threads for processing (default: 2)."
    )
    args = parser.parse_args()

    load_dotenv()
    GROBID_SERVER = os.getenv("GROBID_SERVER")

    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(levelname)s - %(message)s',
        handlers=[logging.StreamHandler()]
    )
    logger = logging.getLogger(__name__)

    try:
        logger.info("Starting GROBID processing setup...")

        os.makedirs(args.output, exist_ok=True)

        client = GrobidClient(
            grobid_server=GROBID_SERVER,
            timeout=300
        )

        logger.info(f"Initialized GROBID client with server: {client.config['grobid_server']}")
        logger.info(f"Input directory: {args.input}")
        logger.info(f"Output directory: {args.output}")

        #Run GROBID inference 
        client.process(
            service="processFulltextDocument",
            input_path=args.input,
            output=args.output,
            json_output=True,
            n=args.threads
        )

        logger.info("GROBID processing completed successfully.")

    except Exception as e:
        logger.error(f" Error during GROBID processing: {e}", exc_info=True)
        raise


if __name__ == "__main__":
    main()

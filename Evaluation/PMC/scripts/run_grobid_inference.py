import logging
import os
from grobid_client.grobid_client import GrobidClient

logging.basicConfig(
    level=logging.INFO,  #
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler() 
    ]
)

logger = logging.getLogger(__name__)

try:
    logger.info("Starting GROBID processing setup...")
    os.makedirs("./results/grobid", exist_ok=True)
    client = GrobidClient(
        grobid_server="https://Sanawnaw-grobid-dev.hf.space", 
        timeout=300
    )
    logger.info(f"Initialized GROBID client with server: {client.config['grobid_server']}")
    logger.info("Starting GROBID processing...")
    client.process(
        service="processFulltextDocument",
        input_path="../data/input/PMC_PDF",
        output="../data/output/results/grobid",
        json_output=True,
        markdown_output=True,
        #tei_coordinates=True,
        n=5
    )
    logger.info("GROBID processing completed.")

except Exception as e:
    logger.error(f"An error occurred during GROBID processing: {e}", exc_info=True)
    raise 
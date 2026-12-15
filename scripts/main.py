
import logging
from datetime import datetime

from bronze import load_bronze
from silver import load_silver
from gold import load_gold


# ==========================================
# LOGGING CONFIGURATION
# ==========================================

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s",
    handlers=[
        logging.FileHandler(
            "etl_pipeline.log",
            encoding="utf-8"
        ),
        logging.StreamHandler()
    ]
)

logger = logging.getLogger(__name__)


# ==========================================
# ETL PIPELINE
# ==========================================

def run_pipeline():

    start_time = datetime.now()

    logger.info("===================================")
    logger.info("ETL PIPELINE STARTED")
    logger.info(f"Start Time: {start_time}")
    logger.info("===================================")

    try:

        # ----------------------------------
        # BRONZE LAYER
        # ----------------------------------

        logger.info("BRONZE LAYER STARTED")

        load_bronze()

        logger.info("BRONZE LAYER COMPLETED")


        # ----------------------------------
        # SILVER LAYER
        # ----------------------------------

        logger.info("SILVER LAYER STARTED")

        load_silver()

        logger.info("SILVER LAYER COMPLETED")


        # ----------------------------------
        # GOLD LAYER
        # ----------------------------------

        logger.info("GOLD LAYER STARTED")

        load_gold()

        logger.info("GOLD LAYER COMPLETED")


        # ----------------------------------
        # PIPELINE SUCCESS
        # ----------------------------------

        end_time = datetime.now()

        duration = end_time - start_time

        logger.info("===================================")
        logger.info("ETL PIPELINE COMPLETED SUCCESSFULLY")
        logger.info(f"End Time: {end_time}")
        logger.info(f"Total Duration: {duration}")
        logger.info("===================================")


    except Exception:

        end_time = datetime.now()

        logger.exception("ETL PIPELINE FAILED")

        logger.info(f"Failed At: {end_time}")
        logger.info(f"Total Duration: {end_time - start_time}")

        raise


# ==========================================
# EXECUTION ENTRY POINT
# ==========================================

if __name__ == "__main__":

    run_pipeline()

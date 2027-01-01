import logging
import os

from src.db_manager import DatabaseManager
from src.dimension_etl import (
    CustomerETL,
    ProductETL,
    StoreETL,
)
from src.fact_etl import SalesETL


def configure_logging():
    os.makedirs("logs", exist_ok=True)

    logging.basicConfig(
        level=logging.INFO,
        format=(
            "%(asctime)s | %(levelname)s | "
            "%(name)s | %(message)s"
        ),
        handlers=[
            logging.FileHandler(
                "logs/etl_execution.log",
                encoding="utf-8"
            ),
            logging.StreamHandler(),
        ],
        force=True,
    )


def main():
    configure_logging()

    logger = logging.getLogger(__name__)

    logger.info("=" * 60)
    logger.info("NOVAMART ETL PIPELINE STARTED")
    logger.info("=" * 60)

    db = None

    try:
        db = DatabaseManager()

        etl_jobs = [
            CustomerETL(db),
            ProductETL(db),
            StoreETL(db),
            SalesETL(db),
        ]

        total_loaded = 0

        for job in etl_jobs:
            result = job.run()
            total_loaded += result["loaded"]

        logger.info("=" * 60)
        logger.info("NOVAMART ETL PIPELINE COMPLETED")
        logger.info(
            "Total rows loaded across all ETL jobs: %s",
            total_loaded
        )
        logger.info("=" * 60)

    except Exception:
        logger.exception("ETL pipeline failed.")

    finally:
        if db:
            db.close()


if __name__ == "__main__":
    main()

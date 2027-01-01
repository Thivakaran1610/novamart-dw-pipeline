import logging
import time
from abc import ABC, abstractmethod

import pandas as pd


logger = logging.getLogger(__name__)


class TransformationError(Exception):
    """Raised when an ETL transformation fails."""


class BaseETL(ABC):

    def __init__(self, db_manager):
        self.db = db_manager
        self.source_data = None
        self.transformed_data = None

        self.metrics = {
            "extracted": 0,
            "cleaned": 0,
            "loaded": 0,
            "errors": 0,
            "runtime": 0,
        }

    @abstractmethod
    def extract(self):
        pass

    @abstractmethod
    def transform(self):
        pass

    @abstractmethod
    def load(self):
        pass

    def clean_text(self, value):
        if pd.isna(value) or value is None:
            return None

        cleaned = " ".join(str(value).strip().split())

        return cleaned.title() if cleaned else None

    def run(self):
        start_time = time.perf_counter()

        try:
            logger.info(
                "Starting %s", self.__class__.__name__
            )

            self.source_data = self.extract()

            self.metrics["extracted"] = self._count_rows(
                self.source_data
            )

            self.transformed_data = self.transform()

            self.metrics["cleaned"] = self._count_rows(
                self.transformed_data
            )

            self.metrics["loaded"] = self.load()

            self.metrics["runtime"] = round(
                time.perf_counter() - start_time, 3
            )

            logger.info(
                "%s completed | Extracted: %s | Cleaned: %s "
                "| Loaded: %s | Errors: %s | Runtime: %s seconds",
                self.__class__.__name__,
                self.metrics["extracted"],
                self.metrics["cleaned"],
                self.metrics["loaded"],
                self.metrics["errors"],
                self.metrics["runtime"],
            )

            return self.metrics

        except Exception:
            self.metrics["errors"] += 1
            logger.exception(
                "%s failed.", self.__class__.__name__
            )
            raise

    @staticmethod
    def _count_rows(data):
        if isinstance(data, pd.DataFrame):
            return len(data)

        if isinstance(data, dict):
            return sum(
                len(value)
                for value in data.values()
                if isinstance(value, pd.DataFrame)
            )

        return 0

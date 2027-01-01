import os
import logging
from contextlib import contextmanager

import mysql.connector
from mysql.connector import pooling
from dotenv import load_dotenv


load_dotenv()

logger = logging.getLogger(__name__)


class DatabaseConnectionError(Exception):
    """Raised when a database connection or operation fails."""


class DatabaseManager:
    def __init__(self):
        self._pools = {}

        self._configurations = {
            "oltp": {
                "host": os.getenv("DB_HOST", "localhost"),
                "port": int(os.getenv("DB_PORT", "3306")),
                "user": os.getenv("DB_USER"),
                "password": os.getenv("DB_PASSWORD"),
                "database": "novamart_oltp",
            },
            "dw": {
                "host": os.getenv("DB_HOST", "localhost"),
                "port": int(os.getenv("DB_PORT", "3306")),
                "user": os.getenv("DB_USER"),
                "password": os.getenv("DB_PASSWORD"),
                "database": "novamart_dw",
            },
        }

        self._initialize_pools()

    def _initialize_pools(self):
        try:
            for name, config in self._configurations.items():

                if not config["user"] or config["password"] is None:
                    raise DatabaseConnectionError(
                        "Database credentials are missing from .env"
                    )

                self._pools[name] = pooling.MySQLConnectionPool(
                    pool_name=f"novamart_{name}_pool",
                    pool_size=5,
                    pool_reset_session=True,
                    **config
                )

            logger.info("Database connection pools initialized.")

        except Exception as exc:
            logger.exception("Failed to initialize database pools.")
            raise DatabaseConnectionError(str(exc)) from exc

    @contextmanager
    def get_connection(self, database):
        if database not in self._pools:
            raise DatabaseConnectionError(
                f"Unknown database: {database}"
            )

        connection = None

        try:
            connection = self._pools[database].get_connection()
            yield connection

        except Exception:
            if connection and connection.is_connected():
                connection.rollback()
            raise

        finally:
            if connection and connection.is_connected():
                connection.close()

    @contextmanager
    def transaction(self, database):
        with self.get_connection(database) as connection:
            try:
                connection.start_transaction()
                yield connection
                connection.commit()

            except Exception:
                connection.rollback()
                raise

    def fetch_all(self, database, query, params=None):
        with self.get_connection(database) as connection:
            cursor = connection.cursor(dictionary=True)

            try:
                cursor.execute(query, params or ())
                return cursor.fetchall()

            finally:
                cursor.close()

    def execute_many(self, database, query, records):
        if not records:
            return 0

        with self.transaction(database) as connection:
            cursor = connection.cursor()

            try:
                cursor.executemany(query, records)
                return cursor.rowcount

            finally:
                cursor.close()

    def execute(self, database, query, params=None):
        with self.transaction(database) as connection:
            cursor = connection.cursor()

            try:
                cursor.execute(query, params or ())
                return cursor.rowcount

            finally:
                cursor.close()

    def close(self):
        # Pooled connections are returned to their pools by close().
        logger.info("Database manager operations completed.")

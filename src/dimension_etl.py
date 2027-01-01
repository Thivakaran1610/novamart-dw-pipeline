import logging
import pandas as pd

from src.base_etl import BaseETL, TransformationError


logger = logging.getLogger(__name__)


class CustomerETL(BaseETL):

    def extract(self):
        query = """
            SELECT
                customer_id,
                full_name,
                email,
                city,
                loyalty_tier,
                signup_date
            FROM Customers
        """

        records = self.db.fetch_all("oltp", query)
        return pd.DataFrame(records)

    def transform(self):
        df = self.source_data.copy()

        if df.empty:
            return df

        df["full_name"] = df["full_name"].apply(
            self.clean_text
        )

        df["city"] = df["city"].apply(self.clean_text)

        df["loyalty_tier"] = (
            df["loyalty_tier"]
            .astype("string")
            .str.strip()
            .str.title()
        )

        df["email"] = (
            df["email"]
            .fillna("unknown@novamart.local")
            .astype(str)
            .str.strip()
            .str.lower()
        )

        df["signup_date"] = pd.to_datetime(
            df["signup_date"], errors="coerce"
        ).dt.date

        df = df.dropna(
            subset=["customer_id", "full_name", "city"]
        )

        # Duplicate customer records may have different IDs.
        # Keep one canonical record for each normalized identity.
        df["_identity"] = (
            df["full_name"].str.lower().fillna("")
            + "|"
            + df["email"].fillna("")
            + "|"
            + df["city"].str.lower().fillna("")
        )

        duplicate_count = df["_identity"].duplicated().sum()

        logger.info(
            "Customer duplicate records merged: %s",
            duplicate_count
        )

        df = df.drop_duplicates(
            subset=["_identity"], keep="first"
        ).drop(columns=["_identity"])

        return df

    def load(self):
        loaded = 0

        for row in self.transformed_data.to_dict("records"):

            existing = self.db.fetch_all(
                "dw",
                """
                SELECT customer_sk, city, loyalty_tier
                FROM Dim_Customer
                WHERE customer_id = %s AND is_current = 1
                """,
                (row["customer_id"],)
            )

            if existing:
                current = existing[0]

                if (
                    current["city"] != row["city"]
                    or current["loyalty_tier"]
                    != row["loyalty_tier"]
                ):
                    self.db.execute(
                        "dw",
                        """
                        UPDATE Dim_Customer
                        SET effective_end_date = CURDATE(),
                            is_current = 0
                        WHERE customer_sk = %s
                        """,
                        (current["customer_sk"],)
                    )

                    self.db.execute(
                        "dw",
                        """
                        INSERT INTO Dim_Customer (
                            customer_id,
                            full_name,
                            email,
                            city,
                            loyalty_tier,
                            signup_date,
                            effective_start_date,
                            effective_end_date,
                            is_current
                        )
                        VALUES (
                            %s, %s, %s, %s, %s, %s,
                            CURDATE(), '9999-12-31', 1
                        )
                        """,
                        (
                            row["customer_id"],
                            row["full_name"],
                            row["email"],
                            row["city"],
                            row["loyalty_tier"],
                            row["signup_date"],
                        )
                    )
                    loaded += 1

                continue

            self.db.execute(
                "dw",
                """
                INSERT INTO Dim_Customer (
                    customer_id,
                    full_name,
                    email,
                    city,
                    loyalty_tier,
                    signup_date,
                    effective_start_date,
                    effective_end_date,
                    is_current
                )
                VALUES (
                    %s, %s, %s, %s, %s, %s,
                    CURDATE(), '9999-12-31', 1
                )
                """,
                (
                    row["customer_id"],
                    row["full_name"],
                    row["email"],
                    row["city"],
                    row["loyalty_tier"],
                    row["signup_date"],
                )
            )

            loaded += 1

        return loaded


class ProductETL(BaseETL):

    def extract(self):
        query = """
            SELECT
                p.product_id,
                p.sku,
                p.product_name,
                p.unit_price,
                p.category_id,
                c.category_name
            FROM Products p
            JOIN Categories c
                ON p.category_id = c.category_id
        """

        return pd.DataFrame(
            self.db.fetch_all("oltp", query)
        )

    def transform(self):
        df = self.source_data.copy()

        if df.empty:
            return df

        df["product_name"] = df["product_name"].apply(
            self.clean_text
        )

        df["category_name"] = df["category_name"].apply(
            self.clean_text
        )

        df["sku"] = (
            df["sku"].astype(str).str.strip().str.upper()
        )

        df["unit_price"] = pd.to_numeric(
            df["unit_price"], errors="coerce"
        )

        df = df.dropna(
            subset=[
                "product_id",
                "sku",
                "product_name",
                "unit_price",
                "category_id",
                "category_name",
            ]
        )

        df = df[df["unit_price"] >= 0]

        df = df.drop_duplicates(
            subset=["product_id"], keep="last"
        )

        return df

    def load(self):
        records = [
            (
                row.product_id,
                row.sku,
                row.product_name,
                float(row.unit_price),
                row.category_id,
                row.category_name,
            )
            for row in self.transformed_data.itertuples(
                index=False
            )
        ]

        if not records:
            return 0

        self.db.execute_many(
            "dw",
            """
            INSERT INTO Dim_Product (
                product_id,
                sku,
                product_name,
                unit_price,
                category_id,
                category_name
            )
            VALUES (%s, %s, %s, %s, %s, %s)
            ON DUPLICATE KEY UPDATE
                sku = VALUES(sku),
                product_name = VALUES(product_name),
                unit_price = VALUES(unit_price),
                category_id = VALUES(category_id),
                category_name = VALUES(category_name)
            """,
            records
        )

        return len(records)


class StoreETL(BaseETL):

    def extract(self):
        query = """
            SELECT
                store_id,
                store_code,
                store_name,
                city,
                region,
                manager_name,
                store_type
            FROM Stores
        """

        return pd.DataFrame(
            self.db.fetch_all("oltp", query)
        )

    def transform(self):
        df = self.source_data.copy()

        if df.empty:
            return df

        text_columns = [
            "store_name",
            "city",
            "region",
            "manager_name",
            "store_type",
        ]

        for column in text_columns:
            df[column] = df[column].apply(
                self.clean_text
            )

        df["store_code"] = (
            df["store_code"]
            .astype("string")
            .str.strip()
            .str.upper()
        )

        # Replace missing optional manager names
        # with a meaningful placeholder.
        df["manager_name"] = (
            df["manager_name"].fillna("Unassigned")
        )

        df = df.dropna(
            subset=[
                "store_id",
                "store_code",
                "store_name",
                "city",
                "region",
                "store_type",
            ]
        )

        df = df.drop_duplicates(
            subset=["store_id"],
            keep="last"
        )

        # Convert remaining pandas NaN/NA values
        # into Python None, which MySQL understands as NULL.
        df = df.astype(object).where(
            pd.notna(df),
            None
        )

        return df

    def load(self):
        records = []

        for row in self.transformed_data.itertuples(
            index=False,
            name=None
        ):
            # Convert any remaining pandas missing values.
            clean_row = tuple(
                None if pd.isna(value) else value
                for value in row
            )

            records.append(clean_row)

        if not records:
            logger.warning("No store records to load.")
            return 0

        self.db.execute_many(
            "dw",
            """
            INSERT INTO Dim_Store (
                store_id,
                store_code,
                store_name,
                city,
                region,
                manager_name,
                store_type
            )
            VALUES (%s, %s, %s, %s, %s, %s, %s)
            ON DUPLICATE KEY UPDATE
                store_code = VALUES(store_code),
                store_name = VALUES(store_name),
                city = VALUES(city),
                region = VALUES(region),
                manager_name = VALUES(manager_name),
                store_type = VALUES(store_type)
            """,
            records
        )

        logger.info(
            "Store records loaded: %s",
            len(records)
        )

        return len(records)


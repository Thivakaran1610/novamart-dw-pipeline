import logging
import pandas as pd

from src.base_etl import BaseETL, TransformationError


logger = logging.getLogger(__name__)


class SalesETL(BaseETL):

    def extract(self):
        query = """
            SELECT
                o.order_id,
                o.order_number,
                o.customer_id,
                o.store_id,
                o.order_date,
                oi.order_item_id,
                oi.product_id,
                oi.quantity,
                oi.unit_price,
                oi.discount_amount,
                c.full_name,
                c.email,
                c.city
            FROM Orders o
            JOIN Order_Items oi
                ON o.order_id = oi.order_id
            JOIN Customers c
                ON o.customer_id = c.customer_id
            WHERE LOWER(TRIM(o.order_status)) = 'completed'
        """

        return pd.DataFrame(
            self.db.fetch_all("oltp", query)
        )

    def transform(self):
        df = self.source_data.copy()

        if df.empty:
            return df

        df["order_date"] = pd.to_datetime(
            df["order_date"], errors="coerce"
        ).dt.date

        df["quantity"] = pd.to_numeric(
            df["quantity"], errors="coerce"
        )

        df["unit_price"] = pd.to_numeric(
            df["unit_price"], errors="coerce"
        )

        df["discount_amount"] = pd.to_numeric(
            df["discount_amount"], errors="coerce"
        ).fillna(0)

        # Negative discounts are invalid and become zero.
        negative_discounts = (
            df["discount_amount"] < 0
        ).sum()

        logger.info(
            "Negative discounts corrected: %s",
            negative_discounts
        )

        df.loc[
            df["discount_amount"] < 0,
            "discount_amount"
        ] = 0

        df = df.dropna(
            subset=[
                "order_id",
                "order_item_id",
                "customer_id",
                "product_id",
                "store_id",
                "order_date",
                "quantity",
                "unit_price",
            ]
        )

        df = df[
            (df["quantity"] > 0)
            & (df["unit_price"] >= 0)
        ]

        df["total_revenue"] = (
            df["quantity"] * df["unit_price"]
            - df["discount_amount"]
        ).clip(lower=0)

        df = df.drop_duplicates(
            subset=["order_item_id"], keep="last"
        )

        return df

    def load(self):
        if self.transformed_data.empty:
            logger.warning("No completed sales to load.")
            return 0

        # Retrieve dimension surrogate keys.
        dates = self.db.fetch_all(
            "dw",
            "SELECT date_key, full_date FROM Dim_Date"
        )

        customers = self.db.fetch_all(
            "dw",
            """
            SELECT customer_sk, customer_id, full_name,
                   email, city
            FROM Dim_Customer
            WHERE is_current = 1
            """
        )

        products = self.db.fetch_all(
            "dw",
            "SELECT product_sk, product_id FROM Dim_Product"
        )

        stores = self.db.fetch_all(
            "dw",
            "SELECT store_sk, store_id FROM Dim_Store"
        )

        date_map = {
            str(row["full_date"]): row["date_key"]
            for row in dates
        }

        customer_map = {
            row["customer_id"]: row["customer_sk"]
            for row in customers
        }

        # Also map duplicate source customers to their
        # canonical dimension record using normalized identity.
        identity_map = {}

        for row in customers:
            identity = self._customer_identity(
                row["full_name"],
                row["email"],
                row["city"]
            )
            identity_map[identity] = row["customer_sk"]

        product_map = {
            row["product_id"]: row["product_sk"]
            for row in products
        }

        store_map = {
            row["store_id"]: row["store_sk"]
            for row in stores
        }

        records = []

        for row in self.transformed_data.to_dict("records"):

            date_key = date_map.get(str(row["order_date"]))

            customer_sk = customer_map.get(
                row["customer_id"]
            )

            if customer_sk is None:
                identity = self._customer_identity(
                    row["full_name"],
                    row["email"],
                    row["city"]
                )
                customer_sk = identity_map.get(identity)

            product_sk = product_map.get(row["product_id"])
            store_sk = store_map.get(row["store_id"])

            if None in (
                date_key,
                customer_sk,
                product_sk,
                store_sk,
            ):
                logger.warning(
                    "Skipping order item %s: missing dimension key.",
                    row["order_item_id"]
                )
                continue

            records.append(
                (
                    date_key,
                    customer_sk,
                    product_sk,
                    store_sk,
                    row["order_id"],
                    row["order_number"],
                    row["order_item_id"],
                    int(row["quantity"]),
                    float(row["unit_price"]),
                    float(row["discount_amount"]),
                    float(row["total_revenue"]),
                )
            )

        if not records:
            return 0

        self.db.execute_many(
            "dw",
            """
            INSERT INTO Fact_Sales (
                date_key,
                customer_sk,
                product_sk,
                store_sk,
                order_id,
                order_number,
                order_item_id,
                quantity_sold,
                unit_price,
                discount_amount,
                total_revenue
            )
            VALUES (
                %s, %s, %s, %s, %s, %s,
                %s, %s, %s, %s, %s
            )
            ON DUPLICATE KEY UPDATE
                date_key = VALUES(date_key),
                customer_sk = VALUES(customer_sk),
                product_sk = VALUES(product_sk),
                store_sk = VALUES(store_sk),
                order_id = VALUES(order_id),
                order_number = VALUES(order_number),
                quantity_sold = VALUES(quantity_sold),
                unit_price = VALUES(unit_price),
                discount_amount = VALUES(discount_amount),
                total_revenue = VALUES(total_revenue)
            """,
            records
        )

        return len(records)

    @staticmethod
    def _customer_identity(name, email, city):
        name = (name or "").strip().lower()
        email = (email or "").strip().lower()
        city = (city or "").strip().lower()

        return f"{name}|{email}|{city}"

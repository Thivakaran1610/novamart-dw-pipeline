import os
import random
import logging

from datetime import datetime, date, timedelta
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path

import mysql.connector
from faker import Faker
from dotenv import load_dotenv


# 1. CONFIGURATION


BASE_DIR = Path(__file__).resolve().parent.parent

load_dotenv(BASE_DIR / ".env")

fake = Faker()

Faker.seed(42)
random.seed(42)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s"
)

logger = logging.getLogger("NovaMartDataGenerator")


DB_CONFIG = {
    "host": os.getenv("DB_HOST", "localhost"),
    "port": int(os.getenv("DB_PORT", "3306")),
    "user": os.getenv("DB_USER", "root"),
    "password": os.getenv("DB_PASSWORD", "Admin"),
    "database": os.getenv("DB_NAME", "novamart_oltp")
}


ORDER_COUNT = 750
CUSTOMER_COUNT = 250

ORDER_START_DATE = datetime(2025, 7, 1, 0, 0, 0)
ORDER_END_DATE = datetime(2026, 12, 31, 23, 59, 59)



# 2. REFERENCE DATA


CATEGORIES = [
    ("Electronics", "Electronic devices and accessories"),
    ("Apparel", "Clothing and fashion products"),
    ("Home & Kitchen", "Household and kitchen products"),
    ("Groceries", "Food and grocery products"),
    ("Sports", "Sports and fitness equipment"),
    ("Beauty", "Beauty and personal care products"),
    ("Books", "Books and educational materials"),
    ("Toys", "Toys and recreational products")
]


STORE_LOCATIONS = [
    ("North", "Delhi"),
    ("North", "Jaipur"),
    ("North", "Chandigarh"),

    ("South", "Chennai"),
    ("South", "Bengaluru"),
    ("South", "Hyderabad"),

    ("East", "Kolkata"),
    ("East", "Bhubaneswar"),
    ("East", "Patna"),

    ("West", "Mumbai"),
    ("West", "Pune"),
    ("West", "Ahmedabad")
]


PRODUCT_NAMES = [
    "Wireless Headphones",
    "Bluetooth Speaker",
    "Smart Watch",
    "Laptop Stand",
    "USB Cable",
    "Mobile Charger",
    "Cotton T Shirt",
    "Denim Jeans",
    "Running Shoes",
    "Kitchen Mixer",
    "Water Bottle",
    "Rice Bag",
    "Cooking Oil",
    "Cricket Bat",
    "Yoga Mat",
    "Face Cream",
    "Shampoo",
    "Notebook",
    "Fiction Book",
    "Board Game",
    "Travel Backpack",
    "Table Lamp",
    "Coffee Mug",
    "Fitness Tracker",
    "Power Bank",
    "Smartphone Case",
    "Wireless Mouse",
    "Keyboard",
    "Desk Organizer",
    "Sunglasses"
]


LOYALTY_TIERS = ["Standard", "Silver", "Gold"]



# 3. HELPER FUNCTIONS


def get_connection():
    """Establish connection to the NovaMart OLTP database."""

    try:
        connection = mysql.connector.connect(**DB_CONFIG)

        if connection.is_connected():
            logger.info("Connected to novamart_oltp successfully.")

        return connection

    except mysql.connector.Error as error:
        logger.error("Database connection failed: %s", error)
        raise


def random_order_datetime():
    """Generate a random datetime within the required 18 months."""

    difference = int(
        (ORDER_END_DATE - ORDER_START_DATE).total_seconds()
    )

    return ORDER_START_DATE + timedelta(
        seconds=random.randint(0, difference)
    )


def decimal_amount(value):
    """Return a monetary amount rounded to two decimal places."""

    return Decimal(str(value)).quantize(
        Decimal("0.01"),
        rounding=ROUND_HALF_UP
    )


def insert_records(cursor, query, records, label):
    """
    Batch insert records and return their generated primary keys.

    Assumes the table uses an AUTO_INCREMENT primary key and
    consecutive IDs for this multi-row insert.
    """

    if not records:
        return []

    cursor.executemany(query, records)

    first_id = cursor.lastrowid

    if first_id is None:
        raise RuntimeError(
            f"Could not retrieve generated IDs for {label}."
        )

    generated_ids = list(
        range(first_id, first_id + len(records))
    )

    logger.info(
        "%s: inserted %s records.",
        label,
        len(records)
    )

    return generated_ids



# 4. GENERATE CATEGORIES


def generate_categories(cursor):

    query = """
        INSERT INTO Categories
        (category_name, description)
        VALUES (%s, %s)
    """

    ids = insert_records(
        cursor,
        query,
        CATEGORIES,
        "Categories"
    )

    return ids



# 5. GENERATE STORES


def generate_stores(cursor):

    stores = []

    for index, (region, city) in enumerate(STORE_LOCATIONS, 1):

        store_type = (
            "Online" if index in (12,)
            else "Flagship" if index in (1, 4, 7, 10)
            else "Express"
        )

        store_name = (
            f"NovaMart {city} "
            f"{'Online' if store_type == 'Online' else 'Store'}"
        )

        manager = (
            None if store_type == "Online"
            else fake.name()
        )

        stores.append((
            f"ST{index:03d}",
            store_name,
            city,
            region,
            store_type,
            manager
        ))

    query = """
        INSERT INTO Stores
        (
            store_code,
            store_name,
            city,
            region,
            store_type,
            manager_name
        )
        VALUES (%s, %s, %s, %s, %s, %s)
    """

    return insert_records(
        cursor,
        query,
        stores,
        "Stores"
    )



# 6. GENERATE PRODUCTS


def generate_products(cursor, category_ids):

    products = []

    for index in range(1, 81):

        category_id = random.choice(category_ids)

        base_name = random.choice(PRODUCT_NAMES)

        product_name = f"{base_name} {index:03d}"

        # Inject casing and whitespace anomalies (~10%).
        if random.random() < 0.10:
            product_name = f" {product_name.lower()} "

        unit_price = decimal_amount(
            random.uniform(5, 1200)
        )

        sku = f"NVM-PROD-{index:04d}"

        products.append((
            category_id,
            sku,
            product_name,
            unit_price
        ))

    query = """
        INSERT INTO Products
        (
            category_id,
            sku,
            product_name,
            unit_price
        )
        VALUES (%s, %s, %s, %s)
    """

    return insert_records(
        cursor,
        query,
        products,
        "Products"
    )



# 7. GENERATE CUSTOMERS


def generate_customers(cursor):

    customers = []

    for _ in range(CUSTOMER_COUNT):

        full_name = fake.name()

        email = fake.unique.email()

        city = fake.city()

        loyalty_tier = random.choice(LOYALTY_TIERS)

        signup_date = fake.date_between_dates(
            date_start=date(2023, 1, 1),
            date_end=date(2026, 6, 30)
        )

        # Inconsistent casing and whitespace (~10%).
        if random.random() < 0.10:
            full_name = f" {full_name.lower()} "

        # Missing email anomaly (~8%).
        if random.random() < 0.08:
            email = None

        customers.append((
            full_name,
            email,
            city,
            loyalty_tier,
            signup_date
        ))

    # Duplicate customer records (~3%).
    duplicate_count = int(CUSTOMER_COUNT * 0.03)

    eligible_customers = [
        customer for customer in customers
        if customer[1] is not None
    ]

    duplicates = random.sample(
        eligible_customers,
        k=duplicate_count
    )

    customers.extend(duplicates)

    logger.info(
        "Customer duplicate records injected: %s",
        duplicate_count
    )

    query = """
        INSERT INTO Customers
        (
            full_name,
            email,
            city,
            loyalty_tier,
            signup_date
        )
        VALUES (%s, %s, %s, %s, %s)
    """

    return insert_records(
        cursor,
        query,
        customers,
        "Customers"
    )



# 8. GENERATE ORDERS


def generate_orders(
    cursor,
    customer_ids,
    store_ids
):

    orders = []

    for index in range(1, ORDER_COUNT + 1):

        customer_id = random.choice(customer_ids)

        store_id = random.choice(store_ids)

        order_date = random_order_datetime()

        status = random.choices(
            ["Completed", "Pending", "Cancelled"],
            weights=[92, 5, 3]
        )[0]

        order_number = f"NVM-ORD-{index:06d}"

        orders.append((
            order_number,
            customer_id,
            store_id,
            order_date,
            status
        ))

    query = """
        INSERT INTO `Orders`
        (
            order_number,
            customer_id,
            store_id,
            order_date,
            order_status
        )
        VALUES (%s, %s, %s, %s, %s)
    """

    return insert_records(
        cursor,
        query,
        orders,
        "Orders"
    )



# 9. GENERATE ORDER ITEMS


def generate_order_items(
    cursor,
    order_ids,
    product_ids
):

    order_items = []

    negative_discount_count = 0

    for order_id in order_ids:

        # 2–4 items per order guarantees 1,500–3,000 rows.
        item_count = random.randint(2, 4)

        selected_products = random.sample(
            product_ids,
            k=item_count
        )

        for product_id in selected_products:

            quantity = random.randint(1, 10)

            # Retrieve product price.
            cursor.execute(
                """
                SELECT unit_price
                FROM Products
                WHERE product_id = %s
                """,
                (product_id,)
            )

            unit_price = cursor.fetchone()[0]

            gross_amount = unit_price * quantity

            discount_amount = decimal_amount(
                gross_amount * Decimal(
                    str(random.uniform(0, 0.20))
                )
            )

            # Invalid numeric anomaly (~2%).
            if random.random() < 0.02:

                discount_amount = decimal_amount(
                    -random.uniform(5, 50)
                )

                negative_discount_count += 1

            order_items.append((
                order_id,
                product_id,
                quantity,
                unit_price,
                discount_amount
            ))

    query = """
        INSERT INTO Order_Items
        (
            order_id,
            product_id,
            quantity,
            unit_price,
            discount_amount
        )
        VALUES (%s, %s, %s, %s, %s)
    """

    ids = insert_records(
        cursor,
        query,
        order_items,
        "Order_Items"
    )

    logger.info(
        "Negative discount records injected: %s",
        negative_discount_count
    )

    return ids



# 10. MAIN EXECUTION


def main():

    connection = None
    cursor = None

    try:

        connection = get_connection()

        connection.start_transaction()

        cursor = connection.cursor()

        # Clear previous generated data in dependency order.
        # This makes repeated runs produce a fresh dataset.
        tables = [
            "Order_Items",
            "`Orders`",
            "Products",
            "Customers",
            "Stores",
            "Categories"
        ]

        for table in tables:

            cursor.execute(
                f"DELETE FROM {table}"
            )

        logger.info("Existing operational records cleared.")

        # Generate records in parent-to-child order.
        category_ids = generate_categories(cursor)

        store_ids = generate_stores(cursor)

        product_ids = generate_products(
            cursor,
            category_ids
        )

        customer_ids = generate_customers(cursor)

        order_ids = generate_orders(
            cursor,
            customer_ids,
            store_ids
        )

        generate_order_items(
            cursor,
            order_ids,
            product_ids
        )

        connection.commit()

        logger.info("=" * 55)
        logger.info("NOVAMART DATA GENERATION COMPLETED")
        logger.info("=" * 55)
        logger.info("All records committed successfully.")

    except Exception as error:

        if connection and connection.is_connected():
            connection.rollback()

        logger.exception(
            "Data generation failed. Transaction rolled back: %s",
            error
        )

        raise

    finally:

        if cursor:
            cursor.close()

        if connection and connection.is_connected():
            connection.close()

            logger.info("Database connection closed.")


if __name__ == "__main__":
    main()

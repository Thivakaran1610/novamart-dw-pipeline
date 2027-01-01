-- NOVAMART DATA WAREHOUSE

CREATE DATABASE IF NOT EXISTS novamart_dw;
USE novamart_dw;

-- 1. DIM_DATE

CREATE TABLE IF NOT EXISTS Dim_Date (
    date_key INT PRIMARY KEY,
    full_date DATE NOT NULL,
    day_of_month TINYINT NOT NULL,
    day_name VARCHAR(15) NOT NULL,
    month_number TINYINT NOT NULL,
    month_name VARCHAR(15) NOT NULL,
    quarter_number TINYINT NOT NULL,
    calendar_year SMALLINT NOT NULL,
    is_weekend BOOLEAN NOT NULL,
    CONSTRAINT uq_dim_date_full_date
        UNIQUE (full_date),
    CONSTRAINT chk_dim_date_month
        CHECK (month_number BETWEEN 1 AND 12),
    CONSTRAINT chk_dim_date_quarter
        CHECK (quarter_number BETWEEN 1 AND 4));

-- 2. DIM_CUSTOMER

CREATE TABLE IF NOT EXISTS Dim_Customer (
    customer_sk BIGINT AUTO_INCREMENT PRIMARY KEY,
    customer_id INT NOT NULL,
    full_name VARCHAR(150) NOT NULL,
    email VARCHAR(255),
    city VARCHAR(100) NOT NULL,
    loyalty_tier VARCHAR(30) NOT NULL,
    signup_date DATE NOT NULL,
    effective_start_date DATE NOT NULL,
    effective_end_date DATE NOT NULL,
    is_current BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT chk_customer_dates
        CHECK (effective_end_date >= effective_start_date),
    INDEX idx_dim_customer_natural_key (customer_id),
    INDEX idx_dim_customer_current (customer_id, is_current),
    INDEX idx_dim_customer_city (city));

-- 3. DIM_PRODUCT

CREATE TABLE IF NOT EXISTS Dim_Product (
    product_sk BIGINT AUTO_INCREMENT PRIMARY KEY,
    product_id INT NOT NULL,
    sku VARCHAR(50) NOT NULL,
    product_name VARCHAR(200) NOT NULL,
    unit_price DECIMAL(10,2) NOT NULL,
    category_id INT NOT NULL,
    category_name VARCHAR(100) NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT uq_dim_product_id
        UNIQUE (product_id),
    CONSTRAINT uq_dim_product_sku
        UNIQUE (sku),
    CONSTRAINT chk_dim_product_price
        CHECK (unit_price >= 0),
    INDEX idx_dim_product_category (category_id),
    INDEX idx_dim_product_name (product_name));

-- 4. DIM_STORE

CREATE TABLE IF NOT EXISTS Dim_Store (
    store_sk BIGINT AUTO_INCREMENT PRIMARY KEY,
    store_id INT NOT NULL,
    store_code VARCHAR(20) NOT NULL,
    store_name VARCHAR(150) NOT NULL,
    city VARCHAR(100) NOT NULL,
    region VARCHAR(50) NOT NULL,
    manager_name VARCHAR(150),
    store_type VARCHAR(30) NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT uq_dim_store_id
        UNIQUE (store_id),
    CONSTRAINT uq_dim_store_code
        UNIQUE (store_code),
    INDEX idx_dim_store_region (region),
    INDEX idx_dim_store_city (city));

-- 5. FACT_SALES

CREATE TABLE IF NOT EXISTS Fact_Sales (
    sales_sk BIGINT AUTO_INCREMENT PRIMARY KEY,
    date_key INT NOT NULL,
    customer_sk BIGINT NOT NULL,
    product_sk BIGINT NOT NULL,
    store_sk BIGINT NOT NULL,
    order_id INT NOT NULL,
    order_number VARCHAR(50) NOT NULL,
    order_item_id INT NOT NULL,
    quantity_sold INT NOT NULL,
    unit_price DECIMAL(10,2) NOT NULL,
    discount_amount DECIMAL(10,2) NOT NULL DEFAULT 0.00,
    total_revenue DECIMAL(12,2) NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT uq_fact_order_item
        UNIQUE (order_item_id),
    CONSTRAINT chk_fact_quantity
        CHECK (quantity_sold > 0),
    CONSTRAINT chk_fact_unit_price
        CHECK (unit_price >= 0),
    CONSTRAINT chk_fact_discount
        CHECK (discount_amount >= 0),
    CONSTRAINT fk_fact_date
        FOREIGN KEY (date_key)
        REFERENCES Dim_Date(date_key),
    CONSTRAINT fk_fact_customer
        FOREIGN KEY (customer_sk)
        REFERENCES Dim_Customer(customer_sk),
    CONSTRAINT fk_fact_product
        FOREIGN KEY (product_sk)
        REFERENCES Dim_Product(product_sk),
    CONSTRAINT fk_fact_store
        FOREIGN KEY (store_sk)
        REFERENCES Dim_Store(store_sk),
    INDEX idx_fact_date (date_key),
    INDEX idx_fact_customer (customer_sk),
    INDEX idx_fact_product (product_sk),
    INDEX idx_fact_store (store_sk),
    INDEX idx_fact_order (order_id),
    INDEX idx_fact_order_number (order_number));

-- 6. POPULATE DIM_DATE

INSERT IGNORE INTO Dim_Date (
    date_key,
    full_date,
    day_of_month,
    day_name,
    month_number,
    month_name,
    quarter_number,
    calendar_year,
    is_weekend
    )

WITH RECURSIVE calendar_dates AS (
    SELECT DATE('2025-07-01') AS calendar_date
    UNION ALL
    SELECT DATE_ADD(calendar_date, INTERVAL 1 DAY)
    FROM calendar_dates
    WHERE calendar_date < DATE('2026-12-31')
)

SELECT
    CAST(DATE_FORMAT(calendar_date, '%Y%m%d') AS UNSIGNED),
    calendar_date,
    DAY(calendar_date),
    DAYNAME(calendar_date),
    MONTH(calendar_date),
    MONTHNAME(calendar_date),
    QUARTER(calendar_date),
    YEAR(calendar_date),
    CASE
        WHEN DAYOFWEEK(calendar_date) IN (1, 7)
        THEN TRUE
        ELSE FALSE
    END
FROM calendar_dates;

-- 7. INITIAL VALIDATION

SELECT
    'Dim_Date' AS table_name,
    COUNT(*) AS total_records
FROM Dim_Date;

SELECT
    MIN(full_date) AS first_date,
    MAX(full_date) AS last_date,
    COUNT(*) AS total_calendar_days
FROM Dim_Date;
-- DATABASE: novamart_oltp

CREATE DATABASE IF NOT EXISTS novamart_oltp;
USE novamart_oltp;

-- 1. CATEGORIES

CREATE TABLE IF NOT EXISTS Categories (
    category_id INT AUTO_INCREMENT PRIMARY KEY,
    category_name VARCHAR(100) NOT NULL,
    description VARCHAR(500),
    CONSTRAINT uq_category_name 
        UNIQUE (category_name));
    
-- 2. STORES

CREATE TABLE IF NOT EXISTS Stores (
    store_id INT AUTO_INCREMENT PRIMARY KEY,
    store_code VARCHAR(20) NOT NULL,
    store_name VARCHAR(150) NOT NULL,
    city VARCHAR(100) NOT NULL,
    region VARCHAR(50) NOT NULL,
    store_type VARCHAR(30) NOT NULL,
    manager_name VARCHAR(150),
    CONSTRAINT uq_store_code 
        UNIQUE (store_code),
    CONSTRAINT chk_store_region 
        CHECK (region IN ('North', 'South', 'East', 'West')),
    CONSTRAINT chk_store_type 
        CHECK (store_type IN ('Flagship', 'Express', 'Online')));

-- 3. PRODUCTS

CREATE TABLE IF NOT EXISTS Products (
    product_id INT AUTO_INCREMENT PRIMARY KEY,
    category_id INT NOT NULL,
    sku VARCHAR(50) NOT NULL,
    product_name VARCHAR(200) NOT NULL,
    unit_price DECIMAL(10,2) NOT NULL,
    CONSTRAINT uq_product_sku 
        UNIQUE (sku),
    CONSTRAINT chk_product_price 
        CHECK (unit_price >= 0),
    CONSTRAINT fk_products_categories 
        FOREIGN KEY (category_id) 
        REFERENCES Categories(category_id) 
        ON UPDATE CASCADE 
        ON DELETE RESTRICT,
    INDEX idx_products_category (category_id));

-- 4. CUSTOMERS

CREATE TABLE IF NOT EXISTS Customers (
    customer_id INT AUTO_INCREMENT PRIMARY KEY,
    full_name VARCHAR(150) NOT NULL,
    email VARCHAR(255) NULL,
    city VARCHAR(100) NOT NULL,
    loyalty_tier VARCHAR(30) NOT NULL DEFAULT 'Standard',
    signup_date DATE NOT NULL,
    CONSTRAINT chk_customer_loyalty 
        CHECK (loyalty_tier IN ('Standard', 'Silver', 'Gold')),
    INDEX idx_customers_email (email),
    INDEX idx_customers_city (city));

-- 5. ORDERS

CREATE TABLE IF NOT EXISTS `Orders` (
    order_id INT AUTO_INCREMENT PRIMARY KEY,
    order_number VARCHAR(50) NOT NULL,
    customer_id INT NOT NULL,
    store_id INT NOT NULL,
    order_date DATETIME NOT NULL,
    order_status VARCHAR(30) NOT NULL DEFAULT 'Completed',
    CONSTRAINT uq_order_number 
        UNIQUE (order_number),
    CONSTRAINT chk_order_status 
        CHECK (order_status IN ('Completed','Pending','Cancelled')),
    CONSTRAINT fk_orders_customers
        FOREIGN KEY (customer_id)
        REFERENCES Customers(customer_id)
        ON UPDATE CASCADE
        ON DELETE RESTRICT,
    CONSTRAINT fk_orders_stores
        FOREIGN KEY (store_id)
        REFERENCES Stores(store_id)
        ON UPDATE CASCADE
        ON DELETE RESTRICT,
    INDEX idx_orders_customer (customer_id),
    INDEX idx_orders_store (store_id),
    INDEX idx_orders_date (order_date));

-- 6. ORDER_ITEMS

CREATE TABLE IF NOT EXISTS Order_Items (
    order_item_id INT AUTO_INCREMENT PRIMARY KEY,
    order_id INT NOT NULL,
    product_id INT NOT NULL,
    quantity INT NOT NULL,
    unit_price DECIMAL(10,2) NOT NULL,
    discount_amount DECIMAL(10,2) NOT NULL DEFAULT 0.00,
    CONSTRAINT chk_order_item_quantity
        CHECK (quantity BETWEEN 1 AND 10),
    CONSTRAINT chk_order_item_price
        CHECK (unit_price >= 0),
    CONSTRAINT fk_order_items_orders
        FOREIGN KEY (order_id)
        REFERENCES `Orders`(order_id)
        ON UPDATE CASCADE
        ON DELETE RESTRICT,
    CONSTRAINT fk_order_items_products
        FOREIGN KEY (product_id)
        REFERENCES Products(product_id)
        ON UPDATE CASCADE
        ON DELETE RESTRICT,
    INDEX idx_order_items_order (order_id),
    INDEX idx_order_items_product (product_id));
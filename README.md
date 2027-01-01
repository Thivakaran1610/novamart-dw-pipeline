
# NovaMart – End-to-End Operational-to-Analytical Data Pipeline

## Project Overview

NovaMart is an end-to-end data engineering project that transforms
operational retail data into an analytical data warehouse.

The project implements an OLTP database, a dimensional data warehouse,
a Python-based ETL pipeline and SQL analytical queries.

## Technologies Used

- Python 3
- MySQL Server
- MySQL Workbench
- Python OOP
- Pandas
- MySQL Connector
- Python-dotenv
- SQL
- Git and GitHub
- VS Code

## Project Architecture

The pipeline follows this workflow:

Operational MySQL Database (OLTP)
        |
        v
Python ETL Pipeline
        |
        |-- Customer ETL
        |-- Product ETL
        |-- Store ETL
        |-- Sales ETL
        |
        v
Analytical Data Warehouse (OLAP)
        |
        v
SQL Analytics and Reporting

## Database Design

### OLTP Database

Database: `novamart_oltp`

Tables:
- Customers
- Products
- Categories
- Stores
- Orders
- Order_Items

The operational database follows Third Normal Form (3NF).

### Data Warehouse

Database: `novamart_dw`

Dimension tables:
- Dim_Date
- Dim_Customer
- Dim_Product
- Dim_Store

Fact table:
- Fact_Sales

The warehouse follows a Star Schema design.
Customer dimension uses Slowly Changing Dimension Type 2.

## ETL Implementation

The ETL pipeline uses Python object-oriented programming.

Implemented components:

- BaseETL abstract base class
- CustomerETL
- ProductETL
- StoreETL
- SalesETL
- DatabaseManager

The pipeline performs:
- Data extraction from OLTP
- Missing-value handling
- Data standardization
- Duplicate handling
- Data transformation
- Revenue calculation
- Natural-to-surrogate key mapping
- Loading into the data warehouse
- Logging and error handling

## Analytical Queries

Four analytical queries are implemented:

1. Monthly revenue growth using LAG().
2. Top three best-selling products per category within each region using DENSE_RANK().
3. Customer spending segmentation into Gold, Silver and Bronze tiers.
4. Weekend versus weekday sales comparison.

## Project Setup

### 1. Clone the repository

```bash
git clone YOUR_GITHUB_REPOSITORY_URL
cd novamart-dw-pipeline
```

### 2. Install dependencies

```bash
python -m pip install -r requirements.txt
```

### 3. Configure environment variables

Create a `.env` file using `.env.example` as a reference.

Enter your local MySQL credentials.

### 4. Create the OLTP database

Execute:

`sql/01_oltp_schema.sql`

in MySQL Workbench.

### 5. Generate sample data

Run:

```bash
python scripts/generate_data.py
```

### 6. Create the data warehouse

Execute:

`sql/02_dw_schema.sql`

in MySQL Workbench.

### 7. Run the ETL pipeline

Run:

```bash
python -m src.main
```

The execution log is generated at:

`logs/etl_execution.log`

### 8. Execute analytical queries

Open and execute:

`sql/03_analytics_queries.sql`

in MySQL Workbench.

## Repository Structure

```text
novamart-dw-pipeline/
├── docs/
├── logs/
├── scripts/
├── sql/
├── src/
├── .env.example
├── .gitignore
├── requirements.txt
└── README.md
```

## Author

NovaMart Data Warehouse Pipeline Project

import pandas as pd
from sqlalchemy import text
import numpy as np
from config import engine

# =====================================================
# 1. Common Function
# =====================================================

#creating function that read info from bronze tables
def read_bronze(table_name):
    query = f'select * from `{table_name}`'
    return pd.read_sql(query, con=engine)

#Creating function that can either create table or truncate table if not exists 
def silver(df,table_name,create_sql):
    with engine.begin() as conn:
        conn.execute(text(create_sql))

        conn.execute(
            text(f'Truncate TABLE`{table_name}`')
        )
    df.to_sql(
        name=table_name,
        con=engine,
        if_exists="append",
        index=False
    )

def clean_text(df,columns):
    for col in columns:
        df[col] = (
            df[col]
            .astype("string")
            .str.strip()
            .replace("", pd.NA)
        )
    return df

def integer(series):
    return pd.to_numeric(
        series,
        errors="coerce"
    ).astype("Int64")

# =====================================================
# 2. CRM Customer Details
# =====================================================

def load_crm_cust_info():
    print("Loading: silver_crm_cust_info")
    df = read_bronze("bronze_crm_cust_info")

    # Clean text columns
    text_columns = [
                "cst_key",
                "cst_firstname",
                "cst_lastname",
                "cst_marital_status",
                "cst_gndr"
    ]
    
    df = clean_text(df, text_columns)

    # Convert data types 
    df["cst_id"] = integer(df["cst_id"])

    # Convert data types
    df["cst_create_date"] = pd.to_datetime(
        df["cst_create_date"],
        errors="coerce"
    ).dt.date

    # Remove NULL Customer ID
    df =df[df["cst_id"].notna()].copy()

    # Deduplication: Keep latest customer record
    df = df.sort_values(
    by=["cst_id","cst_create_date"],
    ascending = [True,False],
    na_position = "last"
)

    df = df.drop_duplicates(
    subset = ["cst_id"],
    keep = "first"
)
    
    # Normalize Marital Status
    marital_map = {
    "S":"Single",
    "M":"Married"
}

    df["cst_marital_status"] = (
        df["cst_marital_status"]
    .str.upper()
    .map(marital_map)
    .fillna("n/a")
)
    
    # Normalize Gender
    gender_map = {
    "F":"Female",
    "M":"Male"
}

    df["cst_gndr"] = (
    df["cst_gndr"]
    .str.upper()
    .map(gender_map)
    .fillna("n/a")
)
    
    # Select final columns
    df = df[
    [
            "cst_id",
            "cst_key",
            "cst_firstname",
            "cst_lastname",
            "cst_marital_status",
            "cst_gndr",
            "cst_create_date"
]
]

    create_sql = """
            CREATE TABLE IF NOT EXISTS silver_crm_cust_info (

            cst_id INT,
            cst_key VARCHAR(50),
            cst_firstname VARCHAR(50),
         cst_lastname VARCHAR(50),
            cst_marital_status VARCHAR(50),
            cst_gndr VARCHAR(50),
            cst_create_date DATE,
            dwh_create_date DATETIME(6)
            DEFAULT CURRENT_TIMESTAMP(6)
    )
"""

    silver(
    df,
    "silver_crm_cust_info",
    create_sql
)

    print("CRM Customer Table Complete!")

# =====================================================
# 3. CRM Product Info
# =====================================================

def load_crm_prd_info():

    print("Loading: silver_crm_prd_info")

    df = read_bronze("bronze_crm_prd_info")

    # Clean text columns
    text_columns = [
        "cat_id",
        "prd_key",
        "prd_nm",
        "prd_line"
    ]

    df = clean_text(df, text_columns)

    # Convert data types
    df["prd_id"] = integer(df["prd_id"])
    df["prd_cost"] = integer(df["prd_cost"])

    df["prd_start_dt"] = pd.to_datetime(
        df["prd_start_dt"],
        errors="coerce"
    )

    # Extract Category ID
    df["cat_id"] = (
        df["prd_key"]
        .str.slice(0, 5)
        .str.replace("-", "_", regex=False)
    )

    # Extract Product Key
    df["prd_key"] = df["prd_key"].str.slice(6)

    # Replace NULL Product Cost with 0
    df["prd_cost"] = df["prd_cost"].fillna(0)

    # Normalize Product Line
    product_line_map = {
        "M": "Mountain",
        "R": "Road",
        "S": "Other Sales",
        "T": "Touring"
    }

    df["prd_line"] = (
        df["prd_line"]
        .str.upper()
        .map(product_line_map)
        .fillna("n/a")
    )

    # Calculate Product End Date
    df = df.sort_values(
        by=["prd_key", "prd_start_dt"]
    )

    df["prd_end_dt"] = (
        df.groupby("prd_key")["prd_start_dt"]
        .shift(-1)
        - pd.Timedelta(days=1)
    )

    # Convert dates
    df["prd_start_dt"] = df["prd_start_dt"].dt.date
    df["prd_end_dt"] = df["prd_end_dt"].dt.date

    # Select final columns
    df = df[
        [
            "prd_id",
            "cat_id",
            "prd_key",
            "prd_nm",
            "prd_cost",
            "prd_line",
            "prd_start_dt",
            "prd_end_dt"
        ]
    ]

    create_sql = """
    CREATE TABLE IF NOT EXISTS silver_crm_prd_info (

        prd_id INT,
        cat_id VARCHAR(50),
        prd_key VARCHAR(50),
        prd_nm VARCHAR(50),
        prd_cost INT,
        prd_line VARCHAR(50),
        prd_start_dt DATE,
        prd_end_dt DATE,
        dwh_create_date DATETIME(6)
            DEFAULT CURRENT_TIMESTAMP(6)
    )
    """

    silver(
        df,
        "silver_crm_prd_info",
        create_sql
    )

    print("CRM Product Table Completed!")


# =====================================================
# 4. CRM SALES DETAILS
# =====================================================

def load_crm_sales_details():

    print("Loading: silver_crm_sales_details")

    df = read_bronze("bronze_crm_sales_details")

    # Clean text columns
    df = clean_text(
        df,
        ["sls_ord_num", "sls_prd_key"]
    )

    # Convert numeric columns
    numeric_columns = [
        "sls_cust_id",
        "sls_sales",
        "sls_quantity",
        "sls_price"
    ]

    for col in numeric_columns:

        df[col] = integer(df[col])

    # Validate date columns
    date_columns = [
        "sls_order_dt",
        "sls_ship_dt",
        "sls_due_dt"
    ]

    for col in date_columns:

        raw_date = df[col].astype("string").str.strip()

        valid_date = (
            raw_date.notna()
            & raw_date.ne("0")
            & raw_date.str.fullmatch(r"\d{8}", na=False)
        )

        df[col] = pd.to_datetime(
            raw_date.where(valid_date),
            format="%Y%m%d",
            errors="coerce"
        ).dt.date

    # Calculate expected sales
    expected_sales = (
        df["sls_quantity"] * df["sls_price"].abs()
    )

    # Validate Sales
    valid_sales = (
        df["sls_sales"].notna()
        & df["sls_sales"].gt(0)
        & df["sls_sales"].eq(expected_sales)
    )

    df["sls_sales"] = df["sls_sales"].where(
        valid_sales,
        expected_sales
    )

    # Calculate Price if missing or invalid
    fallback_price = (
        df["sls_sales"].astype("Float64")
        / df["sls_quantity"].replace(0, pd.NA).astype("Float64")
    )

    fallback_price = np.trunc(fallback_price)

    valid_price = (
        df["sls_price"].notna()
        & df["sls_price"].gt(0)
    )

    df["sls_price"] = df["sls_price"].where(
        valid_price,
        fallback_price
    ).astype("Int64")

    # Select final columns
    df = df[
        [
            "sls_ord_num",
            "sls_prd_key",
            "sls_cust_id",
            "sls_order_dt",
            "sls_ship_dt",
            "sls_due_dt",
            "sls_sales",
            "sls_quantity",
            "sls_price"
        ]
    ]

    create_sql = """
    CREATE TABLE IF NOT EXISTS silver_crm_sales_details (

        sls_ord_num VARCHAR(50),
        sls_prd_key VARCHAR(50),
        sls_cust_id INT,
        sls_order_dt DATE,
        sls_ship_dt DATE,
        sls_due_dt DATE,
        sls_sales INT,
        sls_quantity INT,
        sls_price INT,
        dwh_create_date DATETIME(6)
            DEFAULT CURRENT_TIMESTAMP(6)
    )
    """

    silver(
        df,
        "silver_crm_sales_details",
        create_sql
    )

    print("CRM Sales Details Table Completed!")


# =====================================================
# 5. ERP CUSTOMER
# =====================================================

def load_erp_cust_az12():

    print("Loading: silver_erp_cust_az12")

    df = read_bronze("bronze_erp_cust_az12")

    df = clean_text(
        df,
        ["cid", "gen"]
    )

    # Remove NAS Prefix
    df["cid"] = df["cid"].where(
        ~df["cid"].str.startswith("NAS", na=False),
        df["cid"].str.slice(3)
    )

    # Convert Birthdate
    df["bdate"] = pd.to_datetime(
        df["bdate"],
        errors="coerce"
    )

    # Remove Future Birthdates
    today = pd.Timestamp.now().normalize()

    df.loc[
        df["bdate"] > today,
        "bdate"
    ] = pd.NaT

    df["bdate"] = df["bdate"].dt.date

    # Normalize Gender
    df["gen"] = df["gen"].str.upper()

    df["gen"] = df["gen"].replace({
        "F": "Female",
        "FEMALE": "Female",
        "M": "Male",
        "MALE": "Male"
    })

    df["gen"] = df["gen"].fillna("n/a")

    df = df[
        ["cid", "bdate", "gen"]
    ]

    create_sql = """
    CREATE TABLE IF NOT EXISTS silver_erp_cust_az12 (

        cid VARCHAR(50),
        bdate DATE,
        gen VARCHAR(50),
        dwh_create_date DATETIME(6)
            DEFAULT CURRENT_TIMESTAMP(6)
    )
    """

    silver(
        df,
        "silver_erp_cust_az12",
        create_sql
    )

    print("ERP Customer Table Completed!")


# =====================================================
# 6. ERP LOCATION
# =====================================================

def load_erp_loc_a101():

    print("Loading: silver_erp_loc_a101")

    df = read_bronze("bronze_erp_loc_a101")

    df = clean_text(
        df,
        ["cid", "cntry"]
    )

    # Remove Hyphen from Customer ID
    df["cid"] = df["cid"].str.replace(
        "-", "",
        regex=False
    )

    # Normalize Country
    country_map = {
        "DE": "Germany",
        "US": "United States",
        "USA": "United States"
    }

    df["cntry"] = (
        df["cntry"]
        .str.upper()
        .map(country_map)
        .fillna(df["cntry"])
        .fillna("n/a")
    )

    df = df[
        ["cid", "cntry"]
    ]

    create_sql = """
    CREATE TABLE IF NOT EXISTS silver_erp_loc_a101 (

        cid VARCHAR(50),
        cntry VARCHAR(50),
        dwh_create_date DATETIME(6)
            DEFAULT CURRENT_TIMESTAMP(6)
    )
    """

    silver(
        df,
        "silver_erp_loc_a101",
        create_sql
    )

    print("ERP Location Completed!")


# =====================================================
# 7. ERP PRODUCT CATEGORY
# =====================================================

def load_erp_px_cat_g1v2():

    print("Loading: silver_erp_px_cat_g1v2")

    df = read_bronze("bronze_erp_px_cat_g1v2")

    # Select columns without transformation
    df = df[
        [
            "id",
            "cat",
            "subcat",
            "maintenance"
        ]
    ]

    create_sql = """
    CREATE TABLE IF NOT EXISTS silver_erp_px_cat_g1v2 (

        id VARCHAR(50),
        cat VARCHAR(50),
        subcat VARCHAR(50),
        maintenance VARCHAR(50),
        dwh_create_date DATETIME(6)
            DEFAULT CURRENT_TIMESTAMP(6)
    )
    """

    silver(
        df,
        "silver_erp_px_cat_g1v2",
        create_sql
    )

    print("ERP Product Category Completed!")


# =====================================================
# 8. RUN ALL SILVER TABLES
# =====================================================

def load_silver():

    try:

        print("\n================================")
        print("       LOADING SILVER LAYER")
        print("================================")

        load_crm_cust_info()

        load_crm_prd_info()

        load_crm_sales_details()

        load_erp_cust_az12()

        load_erp_loc_a101()

        load_erp_px_cat_g1v2()

        print("\n================================")
        print("    SILVER LAYER COMPLETED")
        print("================================")

    except Exception as e:

        print("\n================================")
        print(" ERROR DURING SILVER LOADING")
        print("================================")

        print("Error Message:", str(e))

        raise

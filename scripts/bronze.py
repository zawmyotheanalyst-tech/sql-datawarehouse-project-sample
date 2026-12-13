import pandas as pd
from pathlib import Path
from config import engine

# Source folder
source_folder = Path(r"C:\Users\user\Downloads\DE")

print("Bronze module imported successfully")


# Creating Bronze function
def load_bronze():

    print("Loading Bronze Layer.....")

    # Find all CSV files
    csv_files = list(source_folder.rglob("*.csv"))

    if not csv_files:
        raise FileNotFoundError("No CSV Files Found!")

    # Loop through every CSV file
    for file in csv_files:

        try:
            print(f"Loading: {file.name}")

            # Read CSV files
            source = pd.read_csv(
                file,
                dtype=str,
                keep_default_na=False
            )

            # Create table names
            bronze_table = "bronze_" + file.stem.lower()

            # Load into MySQL
            source.to_sql(
                name=bronze_table,
                con=engine,
                if_exists="replace",
                index=False
            )

            print(f"Loaded successfully: {bronze_table}")

        except Exception as e:
            print(f"Error loading {file.name}: {e}")
            raise

    print("Bronze Layer Complete")


import pandas as pd
from pathlib import Path
from config import engine

#Source folder
souce_folder = Path('DE')

#Creating bronze function
def load_bronze():
    print('====================')
    print('Loading Bronze Layer')
    print('====================')

#Find all csv files
csv_files = list(souce_folder.rglob("*.csv"))

if not csv_files:
    raise FileNotFoundError("No CSV Files Found!")

for file in csv_files:
    print(f"Loading:{file.name}")

#Read CSV Files
source = pd.read_csv(
    file,dtype=str,keep_default_na=False
)

#Create Table names
bronze_table = 'bronze_'+file.stem.lower()

#Load into Mysql
source.to_sql(
    name = bronze_table,
    con=engine,
    if_exists='replace',
    index=False
)
print(f'loaded:{bronze_table}')
print("Bronze Layer Complete")


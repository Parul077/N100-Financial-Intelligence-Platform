
from src.etl.loader import load_companies

file_path = "data/raw/companies.xlsx"

companies = load_companies(file_path)

print("Companies loaded successfully!")
print("Total records:", len(companies))
print("Columns:", companies.columns.tolist())

print("\nFirst five records:")
print(companies.head())

print("\nMissing values:")
print(companies.isnull().sum())

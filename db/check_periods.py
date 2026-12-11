
import sqlite3
from pathlib import Path

DB_PATH = Path(__file__).resolve().parent / "nifty100.db"

connection = sqlite3.connect(DB_PATH)

query = """
SELECT DISTINCT year
FROM profitandloss
WHERE company_id = 'INFY'
ORDER BY year;
"""

cursor = connection.cursor()
cursor.execute(query)

print("\nFINANCIAL PERIODS – INFOSYS")
print("=" * 40)

for row in cursor.fetchall():
    print(row[0])

connection.close()

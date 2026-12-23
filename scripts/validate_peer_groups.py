import sqlite3
import pandas as pd
import yaml

with open("config/peer_groups.yaml", encoding="utf-8") as f:
    config = yaml.safe_load(f)

groups = config["peer_groups"]

conn = sqlite3.connect("db/nifty100.db")

df = pd.read_sql_query("""
    SELECT
        company_id,
        broad_sector,
        sub_sector
    FROM sectors
""", conn)

conn.close()

assignments = []

for group_name, sub_sectors in groups.items():
    for sub_sector in sub_sectors:
        matches = df[df["sub_sector"] == sub_sector]

        # Disambiguate the duplicated Conglomerates label.
        if sub_sector == "Conglomerates":
            continue

        for _, row in matches.iterrows():
            assignments.append({
                "company_id": row["company_id"],
                "peer_group": group_name,
                "sub_sector": row["sub_sector"],
            })

# Explicit sector-aware Conglomerates assignment.
conglomerates = df[df["sub_sector"] == "Conglomerates"]

for _, row in conglomerates.iterrows():
    group = (
        "Energy & Utilities"
        if row["broad_sector"] == "Energy"
        else "Industrials & Capital Goods"
    )

    assignments.append({
        "company_id": row["company_id"],
        "peer_group": group,
        "sub_sector": row["sub_sector"],
    })

assigned = pd.DataFrame(assignments)

print("========== PEER GROUP VALIDATION ==========")
print("Configured peer groups:", len(groups))
print("Companies assigned:", assigned["company_id"].nunique())
print("Assignment rows:", len(assigned))

print("\n========== GROUP COUNTS ==========")
print(
    assigned.groupby("peer_group")["company_id"]
    .nunique()
    .sort_values(ascending=False)
    .to_string()
)

print("\n========== DUPLICATE ASSIGNMENTS ==========")
duplicates = assigned[
    assigned.duplicated("company_id", keep=False)
]

print(duplicates.to_string(index=False))

print("\n========== UNASSIGNED COMPANIES ==========")
unassigned = set(df["company_id"]) - set(assigned["company_id"])
print(sorted(unassigned))

print("\n========== IT SERVICES ==========")
print(
    assigned[assigned["peer_group"] == "IT Services"]
    .to_string(index=False)
)

print("\n========== FMCG ==========")
print(
    assigned[assigned["peer_group"] == "FMCG"]
    .to_string(index=False)
)

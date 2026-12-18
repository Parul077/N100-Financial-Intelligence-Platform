
import sqlite3
import pandas as pd

DB = "db/nifty100.db"

con = sqlite3.connect(DB)

print("===== DATABASE COUNTS =====")
print("Companies:", con.execute(
    "SELECT COUNT(*) FROM companies"
).fetchone()[0])
print("Ratio rows:", con.execute(
    "SELECT COUNT(*) FROM financial_ratios"
).fetchone()[0])
print("Ratio companies:", con.execute(
    "SELECT COUNT(DISTINCT company_id) FROM financial_ratios"
).fetchone()[0])

print("\n===== KPI NULL COUNTS =====")
columns = [
    "revenue_cagr_5yr",
    "pat_cagr_5yr",
    "eps_cagr_5yr",
    "capex_intensity_pct",
    "fcf_conversion_pct",
    "cfo_quality_score",
    "cfo_quality_label",
    "capital_allocation_pattern",
    "composite_quality_score",
]

for col in columns:
    count = con.execute(
        f"SELECT COUNT(*) FROM financial_ratios WHERE {col} IS NULL"
    ).fetchone()[0]
    print(f"{col}: {count} NULL")

print("\n===== COMPANIES MISSING FROM RATIO TABLE =====")
print(con.execute("""
    SELECT id FROM companies
    WHERE id NOT IN (
        SELECT DISTINCT company_id FROM financial_ratios
    )
""").fetchall())

pnl = pd.read_sql_query("""
    SELECT company_id, year, sales, net_profit, eps
    FROM profitandloss
""", con)

bs = pd.read_sql_query("""
    SELECT company_id, year, equity_capital, reserves
    FROM balancesheet
""", con)

ratios = pd.read_sql_query("""
    SELECT id, company_id, year,
           return_on_equity_pct, revenue_cagr_5yr
    FROM financial_ratios
""", con)

con.close()

# Select companies with at least six consecutive annual P&L periods.
pnl["date"] = pd.to_datetime(
    pnl["year"], format="%b %Y", errors="coerce"
)
pnl = pnl.dropna(subset=["date"]).sort_values(
    ["company_id", "date"]
)

candidates = []

for company, group in pnl.groupby("company_id"):
    group = group.drop_duplicates("year").sort_values("date")

    for i in range(5, len(group)):
        window = group.iloc[i-5:i+1]
        years = window["date"].dt.year.tolist()

        if all(years[j] - years[j-1] == 1 for j in range(1, 6)):
            candidates.append((company, window.iloc[-1]["year"]))
            break

# Use three distinct companies with matching balance sheet and ratio data.
selected = []

for company, year in candidates:
    p = pnl[(pnl.company_id == company) & (pnl.year == year)]
    b = bs[(bs.company_id == company) & (bs.year == year)]
    r = ratios[(ratios.company_id == company) & (ratios.year == year)]

    if len(p) == 1 and len(b) == 1 and len(r) >= 1:
        selected.append((company, year))

    if len(selected) == 3:
        break

print("\n===== THREE MANUAL SPOT-CHECKS =====")

for company, year in selected:
    p = pnl[pnl.company_id == company].copy()
    p = p.sort_values("date")
    current_index = p.index[p.year == year][0]
    position = p.index.get_loc(current_index)
    window = p.iloc[position-5:position+1]

    start_sales = window.iloc[0]["sales"]
    end_sales = window.iloc[-1]["sales"]

    manual_cagr = None
    if start_sales > 0 and end_sales > 0:
        manual_cagr = (
            (end_sales / start_sales) ** (1 / 5) - 1
        ) * 100

    b = bs[(bs.company_id == company) & (bs.year == year)].iloc[0]
    net_profit = p[p.year == year].iloc[0]["net_profit"]
    equity = b.equity_capital + b.reserves

    manual_roe = (
        net_profit / equity * 100
        if pd.notna(equity) and equity > 0
        else None
    )

    stored = ratios[
        (ratios.company_id == company) & (ratios.year == year)
    ].iloc[0]

    print(f"\n{company} — {year}")
    print("Manual ROE:", manual_roe)
    print("Database ROE:", stored.return_on_equity_pct)
    print("ROE difference:",
          abs(manual_roe - stored.return_on_equity_pct)
          if manual_roe is not None
          and pd.notna(stored.return_on_equity_pct) else None)

    print("Manual Revenue CAGR:", manual_cagr)
    print("Database Revenue CAGR:", stored.revenue_cagr_5yr)
    print("CAGR difference:",
          abs(manual_cagr - stored.revenue_cagr_5yr)
          if manual_cagr is not None
          and pd.notna(stored.revenue_cagr_5yr) else None)

if len(selected) < 3:
    print("\nWARNING: Fewer than three eligible companies found.")


import sqlite3
from pathlib import Path
from collections import defaultdict
import math
import re

import pandas as pd

from src.analytics.cagr import calculate_period_aware_cagr
from src.analytics.ratios import (
    calculate_net_profit_margin,
    calculate_operating_profit_margin,
    calculate_return_on_equity,
    calculate_debt_to_equity,
    calculate_interest_coverage,
    calculate_asset_turnover,
    calculate_ebit,
    calculate_return_on_capital_employed,
)
from src.analytics.cashflow_kpis import (
    calculate_free_cash_flow,
    calculate_capex_intensity,
    calculate_fcf_conversion_rate,
    calculate_cfo_quality_score,
    classify_cfo_quality,
    classify_capex_intensity,
    classify_capital_allocation,
)

ROOT = Path(__file__).resolve().parents[1]
DB_PATH = ROOT / "db" / "nifty100.db"
REPORT_PATH = ROOT / "reports" / "sprint2_day12_edge_cases.log"

ANNUAL_PATTERN = re.compile(
    r"^(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec) \d{4}$"
)

CAGR_FIELDS = [
    "revenue_cagr_5yr",
    "pat_cagr_5yr",
    "eps_cagr_5yr",
]


def valid_number(value):
    if value is None or pd.isna(value):
        return None
    value = float(value)
    return value if math.isfinite(value) else None


def annual_period(value):
    value = str(value).strip()
    return value if ANNUAL_PATTERN.fullmatch(value) else None


def main():
    if not DB_PATH.exists():
        raise FileNotFoundError(DB_PATH)

    con = sqlite3.connect(DB_PATH)
    exceptions = []
    inserted = 0
    cagr_updates = 0
    cashflow_updates = 0
    ambiguous_periods = 0

    try:
        con.execute("BEGIN IMMEDIATE")

        def read_table(table):
            return pd.read_sql_query(
                f"SELECT * FROM {table}", con
            )

        pnl = read_table("profitandloss")
        bs = read_table("balancesheet")
        cf = read_table("cashflow")
        sectors = read_table("sectors")
        companies = read_table("companies")

        for df in [pnl, bs, cf, sectors]:
            df["company_id"] = df["company_id"].astype(str).str.strip()

        pnl["year"] = pnl["year"].astype(str).str.strip()
        bs["year"] = bs["year"].astype(str).str.strip()
        cf["year"] = cf["year"].astype(str).str.strip()

        pnl = pnl[pnl["year"].map(annual_period).notna()].copy()
        bs = bs[bs["year"].map(annual_period).notna()].copy()
        cf = cf[cf["year"].map(annual_period).notna()].copy()

        if pnl.duplicated(["company_id", "year"]).any():
            raise ValueError("Duplicate annual P&L records detected.")

        # One source record per company-period is required for mapping.
        cf_counts = cf.groupby(["company_id", "year"]).size()
        ambiguous_keys = set(cf_counts[cf_counts > 1].index.tolist())

        for company_id, year in sorted(ambiguous_keys):
            exceptions.append(
                f"AMBIGUOUS CASH FLOW: {company_id} {year}; "
                "cash-flow KPI mapping skipped."
            )

        cf_unique = cf[
            ~cf.set_index(["company_id", "year"]).index.isin(
                ambiguous_keys
            )
        ].copy()

        cf_map = {
            (r.company_id, r.year): r
            for r in cf_unique.itertuples(index=False)
        }

        bs_map = {
            (r.company_id, r.year): r
            for r in bs.itertuples(index=False)
        }

        sector_map = dict(
            zip(sectors.company_id, sectors.broad_sector)
        )

        pnl_groups = {
            company: group.sort_values(
                "year",
                key=lambda s: pd.to_datetime(
                    s, format="%b %Y", errors="coerce"
                )
            )
            for company, group in pnl.groupby("company_id")
        }

        # Add only columns that do not already exist.
        new_columns = {
            "revenue_cagr_5yr": "REAL",
            "pat_cagr_5yr": "REAL",
            "eps_cagr_5yr": "REAL",
            "composite_quality_score": "REAL",
            "capex_intensity_pct": "REAL",
            "fcf_conversion_pct": "REAL",
            "cfo_quality_score": "REAL",
            "cfo_quality_label": "TEXT",
            "capital_allocation_pattern": "TEXT",
        }

        existing_columns = {
            row[1]
            for row in con.execute(
                "PRAGMA table_info(financial_ratios)"
            )
        }

        for column, dtype in new_columns.items():
            if column not in existing_columns:
                con.execute(
                    f"ALTER TABLE financial_ratios "
                    f"ADD COLUMN {column} {dtype}"
                )

        ratio_rows = con.execute(
            "SELECT id, company_id, year FROM financial_ratios"
        ).fetchall()

        ratio_counts = defaultdict(int)
        for _, company, year in ratio_rows:
            ratio_counts[(company, year)] += 1

        # Calculate CAGR for every existing ratio row from P&L history.
        for row_id, company, year in ratio_rows:
            group = pnl_groups.get(company)

            if group is None or year not in set(group["year"]):
                continue

            history = group[group["year"] <= year].tail(6)
            history = history.sort_values(
                "year",
                key=lambda s: pd.to_datetime(
                    s, format="%b %Y", errors="coerce"
                )
            )

            periods = history["year"].tolist()

            values = []
            for source in ["sales", "net_profit", "eps"]:
                value, status = calculate_period_aware_cagr(
                    history[source].tolist(), periods, 5
                )
                values.append(valid_number(value))

            con.execute(
                """
                UPDATE financial_ratios
                SET revenue_cagr_5yr = ?,
                    pat_cagr_5yr = ?,
                    eps_cagr_5yr = ?
                WHERE id = ?
                """,
                (*values, row_id),
            )
            cagr_updates += 1

        # Clear previously copied cash-flow KPI values on ambiguous
        # company-period groups. Do not alter original source columns.
        for company, year in ambiguous_keys:
            con.execute(
                """
                UPDATE financial_ratios
                SET capex_intensity_pct = NULL,
                    fcf_conversion_pct = NULL,
                    cfo_quality_score = NULL,
                    cfo_quality_label = NULL,
                    capital_allocation_pattern = NULL
                WHERE company_id = ? AND year = ?
                """,
                (company, year),
            )
            ambiguous_periods += 1

        # Insert missing annual periods for all companies.
        # Existing company-period records are never replaced.
        for company, group in pnl_groups.items():
            for p in group.itertuples(index=False):
                key = (company, p.year)

                exists = con.execute(
                    """
                    SELECT COUNT(*)
                    FROM financial_ratios
                    WHERE company_id = ? AND year = ?
                    """,
                    key,
                ).fetchone()[0]

                if exists:
                    continue

                balance = bs_map.get(key)
                cash = cf_map.get(key)
                sector = sector_map.get(company)

                equity = (
                    valid_number(balance.equity_capital)
                    if balance else None
                )
                reserves = (
                    valid_number(balance.reserves)
                    if balance else None
                )
                borrowings = (
                    valid_number(balance.borrowings)
                    if balance else None
                )
                assets = (
                    valid_number(balance.total_assets)
                    if balance else None
                )

                sales = valid_number(p.sales)
                profit = valid_number(p.net_profit)
                operating_profit = valid_number(p.operating_profit)
                interest = valid_number(p.interest)
                other_income = valid_number(p.other_income)

                roe = calculate_return_on_equity(
                    profit, equity, reserves
                ) if balance else None

                debt_equity = calculate_debt_to_equity(
                    borrowings, equity, reserves
                ) if balance else None

                asset_turnover = calculate_asset_turnover(
                    sales, assets
                ) if balance else None

                ebit = calculate_ebit(
                    p.profit_before_tax, interest
                )

                roce = calculate_return_on_capital_employed(
                    ebit, equity, reserves, borrowings
                ) if balance else None

                npm = calculate_net_profit_margin(profit, sales)
                opm = calculate_operating_profit_margin(
                    operating_profit, sales, p.opm_percentage
                )
                icr = calculate_interest_coverage(
                    operating_profit, other_income, interest
                )

                cfo = (
                    valid_number(cash.operating_activity)
                    if cash else None
                )
                cfi = (
                    valid_number(cash.investing_activity)
                    if cash else None
                )
                cff = (
                    valid_number(cash.financing_activity)
                    if cash else None
                )

                fcf = calculate_free_cash_flow(cfo, cfi)
                capex = (
                    abs(cfi) if cfi is not None else None
                )
                capex_intensity = calculate_capex_intensity(
                    cfi, sales
                )
                fcf_conversion = calculate_fcf_conversion_rate(
                    fcf, operating_profit
                )

                # CFO quality uses up to five annual observations.
                history = group[group["year"] <= p.year].tail(5)
                cfo_history = []
                pat_history = []

                for h in history.itertuples(index=False):
                    hcash = cf_map.get((company, h.year))
                    if hcash is not None:
                        cfo_history.append(
                            valid_number(hcash.operating_activity)
                        )
                        pat_history.append(valid_number(h.net_profit))

                quality = None
                if cfo_history and all(
                    x is not None for x in cfo_history + pat_history
                ):
                    quality = calculate_cfo_quality_score(
                        cfo_history, pat_history
                    )

                quality_label = classify_cfo_quality(quality)
                allocation = classify_capital_allocation(
                    cfo, cfi, cff, quality
                )

                # Five-year CAGR using annual P&L history.
                history6 = group[group["year"] <= p.year].tail(6)
                periods = history6["year"].tolist()

                cagr_values = []
                for source in ["sales", "net_profit", "eps"]:
                    value, status = calculate_period_aware_cagr(
                        history6[source].tolist(), periods, 5
                    )
                    cagr_values.append(valid_number(value))

                eps = valid_number(p.eps)
                payout = valid_number(p.dividend_payout)

                # Existing source uses face value from companies table.
                company_row = companies[
                    companies["id"] == company
                ]
                face_value = (
                    valid_number(company_row.iloc[0]["face_value"])
                    if not company_row.empty else None
                )

                book_value = None
                if (
                    balance and equity is not None
                    and reserves is not None
                    and face_value and face_value > 0
                ):
                    shares = equity / face_value
                    if shares > 0:
                        book_value = (equity + reserves) / shares

                row_id = f"DAY12_{company}_{p.year.replace(' ', '_')}"

                con.execute(
                    """
                    INSERT INTO financial_ratios (
                        id, company_id, year,
                        net_profit_margin_pct,
                        operating_profit_margin_pct,
                        return_on_equity_pct,
                        debt_to_equity,
                        interest_coverage,
                        asset_turnover,
                        free_cash_flow_cr,
                        capex_cr,
                        earnings_per_share,
                        book_value_per_share,
                        dividend_payout_ratio_pct,
                        total_debt_cr,
                        cash_from_operations_cr,
                        revenue_cagr_5yr,
                        pat_cagr_5yr,
                        eps_cagr_5yr,
                        composite_quality_score,
                        capex_intensity_pct,
                        fcf_conversion_pct,
                        cfo_quality_score,
                        cfo_quality_label,
                        capital_allocation_pattern
                    )
                    VALUES (
                        ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?,
                        ?, ?, ?, ?, ?, ?, NULL, ?, ?, ?, ?, ?
                    )
                    """,
                    (
                        row_id, company, p.year,
                        valid_number(npm),
                        valid_number(opm),
                        valid_number(roe),
                        valid_number(debt_equity),
                        valid_number(icr),
                        valid_number(asset_turnover),
                        valid_number(fcf),
                        valid_number(capex),
                        eps,
                        valid_number(book_value),
                        payout,
                        borrowings,
                        cfo,
                        *cagr_values,
                        valid_number(capex_intensity),
                        valid_number(fcf_conversion),
                        valid_number(quality),
                        quality_label,
                        allocation,
                    ),
                )

                inserted += 1

                if not balance:
                    exceptions.append(
                        f"BALANCE SHEET UNAVAILABLE: {company} "
                        f"{p.year}; balance-sheet-dependent KPIs NULL."
                    )

                if not cash:
                    exceptions.append(
                        f"CASH FLOW UNAVAILABLE: {company} {p.year}; "
                        "cash-flow-dependent KPIs NULL."
                    )

        # Populate new cash-flow KPI fields only for unique source periods
        # and only for ratio periods with exactly one existing row.
        for key, cash in cf_map.items():
            company, year = key

            matching = con.execute(
                """
                SELECT id FROM financial_ratios
                WHERE company_id = ? AND year = ?
                """,
                key,
            ).fetchall()

            if len(matching) != 1:
                if len(matching) > 1:
                    exceptions.append(
                        f"AMBIGUOUS RATIO MATCH: {company} {year}; "
                        "cash-flow KPI mapping skipped."
                    )
                continue

            p = pnl[
                (pnl.company_id == company) & (pnl.year == year)
            ]
            if len(p) != 1:
                continue

            p = p.iloc[0]
            cfo = valid_number(cash.operating_activity)
            cfi = valid_number(cash.investing_activity)
            cff = valid_number(cash.financing_activity)
            sales = valid_number(p.sales)
            op = valid_number(p.operating_profit)

            fcf = calculate_free_cash_flow(cfo, cfi)
            intensity = calculate_capex_intensity(cfi, sales)
            conversion = calculate_fcf_conversion_rate(fcf, op)

            # Build a rolling five-period CFO quality series.
            group = pnl_groups.get(company)
            hist = group[group.year <= year].tail(5)
            cfo_values, pat_values = [], []

            for h in hist.itertuples(index=False):
                hcash = cf_map.get((company, h.year))
                if hcash is not None:
                    cfo_values.append(
                        valid_number(hcash.operating_activity)
                    )
                    pat_values.append(valid_number(h.net_profit))

            quality = None
            if cfo_values and all(
                x is not None for x in cfo_values + pat_values
            ):
                quality = calculate_cfo_quality_score(
                    cfo_values, pat_values
                )

            allocation = classify_capital_allocation(
                cfo, cfi, cff, quality
            )

            con.execute(
                """
                UPDATE financial_ratios
                SET capex_intensity_pct = ?,
                    fcf_conversion_pct = ?,
                    cfo_quality_score = ?,
                    cfo_quality_label = ?,
                    capital_allocation_pattern = ?
                WHERE id = ?
                """,
                (
                    valid_number(intensity),
                    valid_number(conversion),
                    valid_number(quality),
                    classify_cfo_quality(quality),
                    allocation,
                    matching[0][0],
                ),
            )
            cashflow_updates += 1

        # Verify coverage before committing.
        total_rows = con.execute(
            "SELECT COUNT(*) FROM financial_ratios"
        ).fetchone()[0]

        company_count = con.execute(
            "SELECT COUNT(DISTINCT company_id) FROM financial_ratios"
        ).fetchone()[0]

        missing_companies = con.execute(
            """
            SELECT id FROM companies
            WHERE id NOT IN (
                SELECT DISTINCT company_id FROM financial_ratios
            )
            """
        ).fetchall()

        if company_count != 92 or missing_companies:
            raise RuntimeError(
                f"Coverage failure: {company_count} companies; "
                f"missing={missing_companies}"
            )

        if total_rows < 1100:
            raise RuntimeError("Financial ratio row count below 1,100.")

        con.commit()

        integrity = con.execute(
            "PRAGMA integrity_check"
        ).fetchone()[0]

        if integrity != "ok":
            raise RuntimeError(f"Integrity check failed: {integrity}")

        REPORT_PATH.parent.mkdir(exist_ok=True)

        with REPORT_PATH.open("w", encoding="utf-8") as f:
            f.write("SPRINT 2 DAY 12 — INTEGRATION EDGE CASES\n")
            f.write("=" * 55 + "\n\n")
            f.write(f"New records inserted: {inserted}\n")
            f.write(f"CAGR rows updated: {cagr_updates}\n")
            f.write(f"Cash-flow rows updated: {cashflow_updates}\n")
            f.write(f"Ambiguous cash-flow periods: {ambiguous_periods}\n")
            f.write(f"Final ratio rows: {total_rows}\n")
            f.write(f"Companies represented: {company_count}\n")
            f.write(f"Database integrity: {integrity}\n\n")

            for item in exceptions:
                f.write(item + "\n")

        print("DAY 12 FINAL INTEGRATION SUCCESS")
        print("New records inserted:", inserted)
        print("CAGR rows updated:", cagr_updates)
        print("Cash-flow rows updated:", cashflow_updates)
        print("Ambiguous cash-flow periods:", ambiguous_periods)
        print("Financial ratio rows:", total_rows)
        print("Companies represented:", company_count)
        print("Missing companies:", missing_companies)
        print("Database integrity:", integrity)
        print("Exception report:", REPORT_PATH)

    except Exception:
        con.rollback()
        raise

    finally:
        con.close()


if __name__ == "__main__":
    main()

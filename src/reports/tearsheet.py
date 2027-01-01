"""2-page Company Tearsheet PDF generator using ReportLab & Matplotlib (Sprint 5 — Day 33).

Generates institutional 2-page A4 tearsheets saved as:
    ``reports/tearsheets/<TICKER>_tearsheet.pdf``

Page 1:
    - Navy header bar with company name, NSE ticker, sector, and business summary
    - 6 KPI tiles in 2 rows of 3 (ROE, ROCE, NPM, D/E, Revenue CAGR 5Y, FCF)
    - 10-year Revenue vs Net Profit grouped bar chart
    - 10-year ROE & ROCE dual-axis line chart

Page 2:
    - Capital Allocation badge + Cash Flow Quality & CapEx summary bar
    - 10-year Balance Sheet composition stacked bar chart (Equity, Borrowings, Other Liabilities)
    - Latest-year Cash Flow waterfall chart (CFO, CFI, CFF, Net Cash Flow)
    - Strengths (Pros — green bullets) & Risks (Cons — red bullets) from ``pros_cons_generated.csv``

Layout & Safety Rules:
    - Usable Width (UW) = 21.0 cm - 2 * 2.2 cm = 16.6 cm; all table column widths sum to UW.
    - All table cells use ``Paragraph`` with ``WORDWRAP``; text > 200 chars truncated with ``...``.
    - Handles missing Balance Sheet (e.g., SBIN), conflicting FCF (ABB), and short history (< 10 yrs).
"""

from __future__ import annotations

import io
import logging
import sqlite3
from pathlib import Path
from typing import Any
from xml.sax.saxutils import escape

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.platypus import (
    Image,
    PageBreak,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

logger = logging.getLogger(__name__)

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_DB_PATH = PROJECT_ROOT / "db" / "nifty100.db"
DEFAULT_PROS_CONS_CSV = PROJECT_ROOT / "output" / "pros_cons_generated.csv"
DEFAULT_CF_INTEL_XLSX = PROJECT_ROOT / "output" / "cashflow_intelligence.xlsx"
DEFAULT_TEARSHEETS_DIR = PROJECT_ROOT / "reports" / "tearsheets"

# A4 = 21.0 cm x 29.7 cm; margins 2.2 cm L/R -> Usable Width = 16.6 cm
PAGE_WIDTH, PAGE_HEIGHT = A4
MARGIN_LR = 2.2 * cm
MARGIN_TB = 1.4 * cm
USABLE_WIDTH = PAGE_WIDTH - 2 * MARGIN_LR  # 16.6 cm

NAVY = colors.HexColor("#17365D")
SLATE = colors.HexColor("#334155")
LIGHT_BG = colors.HexColor("#F1F5F9")
BORDER_GREY = colors.HexColor("#CBD5E1")
GREEN_DARK = colors.HexColor("#166534")
GREEN_BG = colors.HexColor("#DCFCE7")
RED_DARK = colors.HexColor("#991B1B")
RED_BG = colors.HexColor("#FEE2E2")
AMBER_DARK = colors.HexColor("#92400E")
AMBER_BG = colors.HexColor("#FEF3C7")
BLUE_DARK = colors.HexColor("#1E40AF")
BLUE_BG = colors.HexColor("#DBEAFE")

MAX_CELL_CHARS = 200


def truncate_text(text: Any, max_chars: int = MAX_CELL_CHARS) -> str:
    """Collapse whitespace and truncate strings longer than ``max_chars`` with ellipsis."""
    if text is None or (isinstance(text, float) and np.isnan(text)) or pd.isna(text):
        return ""
    cleaned = " ".join(str(text).split())
    if len(cleaned) <= max_chars:
        return cleaned
    return cleaned[: max_chars - 3].rstrip() + "..."


def _xml_safe(text: Any, max_chars: int = MAX_CELL_CHARS) -> str:
    return escape(truncate_text(text, max_chars=max_chars))


def _norm_ticker(val: Any) -> str:
    if pd.isna(val):
        return ""
    return str(val).strip().upper()


def _extract_year_int(val: Any) -> int | None:
    if pd.isna(val):
        return None
    text = str(val).strip()
    if len(text) >= 4 and text[-4:].isdigit():
        return int(text[-4:])
    return None


def _single_unambiguous(series: pd.Series) -> float | None:
    clean = pd.to_numeric(series, errors="coerce").replace([np.inf, -np.inf], np.nan).dropna()
    uniq = clean.drop_duplicates()
    if len(uniq) == 1:
        return float(uniq.iloc[0])
    return None


def _annual_dedup(df: pd.DataFrame, numeric_cols: list[str]) -> pd.DataFrame:
    """Keep up to 10 most recent annual rows (March preferred, unambiguous values)."""
    if df.empty:
        return pd.DataFrame(columns=["year", "year_int"] + numeric_cols)
    work = df.copy()
    work["year_int"] = work["year"].map(_extract_year_int)
    work = work.dropna(subset=["year_int"]).copy()
    work["year_int"] = work["year_int"].astype(int)
    work["_is_mar"] = work["year"].astype(str).str.strip().str.startswith("Mar ")

    rows: list[dict[str, Any]] = []
    for yr, grp in work.groupby("year_int", sort=True):
        march = grp.loc[grp["_is_mar"]]
        chosen = march if not march.empty else grp
        rec: dict[str, Any] = {
            "year": str(chosen.iloc[-1]["year"]).strip(),
            "year_int": int(yr),
        }
        for col in numeric_cols:
            rec[col] = _single_unambiguous(chosen[col]) if col in chosen.columns else None
        rows.append(rec)

    out = pd.DataFrame(rows).sort_values("year_int").tail(10).reset_index(drop=True)
    return out


def _fmt_num(val: Any, suffix: str = "", decimals: int = 2) -> str:
    if val is None or pd.isna(val):
        return "N/A"
    return f"{float(val):,.{decimals}f}{suffix}"


def _build_styles() -> dict[str, ParagraphStyle]:
    base = getSampleStyleSheet()
    return {
        "title": ParagraphStyle(
            "TearsheetTitle",
            parent=base["Normal"],
            fontName="Helvetica-Bold",
            fontSize=15,
            leading=18,
            textColor=colors.white,
            wordWrap="CJK",
        ),
        "subtitle": ParagraphStyle(
            "TearsheetSubtitle",
            parent=base["Normal"],
            fontName="Helvetica",
            fontSize=9,
            leading=12,
            textColor=colors.HexColor("#CBD5E1"),
            wordWrap="CJK",
        ),
        "about": ParagraphStyle(
            "AboutText",
            parent=base["Normal"],
            fontName="Helvetica",
            fontSize=8.5,
            leading=11.5,
            textColor=SLATE,
            wordWrap="CJK",
        ),
        "section": ParagraphStyle(
            "SectionHeading",
            parent=base["Normal"],
            fontName="Helvetica-Bold",
            fontSize=10.5,
            leading=13,
            textColor=NAVY,
            spaceBefore=4,
            spaceAfter=3,
        ),
        "kpi_label": ParagraphStyle(
            "KpiLabel",
            parent=base["Normal"],
            fontName="Helvetica-Bold",
            fontSize=8,
            leading=10,
            textColor=colors.HexColor("#475569"),
            alignment=TA_CENTER,
            wordWrap="CJK",
        ),
        "kpi_value": ParagraphStyle(
            "KpiValue",
            parent=base["Normal"],
            fontName="Helvetica-Bold",
            fontSize=12.5,
            leading=15,
            textColor=NAVY,
            alignment=TA_CENTER,
            wordWrap="CJK",
        ),
        "badge": ParagraphStyle(
            "BadgeText",
            parent=base["Normal"],
            fontName="Helvetica-Bold",
            fontSize=9,
            leading=12,
            alignment=TA_LEFT,
            wordWrap="CJK",
        ),
        "pro": ParagraphStyle(
            "ProBullet",
            parent=base["Normal"],
            fontName="Helvetica",
            fontSize=8,
            leading=10.5,
            textColor=colors.HexColor("#14532D"),
            wordWrap="CJK",
        ),
        "con": ParagraphStyle(
            "ConBullet",
            parent=base["Normal"],
            fontName="Helvetica",
            fontSize=8,
            leading=10.5,
            textColor=colors.HexColor("#7F1D1D"),
            wordWrap="CJK",
        ),
        "col_hdr_pro": ParagraphStyle(
            "ColHdrPro",
            parent=base["Normal"],
            fontName="Helvetica-Bold",
            fontSize=9,
            leading=11,
            textColor=GREEN_DARK,
            wordWrap="CJK",
        ),
        "col_hdr_con": ParagraphStyle(
            "ColHdrCon",
            parent=base["Normal"],
            fontName="Helvetica-Bold",
            fontSize=9,
            leading=11,
            textColor=RED_DARK,
            wordWrap="CJK",
        ),
    }


def _fig_to_image(fig: plt.Figure, width: float, height: float) -> Image:
    buf = io.BytesIO()
    fig.savefig(buf, format="png", dpi=180, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    buf.seek(0)
    return Image(buf, width=width, height=height)


def _plot_revenue_net_profit(pl_df: pd.DataFrame) -> Image:
    fig, ax = plt.subplots(figsize=(7.6, 2.7))
    if pl_df.empty or (pl_df["sales"].isna().all() and pl_df["net_profit"].isna().all()):
        ax.text(0.5, 0.5, "No P&L history available", ha="center", va="center", fontsize=11, color="#64748B")
        ax.axis("off")
    else:
        years = pl_df["year_int"].astype(str).tolist()
        x = np.arange(len(years))
        w = 0.38
        sales = pd.to_numeric(pl_df["sales"], errors="coerce").fillna(0.0).values
        pat = pd.to_numeric(pl_df["net_profit"], errors="coerce").fillna(0.0).values
        ax.bar(x - w / 2, sales, width=w, label="Revenue (₹ Cr)", color="#17365D")
        ax.bar(x + w / 2, pat, width=w, label="Net Profit (₹ Cr)", color="#2E86AB")
        ax.set_xticks(x)
        ax.set_xticklabels(years, fontsize=8)
        ax.tick_params(axis="y", labelsize=8)
        ax.set_title("10-Year Revenue vs Net Profit (₹ Crore)", fontsize=10, fontweight="bold", color="#17365D")
        ax.grid(axis="y", linestyle="--", alpha=0.35)
        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)
        ax.legend(frameon=False, fontsize=8, loc="upper left")
    fig.tight_layout()
    return _fig_to_image(fig, width=USABLE_WIDTH, height=5.8 * cm)


def _plot_roe_roce(ratios_df: pd.DataFrame, pl_df: pd.DataFrame, bs_df: pd.DataFrame) -> Image:
    fig, ax1 = plt.subplots(figsize=(7.6, 2.6))
    has_roe = not ratios_df.empty and ratios_df["return_on_equity_pct"].notna().any()

    # Compute historical ROCE from P&L + BS
    roce_df = pd.DataFrame(columns=["year_int", "roce"])
    if not pl_df.empty and not bs_df.empty:
        merged = pl_df.merge(bs_df, on="year_int", how="inner")
        if not merged.empty:
            ebit = pd.to_numeric(merged["profit_before_tax"], errors="coerce") + pd.to_numeric(
                merged["interest"], errors="coerce"
            ).fillna(0.0)
            cap_emp = (
                pd.to_numeric(merged["equity_capital"], errors="coerce")
                + pd.to_numeric(merged["reserves"], errors="coerce")
                + pd.to_numeric(merged["borrowings"], errors="coerce").fillna(0.0)
            )
            roce_vals = np.where(cap_emp > 0, (ebit / cap_emp) * 100.0, np.nan)
            roce_df = pd.DataFrame({"year_int": merged["year_int"], "roce": roce_vals})

    if not has_roe and roce_df["roce"].dropna().empty:
        ax1.text(0.5, 0.5, "ROE / ROCE trend data unavailable", ha="center", va="center", fontsize=11, color="#64748B")
        ax1.axis("off")
    else:
        base = ratios_df[["year_int", "return_on_equity_pct"]].copy() if not ratios_df.empty else pd.DataFrame(columns=["year_int", "return_on_equity_pct"])
        if not roce_df.empty:
            base = base.merge(roce_df, on="year_int", how="outer").sort_values("year_int").tail(10)
        else:
            base["roce"] = np.nan

        years = base["year_int"].astype(int).astype(str).tolist()
        x = np.arange(len(years))

        l1 = ax1.plot(x, base["return_on_equity_pct"], marker="o", linewidth=2, color="#1D4ED8", label="ROE (%)")
        ax1.set_ylabel("ROE (%)", fontsize=8.5, color="#1D4ED8")
        ax1.tick_params(axis="y", labelcolor="#1D4ED8", labelsize=8)
        ax1.set_xticks(x)
        ax1.set_xticklabels(years, fontsize=8)
        ax1.grid(axis="y", linestyle="--", alpha=0.35)
        ax1.spines["top"].set_visible(False)

        ax2 = ax1.twinx()
        l2 = ax2.plot(x, base["roce"], marker="s", linestyle="--", linewidth=2, color="#D97706", label="ROCE (%)")
        ax2.set_ylabel("ROCE (%)", fontsize=8.5, color="#D97706")
        ax2.tick_params(axis="y", labelcolor="#D97706", labelsize=8)
        ax2.spines["top"].set_visible(False)

        lines = l1 + l2
        labels = [ln.get_label() for ln in lines]
        ax1.legend(lines, labels, frameon=False, fontsize=8, loc="upper left")
        ax1.set_title("ROE & ROCE Dual-Axis Historical Trend (%)", fontsize=10, fontweight="bold", color="#17365D")

    fig.tight_layout()
    return _fig_to_image(fig, width=USABLE_WIDTH, height=5.5 * cm)


def _plot_balance_sheet_composition(bs_df: pd.DataFrame) -> Image:
    fig, ax = plt.subplots(figsize=(7.6, 2.55))
    if bs_df.empty:
        ax.text(
            0.5,
            0.5,
            "Balance Sheet composition unavailable in source dataset",
            ha="center",
            va="center",
            fontsize=10.5,
            color="#64748B",
        )
        ax.axis("off")
    else:
        years = bs_df["year_int"].astype(str).tolist()
        x = np.arange(len(years))
        equity = (
            pd.to_numeric(bs_df["equity_capital"], errors="coerce").fillna(0.0)
            + pd.to_numeric(bs_df["reserves"], errors="coerce").fillna(0.0)
        ).values
        borrowings = pd.to_numeric(bs_df["borrowings"], errors="coerce").fillna(0.0).values
        other_liab = pd.to_numeric(bs_df["other_liabilities"], errors="coerce").fillna(0.0).values

        ax.bar(x, equity, label="Total Equity", color="#17365D")
        ax.bar(x, borrowings, bottom=equity, label="Borrowings", color="#DC2626")
        ax.bar(x, other_liab, bottom=equity + borrowings, label="Other Liabilities", color="#94A3B8")
        ax.set_xticks(x)
        ax.set_xticklabels(years, fontsize=8)
        ax.tick_params(axis="y", labelsize=8)
        ax.set_title("Balance Sheet Composition (₹ Crore)", fontsize=10, fontweight="bold", color="#17365D")
        ax.grid(axis="y", linestyle="--", alpha=0.35)
        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)
        ax.legend(frameon=False, fontsize=8, loc="upper left", ncol=3)
    fig.tight_layout()
    return _fig_to_image(fig, width=USABLE_WIDTH, height=5.4 * cm)


def _plot_cashflow_waterfall(cf_df: pd.DataFrame) -> Image:
    fig, ax = plt.subplots(figsize=(7.6, 2.4))
    if cf_df.empty:
        ax.text(0.5, 0.5, "Cash Flow waterfall unavailable", ha="center", va="center", fontsize=10.5, color="#64748B")
        ax.axis("off")
    else:
        last = cf_df.iloc[-1]
        cfo = last.get("operating_activity")
        cfi = last.get("investing_activity")
        cff = last.get("financing_activity")
        ncf = last.get("net_cash_flow")
        if any(v is None or pd.isna(v) for v in [cfo, cfi, cff]):
            ax.text(
                0.5,
                0.5,
                f"Cash Flow waterfall omitted for {last.get('year', 'latest')} (conflicting or missing source data)",
                ha="center",
                va="center",
                fontsize=9.5,
                color="#64748B",
            )
            ax.axis("off")
        else:
            cfo, cfi, cff = float(cfo), float(cfi), float(cff)
            net_val = float(ncf) if (ncf is not None and not pd.isna(ncf)) else (cfo + cfi + cff)
            labels = ["CFO\n(Operating)", "CFI\n(Investing)", "CFF\n(Financing)", "Net Cash\nFlow"]
            heights = [cfo, cfi, cff, net_val]
            bottoms = [0.0, cfo, cfo + cfi, 0.0]
            bar_colors = [
                "#16A34A" if cfo >= 0 else "#DC2626",
                "#16A34A" if cfi >= 0 else "#DC2626",
                "#16A34A" if cff >= 0 else "#DC2626",
                "#17365D",
            ]
            x = np.arange(len(labels))
            ax.bar(x, heights, bottom=bottoms, color=bar_colors, width=0.52)
            ax.axhline(0, color="#475569", linewidth=0.8)
            for idx, (h, b) in enumerate(zip(heights, bottoms)):
                top_y = b + h if h >= 0 else b + h
                va = "bottom" if h >= 0 else "top"
                offset = 0.02 * max(1.0, max(abs(v) for v in heights))
                y_pos = top_y + (offset if h >= 0 else -offset)
                ax.text(idx, y_pos, f"{h:,.0f}", ha="center", va=va, fontsize=8, fontweight="bold")
            ax.set_xticks(x)
            ax.set_xticklabels(labels, fontsize=8.5)
            ax.tick_params(axis="y", labelsize=8)
            ax.set_title(f"Cash Flow Waterfall — {last.get('year', '')} (₹ Crore)", fontsize=10, fontweight="bold", color="#17365D")
            ax.grid(axis="y", linestyle="--", alpha=0.35)
            ax.spines["top"].set_visible(False)
            ax.spines["right"].set_visible(False)
            ax.margins(y=0.2)
    fig.tight_layout()
    return _fig_to_image(fig, width=USABLE_WIDTH, height=5.0 * cm)


def load_company_tearsheet_data(
    ticker: str,
    db_path: Path = DEFAULT_DB_PATH,
    pros_cons_csv: Path = DEFAULT_PROS_CONS_CSV,
    cf_intel_xlsx: Path = DEFAULT_CF_INTEL_XLSX,
) -> dict[str, Any]:
    """Load all database and intelligence inputs required to render one company's tearsheet."""
    cid = _norm_ticker(ticker)
    if not db_path.exists():
        raise FileNotFoundError(f"Database not found: {db_path}")

    with sqlite3.connect(f"file:{db_path.as_posix()}?mode=ro", uri=True) as conn:
        comp = pd.read_sql_query(
            """
            SELECT c.id AS company_id, c.company_name, c.about_company, c.roce_percentage,
                   s.broad_sector, s.sub_sector
            FROM companies c
            LEFT JOIN sectors s ON s.company_id = c.id
            WHERE c.id = ?
            """,
            conn,
            params=(cid,),
        )
        if comp.empty:
            raise ValueError(f"Company ticker not found in database: {cid}")

        pl_raw = pd.read_sql_query(
            "SELECT year, sales, net_profit, profit_before_tax, interest FROM profitandloss WHERE company_id = ?",
            conn,
            params=(cid,),
        )
        bs_raw = pd.read_sql_query(
            "SELECT year, equity_capital, reserves, borrowings, other_liabilities FROM balancesheet WHERE company_id = ?",
            conn,
            params=(cid,),
        )
        cf_raw = pd.read_sql_query(
            "SELECT year, operating_activity, investing_activity, financing_activity, net_cash_flow FROM cashflow WHERE company_id = ?",
            conn,
            params=(cid,),
        )
        ratios_raw = pd.read_sql_query(
            """
            SELECT year, return_on_equity_pct, net_profit_margin_pct, debt_to_equity,
                   revenue_cagr_5yr, free_cash_flow_cr, capital_allocation_pattern
            FROM financial_ratios
            WHERE company_id = ?
            """,
            conn,
            params=(cid,),
        )

    pl_df = _annual_dedup(pl_raw, ["sales", "net_profit", "profit_before_tax", "interest"])
    bs_df = _annual_dedup(bs_raw, ["equity_capital", "reserves", "borrowings", "other_liabilities"])
    cf_df = _annual_dedup(cf_raw, ["operating_activity", "investing_activity", "financing_activity", "net_cash_flow"])
    ratios_df = _annual_dedup(
        ratios_raw,
        ["return_on_equity_pct", "net_profit_margin_pct", "debt_to_equity", "revenue_cagr_5yr", "free_cash_flow_cr"],
    )

    # Pros & Cons (auto-generated Day 30 CSV)
    pros: list[str] = []
    cons: list[str] = []
    if pros_cons_csv.exists():
        pc_df = pd.read_csv(pros_cons_csv)
        pc_sub = pc_df.loc[pc_df["company_id"].astype(str).str.strip().str.upper() == cid].sort_values(
            "confidence_pct", ascending=False
        )
        pros = pc_sub.loc[pc_sub["type"] == "pro", "text"].head(5).tolist()
        cons = pc_sub.loc[pc_sub["type"] == "con", "text"].head(5).tolist()

    # Cash Flow Intelligence badge (Day 31 Excel)
    cap_alloc = "N/A"
    cfo_q_label = "N/A"
    capex_label = "N/A"
    if cf_intel_xlsx.exists():
        cf_intel = pd.read_excel(cf_intel_xlsx, sheet_name="Cash Flow Intelligence")
        match = cf_intel.loc[cf_intel["company_id"].astype(str).str.strip().str.upper() == cid]
        if not match.empty:
            row = match.iloc[0]
            cap_alloc = str(row.get("capital_allocation_label") or "N/A")
            cfo_q_label = str(row.get("cfo_quality_label") or "N/A")
            capex_label = str(row.get("capex_label") or "N/A")

    return {
        "company": comp.iloc[0].to_dict(),
        "pl": pl_df,
        "bs": bs_df,
        "cf": cf_df,
        "ratios": ratios_df,
        "pros": pros,
        "cons": cons,
        "capital_allocation": cap_alloc,
        "cfo_quality_label": cfo_q_label,
        "capex_label": capex_label,
    }


def _draw_page_footer(canvas, doc) -> None:
    canvas.saveState()
    canvas.setFont("Helvetica", 7.5)
    canvas.setFillColor(colors.HexColor("#64748B"))
    canvas.drawString(
        MARGIN_LR,
        0.75 * cm,
        "Nifty 100 Financial Intelligence Platform  |  Automated Company Tearsheet",
    )
    canvas.drawRightString(
        PAGE_WIDTH - MARGIN_LR,
        0.75 * cm,
        f"Page {doc.page} of 2",
    )
    canvas.restoreState()


def generate_tearsheet(
    ticker: str,
    output_dir: Path = DEFAULT_TEARSHEETS_DIR,
    db_path: Path = DEFAULT_DB_PATH,
    pros_cons_csv: Path = DEFAULT_PROS_CONS_CSV,
    cf_intel_xlsx: Path = DEFAULT_CF_INTEL_XLSX,
) -> Path:
    """Generate a 2-page PDF tearsheet for ``ticker`` and return the PDF path."""
    cid = _norm_ticker(ticker)
    data = load_company_tearsheet_data(
        ticker=cid,
        db_path=db_path,
        pros_cons_csv=pros_cons_csv,
        cf_intel_xlsx=cf_intel_xlsx,
    )
    output_dir.mkdir(parents=True, exist_ok=True)
    pdf_path = output_dir / f"{cid}_tearsheet.pdf"

    styles = _build_styles()
    comp = data["company"]
    ratios_df = data["ratios"]
    latest_r = ratios_df.iloc[-1] if not ratios_df.empty else pd.Series(dtype=object)
    latest_yr = str(latest_r.get("year") or (data["pl"].iloc[-1]["year"] if not data["pl"].empty else "N/A"))

    doc = SimpleDocTemplate(
        str(pdf_path),
        pagesize=A4,
        leftMargin=MARGIN_LR,
        rightMargin=MARGIN_LR,
        topMargin=MARGIN_TB,
        bottomMargin=MARGIN_TB,
        title=f"{cid} Company Tearsheet",
    )

    story: list[Any] = []

    # ==================== PAGE 1 ====================
    cname = _xml_safe(comp.get("company_name") or cid, max_chars=90)
    sector = _xml_safe(comp.get("broad_sector") or "N/A", max_chars=40)
    sub_sector = _xml_safe(comp.get("sub_sector") or "N/A", max_chars=40)

    header_tbl = Table(
        [
            [Paragraph(f"{cname}  ({cid})", styles["title"])],
            [Paragraph(f"Sector: {sector}  |  Sub-Sector: {sub_sector}  |  Latest FY: {latest_yr}", styles["subtitle"])],
        ],
        colWidths=[USABLE_WIDTH],
    )
    header_tbl.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), NAVY),
                ("LEFTPADDING", (0, 0), (-1, -1), 10),
                ("RIGHTPADDING", (0, 0), (-1, -1), 10),
                ("TOPPADDING", (0, 0), (0, 0), 8),
                ("BOTTOMPADDING", (0, 0), (0, 0), 2),
                ("TOPPADDING", (0, 1), (0, 1), 0),
                ("BOTTOMPADDING", (0, 1), (0, 1), 8),
            ]
        )
    )
    story.append(header_tbl)
    story.append(Spacer(1, 0.22 * cm))

    about_text = _xml_safe(comp.get("about_company") or "Business description unavailable.", max_chars=200)
    story.append(Paragraph(about_text, styles["about"]))
    story.append(Spacer(1, 0.22 * cm))

    # 6 KPI tiles in 2 rows of 3 (each cell = USABLE_WIDTH / 3)
    col_w3 = USABLE_WIDTH / 3.0
    kpis = [
        ("Return on Equity (ROE)", _fmt_num(latest_r.get("return_on_equity_pct"), "%")),
        ("Return on Capital (ROCE)", _fmt_num(comp.get("roce_percentage"), "%")),
        ("Net Profit Margin", _fmt_num(latest_r.get("net_profit_margin_pct"), "%")),
        ("Debt / Equity", _fmt_num(latest_r.get("debt_to_equity"))),
        ("Revenue CAGR (5Y)", _fmt_num(latest_r.get("revenue_cagr_5yr"), "%")),
        ("Free Cash Flow", _fmt_num(latest_r.get("free_cash_flow_cr"), " Cr", decimals=0)),
    ]

    def _kpi_cell(label: str, val: str) -> list[Any]:
        return [Paragraph(label, styles["kpi_label"]), Paragraph(val, styles["kpi_value"])]

    kpi_tbl = Table(
        [
            [_kpi_cell(*kpis[0]), _kpi_cell(*kpis[1]), _kpi_cell(*kpis[2])],
            [_kpi_cell(*kpis[3]), _kpi_cell(*kpis[4]), _kpi_cell(*kpis[5])],
        ],
        colWidths=[col_w3, col_w3, col_w3],
    )
    kpi_tbl.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), LIGHT_BG),
                ("BOX", (0, 0), (-1, -1), 0.6, BORDER_GREY),
                ("INNERGRID", (0, 0), (-1, -1), 0.6, BORDER_GREY),
                ("TOPPADDING", (0, 0), (-1, -1), 6),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
                ("LEFTPADDING", (0, 0), (-1, -1), 6),
                ("RIGHTPADDING", (0, 0), (-1, -1), 6),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ]
        )
    )
    story.append(kpi_tbl)
    story.append(Spacer(1, 0.25 * cm))

    # Charts on Page 1
    story.append(_plot_revenue_net_profit(data["pl"]))
    story.append(Spacer(1, 0.20 * cm))
    story.append(_plot_roe_roce(data["ratios"], data["pl"], data["bs"]))

    # ==================== PAGE 2 ====================
    story.append(PageBreak())

    p2_hdr = Table(
        [[Paragraph(f"{cname} ({cid}) — Balance Sheet, Cash Flow & Qualitative Insights", styles["title"])]],
        colWidths=[USABLE_WIDTH],
    )
    p2_hdr.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), NAVY),
                ("LEFTPADDING", (0, 0), (-1, -1), 10),
                ("RIGHTPADDING", (0, 0), (-1, -1), 10),
                ("TOPPADDING", (0, 0), (-1, -1), 7),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 7),
            ]
        )
    )
    story.append(p2_hdr)
    story.append(Spacer(1, 0.20 * cm))

    # Capital Allocation Badge + Cash Flow Intelligence pills
    cap_alloc = data["capital_allocation"]
    if cap_alloc in ("Shareholder Returns", "Reinvestor"):
        badge_bg, badge_fg = GREEN_BG, GREEN_DARK
    elif cap_alloc in ("Distress Signal", "Pre-Revenue", "MISSING_CASH_FLOW_DATA"):
        badge_bg, badge_fg = RED_BG, RED_DARK
    elif cap_alloc in ("Growth Funded by Debt", "Liquidating Assets"):
        badge_bg, badge_fg = AMBER_BG, AMBER_DARK
    else:
        badge_bg, badge_fg = BLUE_BG, BLUE_DARK

    badge_style = ParagraphStyle(
        "CapBadge",
        parent=styles["badge"],
        textColor=badge_fg,
    )
    badge_tbl = Table(
        [
            [
                Paragraph(f"Capital Allocation: {_xml_safe(cap_alloc, 50)}", badge_style),
                Paragraph(f"CFO Quality: {_xml_safe(data['cfo_quality_label'], 40)}", styles["about"]),
                Paragraph(f"CapEx Profile: {_xml_safe(data['capex_label'], 40)}", styles["about"]),
            ]
        ],
        colWidths=[USABLE_WIDTH * 0.42, USABLE_WIDTH * 0.29, USABLE_WIDTH * 0.29],
    )
    badge_tbl.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (0, 0), badge_bg),
                ("BACKGROUND", (1, 0), (2, 0), LIGHT_BG),
                ("BOX", (0, 0), (-1, -1), 0.6, BORDER_GREY),
                ("INNERGRID", (0, 0), (-1, -1), 0.6, BORDER_GREY),
                ("TOPPADDING", (0, 0), (-1, -1), 6),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
                ("LEFTPADDING", (0, 0), (-1, -1), 8),
                ("RIGHTPADDING", (0, 0), (-1, -1), 8),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ]
        )
    )
    story.append(badge_tbl)
    story.append(Spacer(1, 0.22 * cm))

    # Page 2 Charts
    story.append(_plot_balance_sheet_composition(data["bs"]))
    story.append(Spacer(1, 0.20 * cm))
    story.append(_plot_cashflow_waterfall(data["cf"]))
    story.append(Spacer(1, 0.22 * cm))

    # Pros & Cons 2-column WORDWRAP table
    pros_items = data["pros"] or ["No automated strengths triggered above confidence threshold."]
    cons_items = data["cons"] or ["No automated risks triggered above confidence threshold."]

    pros_flow = [Paragraph("Strengths (Pros)", styles["col_hdr_pro"]), Spacer(1, 3)]
    for item in pros_items:
        pros_flow.append(Paragraph(f"• {_xml_safe(item, MAX_CELL_CHARS)}", styles["pro"]))
        pros_flow.append(Spacer(1, 2.5))

    cons_flow = [Paragraph("Risks & Watchpoints (Cons)", styles["col_hdr_con"]), Spacer(1, 3)]
    for item in cons_items:
        cons_flow.append(Paragraph(f"• {_xml_safe(item, MAX_CELL_CHARS)}", styles["con"]))
        cons_flow.append(Spacer(1, 2.5))

    pc_tbl = Table(
        [[pros_flow, cons_flow]],
        colWidths=[USABLE_WIDTH / 2.0, USABLE_WIDTH / 2.0],
    )
    pc_tbl.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (0, 0), GREEN_BG),
                ("BACKGROUND", (1, 0), (1, 0), RED_BG),
                ("BOX", (0, 0), (-1, -1), 0.6, BORDER_GREY),
                ("INNERGRID", (0, 0), (-1, -1), 0.6, BORDER_GREY),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("TOPPADDING", (0, 0), (-1, -1), 7),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 7),
                ("LEFTPADDING", (0, 0), (-1, -1), 8),
                ("RIGHTPADDING", (0, 0), (-1, -1), 8),
            ]
        )
    )
    story.append(pc_tbl)

    doc.build(story, onFirstPage=_draw_page_footer, onLaterPages=_draw_page_footer)
    logger.info("Generated %s (%.1f KB)", pdf_path, pdf_path.stat().st_size / 1024.0)
    return pdf_path


def generate_all_tearsheets(
    output_dir: Path = DEFAULT_TEARSHEETS_DIR,
    db_path: Path = DEFAULT_DB_PATH,
    pros_cons_csv: Path = DEFAULT_PROS_CONS_CSV,
    cf_intel_xlsx: Path = DEFAULT_CF_INTEL_XLSX,
    skipped_csv: Path = PROJECT_ROOT / "output" / "skipped_tearsheets.csv",
    min_years: int = 3,
) -> tuple[list[Path], pd.DataFrame]:
    """Batch-generate 2-page PDF tearsheets for all companies with >= ``min_years`` P&L history."""
    if not db_path.exists():
        raise FileNotFoundError(f"Database not found: {db_path}")

    with sqlite3.connect(f"file:{db_path.as_posix()}?mode=ro", uri=True) as conn:
        companies = pd.read_sql_query("SELECT id AS company_id FROM companies ORDER BY id", conn)
        pl_counts = pd.read_sql_query(
            """
            SELECT company_id, COUNT(DISTINCT substr(year, -4)) AS pl_years
            FROM profitandloss
            GROUP BY company_id
            """,
            conn,
        )

    companies["company_id"] = companies["company_id"].map(_norm_ticker)
    pl_counts["company_id"] = pl_counts["company_id"].map(_norm_ticker)
    year_map = dict(zip(pl_counts["company_id"], pl_counts["pl_years"]))

    generated: list[Path] = []
    skipped_rows: list[dict[str, Any]] = []

    for cid in companies["company_id"].tolist():
        n_years = int(year_map.get(cid, 0))
        if n_years < min_years:
            skipped_rows.append(
                {
                    "company_id": cid,
                    "pl_years": n_years,
                    "reason": f"Fewer than {min_years} years of P&L data ({n_years})",
                }
            )
            logger.warning("Skipping %s: only %d years of data", cid, n_years)
            continue
        pdf_path = generate_tearsheet(
            ticker=cid,
            output_dir=output_dir,
            db_path=db_path,
            pros_cons_csv=pros_cons_csv,
            cf_intel_xlsx=cf_intel_xlsx,
        )
        generated.append(pdf_path)

    skipped_df = pd.DataFrame(skipped_rows, columns=["company_id", "pl_years", "reason"])
    skipped_csv.parent.mkdir(parents=True, exist_ok=True)
    skipped_df.to_csv(skipped_csv, index=False, encoding="utf-8-sig")
    logger.info(
        "Batch tearsheets complete: %d generated, %d skipped (log: %s)",
        len(generated),
        len(skipped_df),
        skipped_csv,
    )
    return generated, skipped_df


def main() -> None:
    """CLI entrypoint: batch-generate all 92 company tearsheet PDFs."""
    logging.basicConfig(level=logging.INFO, format="%(levelname)s | %(message)s")
    generate_all_tearsheets()


if __name__ == "__main__":
    main()

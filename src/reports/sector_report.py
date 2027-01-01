"""Sector PDF Report Generator using ReportLab & Matplotlib (Sprint 5 — Day 34).

Generates one PDF per broad sector saved to:
    ``reports/sector/<SECTOR>_report.pdf``

Each sector PDF includes:
    - Navy sector header with company count & Nifty 100 index weight
    - Sector median KPI summary table (ROE, ROCE, NPM, D/E, Rev CAGR 5Y, FCF, P/E, P/B)
    - Sector ROE & P/E comparison bar chart
    - Complete table of all companies in the sector with 8 key metrics (WORDWRAP safe)
"""

from __future__ import annotations

import io
import logging
import re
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
from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_RIGHT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.platypus import Image, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

logger = logging.getLogger(__name__)

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_DB_PATH = PROJECT_ROOT / "db" / "nifty100.db"
DEFAULT_SECTOR_DIR = PROJECT_ROOT / "reports" / "sector"

PAGE_WIDTH, PAGE_HEIGHT = A4
MARGIN_LR = 2.2 * cm
MARGIN_TB = 1.5 * cm
USABLE_WIDTH = PAGE_WIDTH - 2 * MARGIN_LR  # 16.6 cm

NAVY = colors.HexColor("#17365D")
SLATE = colors.HexColor("#334155")
LIGHT_BG = colors.HexColor("#F1F5F9")
BORDER_GREY = colors.HexColor("#CBD5E1")
GREEN_BG = colors.HexColor("#DCFCE7")
RED_BG = colors.HexColor("#FEE2E2")


def _safe_filename(sector_name: str) -> str:
    slug = re.sub(r"[^A-Za-z0-9]+", "_", sector_name.strip()).strip("_")
    return f"{slug}_report.pdf"


def _xml_safe(val: Any, max_chars: int = 45) -> str:
    if val is None or pd.isna(val):
        return ""
    text = " ".join(str(val).split())
    if len(text) > max_chars:
        text = text[: max_chars - 3].rstrip() + "..."
    return escape(text)


def _fmt(val: Any, suffix: str = "", decimals: int = 1) -> str:
    if val is None or pd.isna(val):
        return "N/A"
    return f"{float(val):,.{decimals}f}{suffix}"


def _single_unambiguous(series: pd.Series) -> float | None:
    clean = pd.to_numeric(series, errors="coerce").replace([np.inf, -np.inf], np.nan).dropna()
    uniq = clean.drop_duplicates()
    if len(uniq) == 1:
        return float(uniq.iloc[0])
    return None


def load_sector_snapshot(db_path: Path = DEFAULT_DB_PATH) -> pd.DataFrame:
    """Load latest-year 8-metric snapshot for all 92 companies grouped by broad_sector."""
    if not db_path.exists():
        raise FileNotFoundError(f"Database not found: {db_path}")

    with sqlite3.connect(f"file:{db_path.as_posix()}?mode=ro", uri=True) as conn:
        companies = pd.read_sql_query(
            """
            SELECT c.id AS company_id, c.company_name, c.roce_percentage,
                   s.broad_sector, s.sub_sector, s.index_weight_pct
            FROM companies c
            LEFT JOIN sectors s ON s.company_id = c.id
            """,
            conn,
        )
        ratios_raw = pd.read_sql_query(
            """
            SELECT company_id, year, return_on_equity_pct, net_profit_margin_pct,
                   debt_to_equity, revenue_cagr_5yr, free_cash_flow_cr
            FROM financial_ratios
            """,
            conn,
        )
        mc_raw = pd.read_sql_query(
            "SELECT company_id, year, pe_ratio, pb_ratio FROM market_cap",
            conn,
        )

    companies["company_id"] = companies["company_id"].astype(str).str.strip().str.upper()
    companies["company_name"] = (
        companies["company_name"].fillna("").astype(str).str.replace(r"\s+", " ", regex=True).str.strip()
    )
    companies["broad_sector"] = companies["broad_sector"].fillna("Unclassified").astype(str).str.strip()

    ratios_raw["company_id"] = ratios_raw["company_id"].astype(str).str.strip().str.upper()
    ratios_raw["year_int"] = pd.to_numeric(ratios_raw["year"].astype(str).str[-4:], errors="coerce")
    ratios_raw = ratios_raw.dropna(subset=["year_int"])
    ratios_raw["_is_mar"] = ratios_raw["year"].astype(str).str.strip().str.startswith("Mar ")

    ratio_rows: list[dict[str, Any]] = []
    for cid, grp in ratios_raw.groupby("company_id"):
        max_yr = int(grp["year_int"].max())
        yr_grp = grp.loc[grp["year_int"] == max_yr]
        march = yr_grp.loc[yr_grp["_is_mar"]]
        chosen = march if not march.empty else yr_grp
        ratio_rows.append(
            {
                "company_id": cid,
                "latest_year": max_yr,
                "return_on_equity_pct": _single_unambiguous(chosen["return_on_equity_pct"]),
                "net_profit_margin_pct": _single_unambiguous(chosen["net_profit_margin_pct"]),
                "debt_to_equity": _single_unambiguous(chosen["debt_to_equity"]),
                "revenue_cagr_5yr": _single_unambiguous(chosen["revenue_cagr_5yr"]),
                "free_cash_flow_cr": _single_unambiguous(chosen["free_cash_flow_cr"]),
            }
        )
    latest_ratios = pd.DataFrame(ratio_rows)

    mc_raw["company_id"] = mc_raw["company_id"].astype(str).str.strip().str.upper()
    mc_raw["year_int"] = pd.to_numeric(mc_raw["year"].astype(str).str[-4:], errors="coerce")
    latest_mc = (
        mc_raw.sort_values(["company_id", "year_int"])
        .drop_duplicates("company_id", keep="last")[["company_id", "pe_ratio", "pb_ratio"]]
    )

    merged = (
        companies.merge(latest_ratios, on="company_id", how="left")
        .merge(latest_mc, on="company_id", how="left")
        .sort_values(["broad_sector", "company_id"])
        .reset_index(drop=True)
    )
    return merged


def _plot_sector_roe(sector_df: pd.DataFrame, sector_name: str) -> Image:
    plot_df = sector_df.dropna(subset=["return_on_equity_pct"]).sort_values("return_on_equity_pct", ascending=True)
    fig, ax = plt.subplots(figsize=(7.6, max(2.2, min(4.2, 0.25 * len(plot_df) + 1.0))))
    if plot_df.empty:
        ax.text(0.5, 0.5, "ROE data unavailable for sector", ha="center", va="center", fontsize=10, color="#64748B")
        ax.axis("off")
    else:
        colors_bar = ["#16A34A" if v >= 15 else ("#DC2626" if v < 0 else "#17365D") for v in plot_df["return_on_equity_pct"]]
        ax.barh(plot_df["company_id"], plot_df["return_on_equity_pct"], color=colors_bar)
        ax.set_xlabel("ROE (%)", fontsize=8.5)
        ax.set_title(f"{sector_name} — Return on Equity (%) by Company", fontsize=10, fontweight="bold", color="#17365D")
        ax.tick_params(axis="both", labelsize=7.5)
        ax.grid(axis="x", linestyle="--", alpha=0.35)
        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)
    fig.tight_layout()
    buf = io.BytesIO()
    fig.savefig(buf, format="png", dpi=170, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    buf.seek(0)
    h = min(8.2 * cm, max(4.2 * cm, 0.42 * cm * max(1, len(plot_df))))
    return Image(buf, width=USABLE_WIDTH, height=h)


def _draw_footer(canvas, doc) -> None:
    canvas.saveState()
    canvas.setFont("Helvetica", 7.5)
    canvas.setFillColor(colors.HexColor("#64748B"))
    canvas.drawString(MARGIN_LR, 0.8 * cm, "Nifty 100 Financial Intelligence Platform  |  Sector Report (P/E & P/B SIMULATED)")
    canvas.drawRightString(PAGE_WIDTH - MARGIN_LR, 0.8 * cm, f"Page {doc.page}")
    canvas.restoreState()


def generate_sector_report(
    sector_name: str,
    snapshot_df: pd.DataFrame,
    output_dir: Path = DEFAULT_SECTOR_DIR,
) -> Path:
    """Generate a formatted PDF report for one broad sector."""
    sec_df = snapshot_df.loc[snapshot_df["broad_sector"] == sector_name].sort_values("company_id").reset_index(drop=True)
    if sec_df.empty:
        raise ValueError(f"No companies found for sector: {sector_name}")

    output_dir.mkdir(parents=True, exist_ok=True)
    pdf_path = output_dir / _safe_filename(sector_name)

    base = getSampleStyleSheet()
    s_title = ParagraphStyle("STitle", parent=base["Normal"], fontName="Helvetica-Bold", fontSize=15, leading=18, textColor=colors.white, wordWrap="CJK")
    s_sub = ParagraphStyle("SSub", parent=base["Normal"], fontName="Helvetica", fontSize=9, leading=12, textColor=colors.HexColor("#CBD5E1"), wordWrap="CJK")
    s_sec = ParagraphStyle("SSec", parent=base["Normal"], fontName="Helvetica-Bold", fontSize=10.5, leading=13, textColor=NAVY, spaceBefore=6, spaceAfter=4)
    s_hdr = ParagraphStyle("SHdr", parent=base["Normal"], fontName="Helvetica-Bold", fontSize=7.5, leading=9.5, textColor=colors.white, alignment=TA_CENTER, wordWrap="CJK")
    s_cell = ParagraphStyle("SCell", parent=base["Normal"], fontName="Helvetica", fontSize=7.5, leading=9.5, textColor=SLATE, alignment=TA_LEFT, wordWrap="CJK")
    s_num = ParagraphStyle("SNum", parent=base["Normal"], fontName="Helvetica", fontSize=7.5, leading=9.5, textColor=SLATE, alignment=TA_RIGHT, wordWrap="CJK")
    s_kpi_lbl = ParagraphStyle("SKpiL", parent=base["Normal"], fontName="Helvetica-Bold", fontSize=7.5, leading=9.5, textColor=colors.HexColor("#475569"), alignment=TA_CENTER, wordWrap="CJK")
    s_kpi_val = ParagraphStyle("SKpiV", parent=base["Normal"], fontName="Helvetica-Bold", fontSize=11.5, leading=14, textColor=NAVY, alignment=TA_CENTER, wordWrap="CJK")

    doc = SimpleDocTemplate(
        str(pdf_path),
        pagesize=A4,
        leftMargin=MARGIN_LR,
        rightMargin=MARGIN_LR,
        topMargin=MARGIN_TB,
        bottomMargin=MARGIN_TB,
        title=f"{sector_name} Sector Report",
    )

    total_wt = pd.to_numeric(sec_df["index_weight_pct"], errors="coerce").sum()
    header_tbl = Table(
        [
            [Paragraph(f"Sector Report: {_xml_safe(sector_name, 60)}", s_title)],
            [Paragraph(f"Companies: {len(sec_df)}  |  Combined Nifty 100 Weight: {total_wt:.2f}%  |  Latest Annual Snapshot", s_sub)],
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
                ("BOTTOMPADDING", (0, 1), (0, 1), 8),
            ]
        )
    )

    # Median KPIs grid (2 rows x 4 cols = 16.6 cm)
    w4 = USABLE_WIDTH / 4.0
    meds = [
        ("Median ROE", _fmt(sec_df["return_on_equity_pct"].median(), "%")),
        ("Median ROCE", _fmt(sec_df["roce_percentage"].median(), "%")),
        ("Median NPM", _fmt(sec_df["net_profit_margin_pct"].median(), "%")),
        ("Median D/E", _fmt(sec_df["debt_to_equity"].median(), "", decimals=2)),
        ("Median Rev CAGR 5Y", _fmt(sec_df["revenue_cagr_5yr"].median(), "%")),
        ("Median FCF", _fmt(sec_df["free_cash_flow_cr"].median(), " Cr", decimals=0)),
        ("Median P/E (SIM)", _fmt(sec_df["pe_ratio"].median(), "x")),
        ("Median P/B (SIM)", _fmt(sec_df["pb_ratio"].median(), "x")),
    ]
    med_tbl = Table(
        [
            [[Paragraph(l, s_kpi_lbl), Paragraph(v, s_kpi_val)] for l, v in meds[:4]],
            [[Paragraph(l, s_kpi_lbl), Paragraph(v, s_kpi_val)] for l, v in meds[4:]],
        ],
        colWidths=[w4, w4, w4, w4],
    )
    med_tbl.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), LIGHT_BG),
                ("BOX", (0, 0), (-1, -1), 0.6, BORDER_GREY),
                ("INNERGRID", (0, 0), (-1, -1), 0.6, BORDER_GREY),
                ("TOPPADDING", (0, 0), (-1, -1), 5),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
            ]
        )
    )

    # 8-metric company table (exact UW = 16.6 cm)
    col_widths = [
        2.0 * cm,  # Ticker
        3.2 * cm,  # Company
        1.4 * cm,  # ROE
        1.4 * cm,  # ROCE
        1.4 * cm,  # NPM
        1.3 * cm,  # D/E
        1.7 * cm,  # Rev CAGR 5Y
        1.8 * cm,  # FCF
        1.2 * cm,  # P/E
        1.2 * cm,  # P/B
    ]  # sum = 16.6 cm

    table_rows: list[list[Any]] = [
        [
            Paragraph("Ticker", s_hdr),
            Paragraph("Company", s_hdr),
            Paragraph("ROE%", s_hdr),
            Paragraph("ROCE%", s_hdr),
            Paragraph("NPM%", s_hdr),
            Paragraph("D/E", s_hdr),
            Paragraph("Rev5Y%", s_hdr),
            Paragraph("FCF(Cr)", s_hdr),
            Paragraph("P/E", s_hdr),
            Paragraph("P/B", s_hdr),
        ]
    ]

    for rec in sec_df.itertuples(index=False):
        table_rows.append(
            [
                Paragraph(_xml_safe(rec.company_id, 14), s_cell),
                Paragraph(_xml_safe(rec.company_name, 30), s_cell),
                Paragraph(_fmt(rec.return_on_equity_pct), s_num),
                Paragraph(_fmt(rec.roce_percentage), s_num),
                Paragraph(_fmt(rec.net_profit_margin_pct), s_num),
                Paragraph(_fmt(rec.debt_to_equity, decimals=2), s_num),
                Paragraph(_fmt(rec.revenue_cagr_5yr), s_num),
                Paragraph(_fmt(rec.free_cash_flow_cr, decimals=0), s_num),
                Paragraph(_fmt(rec.pe_ratio), s_num),
                Paragraph(_fmt(rec.pb_ratio), s_num),
            ]
        )

    comp_tbl = Table(table_rows, colWidths=col_widths, repeatRows=1)
    tbl_styles = [
        ("BACKGROUND", (0, 0), (-1, 0), NAVY),
        ("BOX", (0, 0), (-1, -1), 0.6, BORDER_GREY),
        ("INNERGRID", (0, 0), (-1, -1), 0.4, BORDER_GREY),
        ("TOPPADDING", (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
        ("LEFTPADDING", (0, 0), (-1, -1), 3),
        ("RIGHTPADDING", (0, 0), (-1, -1), 3),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
    ]
    for r_i in range(1, len(table_rows)):
        if r_i % 2 == 0:
            tbl_styles.append(("BACKGROUND", (0, r_i), (-1, r_i), LIGHT_BG))
    comp_tbl.setStyle(TableStyle(tbl_styles))

    story = [
        header_tbl,
        Spacer(1, 0.25 * cm),
        Paragraph("Sector Median KPI Summary", s_sec),
        med_tbl,
        Spacer(1, 0.25 * cm),
        _plot_sector_roe(sec_df, sector_name),
        Spacer(1, 0.25 * cm),
        Paragraph("Constituent Companies — 8-Metric Comparison (P/E & P/B SIMULATED)", s_sec),
        comp_tbl,
    ]

    doc.build(story, onFirstPage=_draw_footer, onLaterPages=_draw_footer)
    logger.info("Generated %s (%.1f KB)", pdf_path, pdf_path.stat().st_size / 1024.0)
    return pdf_path


def generate_all_sector_reports(
    output_dir: Path = DEFAULT_SECTOR_DIR,
    db_path: Path = DEFAULT_DB_PATH,
) -> list[Path]:
    """Batch-generate PDF reports for every broad sector in SQLite."""
    snapshot_df = load_sector_snapshot(db_path=db_path)
    sectors = sorted(snapshot_df["broad_sector"].dropna().unique().tolist())
    paths: list[Path] = []
    for sector in sectors:
        paths.append(generate_sector_report(sector, snapshot_df, output_dir=output_dir))
    logger.info("Generated %d sector PDF reports in %s", len(paths), output_dir)
    return paths


def main() -> None:
    """CLI entrypoint for batch sector PDF generation."""
    logging.basicConfig(level=logging.INFO, format="%(levelname)s | %(message)s")
    generate_all_sector_reports()


if __name__ == "__main__":
    main()

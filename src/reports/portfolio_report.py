"""Portfolio Summary PDF Generator using ReportLab (Sprint 5 — Day 35).

Generates a single 92-page PDF document (one page per company, in alphabetical
order by NSE ticker) saved to:
    ``reports/portfolio/portfolio_summary.pdf``

Each company page displays:
    - Navy header bar with company name, ticker, sector, sub-sector, latest year
    - Top 6 KPIs with trend arrows (↑ improved, ↓ declined, → flat within ±2%)
    - 3-year KPI history comparison table
    - Capital Allocation & Cash Flow Quality summary
    - Top strength (Pro) and top risk (Con) from ``pros_cons_generated.csv``
"""

from __future__ import annotations

import logging
import sqlite3
from pathlib import Path
from typing import Any
from xml.sax.saxutils import escape

import numpy as np
import pandas as pd
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_RIGHT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (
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
DEFAULT_PORTFOLIO_PDF = PROJECT_ROOT / "reports" / "portfolio" / "portfolio_summary.pdf"

PAGE_WIDTH, PAGE_HEIGHT = A4
MARGIN_LR = 2.2 * cm
MARGIN_TB = 1.6 * cm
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


def _register_unicode_fonts() -> tuple[str, str]:
    """Register Arial TTF for crisp ↑ ↓ → glyphs; fall back to Helvetica."""
    arial = Path(r"C:\Windows\Fonts\arial.ttf")
    arial_bold = Path(r"C:\Windows\Fonts\arialbd.ttf")
    if arial.exists() and arial_bold.exists():
        try:
            if "PortfolioSans" not in pdfmetrics.getRegisteredFontNames():
                pdfmetrics.registerFont(TTFont("PortfolioSans", str(arial)))
            if "PortfolioSans-Bold" not in pdfmetrics.getRegisteredFontNames():
                pdfmetrics.registerFont(TTFont("PortfolioSans-Bold", str(arial_bold)))
            return "PortfolioSans", "PortfolioSans-Bold"
        except Exception:
            pass
    return "Helvetica", "Helvetica-Bold"


def _xml_safe(val: Any, max_chars: int = 200) -> str:
    if val is None or pd.isna(val):
        return ""
    text = " ".join(str(val).split())
    if len(text) > max_chars:
        text = text[: max_chars - 3].rstrip() + "..."
    return escape(text)


def _fmt(val: Any, suffix: str = "", decimals: int = 2) -> str:
    if val is None or pd.isna(val):
        return "N/A"
    return f"{float(val):,.{decimals}f}{suffix}"


def _single_unambiguous(series: pd.Series) -> float | None:
    clean = pd.to_numeric(series, errors="coerce").replace([np.inf, -np.inf], np.nan).dropna()
    uniq = clean.drop_duplicates()
    if len(uniq) == 1:
        return float(uniq.iloc[0])
    return None


def compute_trend_arrow(
    prev_val: float | None,
    curr_val: float | None,
    lower_is_better: bool = False,
    flat_threshold_pct: float = 2.0,
) -> tuple[str, str, colors.Color]:
    """Return ``(arrow_symbol, label, color)`` comparing latest vs prior value."""
    if prev_val is None or curr_val is None or pd.isna(prev_val) or pd.isna(curr_val):
        return "—", "N/A", SLATE

    prev_f = float(prev_val)
    curr_f = float(curr_val)
    if prev_f == 0:
        if curr_f == 0:
            return "→", "Flat", AMBER_DARK
        improved = (curr_f < 0) if lower_is_better else (curr_f > 0)
        return ("↑", "Improved", GREEN_DARK) if improved else ("↓", "Declined", RED_DARK)

    rel_pct = ((curr_f - prev_f) / abs(prev_f)) * 100.0
    if abs(rel_pct) <= flat_threshold_pct:
        return "→", f"Flat ({rel_pct:+.1f}%)", AMBER_DARK

    improved = (rel_pct < 0) if lower_is_better else (rel_pct > 0)
    if improved:
        return "↑", f"Improved ({rel_pct:+.1f}%)", GREEN_DARK
    return "↓", f"Declined ({rel_pct:+.1f}%)", RED_DARK


def _load_portfolio_data(
    db_path: Path = DEFAULT_DB_PATH,
    pros_cons_csv: Path = DEFAULT_PROS_CONS_CSV,
    cf_intel_xlsx: Path = DEFAULT_CF_INTEL_XLSX,
) -> dict[str, Any]:
    if not db_path.exists():
        raise FileNotFoundError(f"Database not found: {db_path}")

    with sqlite3.connect(f"file:{db_path.as_posix()}?mode=ro", uri=True) as conn:
        companies = pd.read_sql_query(
            """
            SELECT c.id AS company_id, c.company_name, c.roce_percentage,
                   s.broad_sector, s.sub_sector
            FROM companies c
            LEFT JOIN sectors s ON s.company_id = c.id
            ORDER BY c.id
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

    companies["company_id"] = companies["company_id"].astype(str).str.strip().str.upper()
    companies["company_name"] = (
        companies["company_name"].fillna("").astype(str).str.replace(r"\s+", " ", regex=True).str.strip()
    )

    ratios_raw["company_id"] = ratios_raw["company_id"].astype(str).str.strip().str.upper()
    ratios_raw["year_int"] = pd.to_numeric(ratios_raw["year"].astype(str).str[-4:], errors="coerce")
    ratios_raw = ratios_raw.dropna(subset=["year_int"])
    ratios_raw["_is_mar"] = ratios_raw["year"].astype(str).str.strip().str.startswith("Mar ")

    num_cols = [
        "return_on_equity_pct",
        "net_profit_margin_pct",
        "debt_to_equity",
        "revenue_cagr_5yr",
        "free_cash_flow_cr",
    ]
    dedup_rows: list[dict[str, Any]] = []
    for (cid, yr), grp in ratios_raw.groupby(["company_id", "year_int"], sort=True):
        march = grp.loc[grp["_is_mar"]]
        chosen = march if not march.empty else grp
        row: dict[str, Any] = {
            "company_id": cid,
            "year_int": int(yr),
            "year": str(chosen.iloc[-1]["year"]).strip(),
        }
        for col in num_cols:
            row[col] = _single_unambiguous(chosen[col])
        dedup_rows.append(row)
    ratios = pd.DataFrame(dedup_rows).sort_values(["company_id", "year_int"]).reset_index(drop=True)

    pc_df = pd.read_csv(pros_cons_csv) if pros_cons_csv.exists() else pd.DataFrame()
    cf_df = (
        pd.read_excel(cf_intel_xlsx, sheet_name="Cash Flow Intelligence")
        if cf_intel_xlsx.exists()
        else pd.DataFrame()
    )

    return {
        "companies": companies.sort_values("company_id").reset_index(drop=True),
        "ratios": ratios,
        "pros_cons": pc_df,
        "cf_intel": cf_df,
    }


def _draw_footer(canvas, doc) -> None:
    canvas.saveState()
    canvas.setFont("Helvetica", 7.5)
    canvas.setFillColor(colors.HexColor("#64748B"))
    canvas.drawString(MARGIN_LR, 0.8 * cm, "Nifty 100 Financial Intelligence Platform  |  Portfolio Summary (Alphabetical by Ticker)")
    canvas.drawRightString(PAGE_WIDTH - MARGIN_LR, 0.8 * cm, f"Page {doc.page} of 92")
    canvas.restoreState()


def generate_portfolio_summary(
    output_pdf: Path = DEFAULT_PORTFOLIO_PDF,
    db_path: Path = DEFAULT_DB_PATH,
    pros_cons_csv: Path = DEFAULT_PROS_CONS_CSV,
    cf_intel_xlsx: Path = DEFAULT_CF_INTEL_XLSX,
) -> Path:
    """Generate the 92-page alphabetical Portfolio Summary PDF."""
    font_reg, font_bold = _register_unicode_fonts()
    data = _load_portfolio_data(
        db_path=db_path,
        pros_cons_csv=pros_cons_csv,
        cf_intel_xlsx=cf_intel_xlsx,
    )
    companies = data["companies"]
    ratios = data["ratios"]
    pc_df = data["pros_cons"]
    cf_df = data["cf_intel"]

    output_pdf.parent.mkdir(parents=True, exist_ok=True)

    base = getSampleStyleSheet()
    s_title = ParagraphStyle("PTitle", parent=base["Normal"], fontName=font_bold, fontSize=15, leading=18, textColor=colors.white, wordWrap="CJK")
    s_sub = ParagraphStyle("PSub", parent=base["Normal"], fontName=font_reg, fontSize=9, leading=12, textColor=colors.HexColor("#CBD5E1"), wordWrap="CJK")
    s_sec = ParagraphStyle("PSec", parent=base["Normal"], fontName=font_bold, fontSize=10.5, leading=13, textColor=NAVY, spaceBefore=6, spaceAfter=4)
    s_body = ParagraphStyle("PBody", parent=base["Normal"], fontName=font_reg, fontSize=8.5, leading=11.5, textColor=SLATE, wordWrap="CJK")
    s_hdr = ParagraphStyle("PHdr", parent=base["Normal"], fontName=font_bold, fontSize=8, leading=10, textColor=colors.white, alignment=TA_CENTER, wordWrap="CJK")
    s_cell_l = ParagraphStyle("PCellL", parent=base["Normal"], fontName=font_bold, fontSize=8.5, leading=11, textColor=NAVY, alignment=TA_LEFT, wordWrap="CJK")
    s_cell_r = ParagraphStyle("PCellR", parent=base["Normal"], fontName=font_reg, fontSize=8.5, leading=11, textColor=SLATE, alignment=TA_RIGHT, wordWrap="CJK")
    s_pro = ParagraphStyle("PPro", parent=base["Normal"], fontName=font_reg, fontSize=8.5, leading=11.5, textColor=GREEN_DARK, wordWrap="CJK")
    s_con = ParagraphStyle("PCon", parent=base["Normal"], fontName=font_reg, fontSize=8.5, leading=11.5, textColor=RED_DARK, wordWrap="CJK")

    doc = SimpleDocTemplate(
        str(output_pdf),
        pagesize=A4,
        leftMargin=MARGIN_LR,
        rightMargin=MARGIN_LR,
        topMargin=MARGIN_TB,
        bottomMargin=MARGIN_TB,
        title="Nifty 100 Portfolio Summary",
    )

    story: list[Any] = []
    total_cos = len(companies)

    for idx, comp in enumerate(companies.itertuples(index=False)):
        cid = comp.company_id
        cname = _xml_safe(comp.company_name or cid, 85)
        sector = _xml_safe(comp.broad_sector or "N/A", 40)
        sub_sector = _xml_safe(comp.sub_sector or "N/A", 40)

        c_ratios = ratios.loc[ratios["company_id"] == cid].sort_values("year_int").reset_index(drop=True)
        latest = c_ratios.iloc[-1] if not c_ratios.empty else pd.Series(dtype=object)
        prev = c_ratios.iloc[-2] if len(c_ratios) >= 2 else pd.Series(dtype=object)
        latest_yr = str(latest.get("year") or "N/A")

        # 1. Navy Header Bar
        hdr_tbl = Table(
            [
                [Paragraph(f"{idx + 1}. {cname}  ({cid})", s_title)],
                [Paragraph(f"Sector: {sector}  |  Sub-Sector: {sub_sector}  |  Latest FY: {latest_yr}", s_sub)],
            ],
            colWidths=[USABLE_WIDTH],
        )
        hdr_tbl.setStyle(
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
        story.append(hdr_tbl)
        story.append(Spacer(1, 0.35 * cm))

        # 2. Top 6 KPIs with Trend Arrows (latest vs prior year; ±2% = flat)
        story.append(Paragraph("Top 6 Financial KPIs & Trend Direction (Latest vs Prior Year)", s_sec))
        kpi_specs = [
            ("Return on Equity (ROE)", "return_on_equity_pct", "%", 2, False),
            ("Return on Capital (ROCE)", None, "%", 2, False),  # master snapshot
            ("Net Profit Margin", "net_profit_margin_pct", "%", 2, False),
            ("Debt / Equity", "debt_to_equity", "", 2, True),
            ("Revenue CAGR (5Y)", "revenue_cagr_5yr", "%", 2, False),
            ("Free Cash Flow (₹ Cr)", "free_cash_flow_cr", " Cr", 1, False),
        ]

        kpi_rows: list[list[Any]] = [
            [
                Paragraph("KPI Metric", s_hdr),
                Paragraph("Prior Year", s_hdr),
                Paragraph("Latest Value", s_hdr),
                Paragraph("Trend", s_hdr),
            ]
        ]

        for label, col, suffix, dec, lower_better in kpi_specs:
            if col is None:
                curr_v = comp.roce_percentage
                prev_v = None
            else:
                curr_v = latest.get(col)
                prev_v = prev.get(col) if not prev.empty else None

            arrow, trend_text, trend_color = compute_trend_arrow(
                prev_v, curr_v, lower_is_better=lower_better
            )
            s_trend = ParagraphStyle(
                f"Trend_{idx}_{label}",
                parent=base["Normal"],
                fontName=font_bold,
                fontSize=8.5,
                leading=11,
                textColor=trend_color,
                alignment=TA_CENTER,
                wordWrap="CJK",
            )
            kpi_rows.append(
                [
                    Paragraph(label, s_cell_l),
                    Paragraph(_fmt(prev_v, suffix, dec), s_cell_r),
                    Paragraph(_fmt(curr_v, suffix, dec), s_cell_r),
                    Paragraph(f"{arrow}  {trend_text}", s_trend),
                ]
            )

        kpi_tbl = Table(
            kpi_rows,
            colWidths=[USABLE_WIDTH * 0.36, USABLE_WIDTH * 0.20, USABLE_WIDTH * 0.20, USABLE_WIDTH * 0.24],
        )
        kpi_styles = [
            ("BACKGROUND", (0, 0), (-1, 0), NAVY),
            ("BOX", (0, 0), (-1, -1), 0.6, BORDER_GREY),
            ("INNERGRID", (0, 0), (-1, -1), 0.5, BORDER_GREY),
            ("TOPPADDING", (0, 0), (-1, -1), 6),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
            ("LEFTPADDING", (0, 0), (-1, -1), 6),
            ("RIGHTPADDING", (0, 0), (-1, -1), 6),
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ]
        for r_i in range(1, len(kpi_rows)):
            if r_i % 2 == 0:
                kpi_styles.append(("BACKGROUND", (0, r_i), (-1, r_i), LIGHT_BG))
        kpi_tbl.setStyle(TableStyle(kpi_styles))
        story.append(kpi_tbl)
        story.append(Spacer(1, 0.20 * cm))
        story.append(
            Paragraph(
                "Trend legend: ↑ Improved (> +2% favorable)  |  ↓ Declined (> 2% unfavorable)  |  → Flat (within ±2%)",
                s_body,
            )
        )
        story.append(Spacer(1, 0.35 * cm))

        # 3. 3-Year Historical Snapshot
        story.append(Paragraph("3-Year Financial Trajectory", s_sec))
        tail3 = c_ratios.tail(3)
        if tail3.empty:
            story.append(Paragraph("No annual financial ratio history available.", s_body))
        else:
            hist_rows = [
                [
                    Paragraph("Year", s_hdr),
                    Paragraph("ROE (%)", s_hdr),
                    Paragraph("NPM (%)", s_hdr),
                    Paragraph("D/E", s_hdr),
                    Paragraph("Rev CAGR 5Y", s_hdr),
                    Paragraph("FCF (₹ Cr)", s_hdr),
                ]
            ]
            for h in tail3.itertuples(index=False):
                hist_rows.append(
                    [
                        Paragraph(str(h.year), s_cell_l),
                        Paragraph(_fmt(h.return_on_equity_pct, "%"), s_cell_r),
                        Paragraph(_fmt(h.net_profit_margin_pct, "%"), s_cell_r),
                        Paragraph(_fmt(h.debt_to_equity), s_cell_r),
                        Paragraph(_fmt(h.revenue_cagr_5yr, "%"), s_cell_r),
                        Paragraph(_fmt(h.free_cash_flow_cr, "", 1), s_cell_r),
                    ]
                )
            w6 = USABLE_WIDTH / 6.0
            hist_tbl = Table(hist_rows, colWidths=[w6] * 6)
            hist_tbl.setStyle(
                TableStyle(
                    [
                        ("BACKGROUND", (0, 0), (-1, 0), NAVY),
                        ("BOX", (0, 0), (-1, -1), 0.6, BORDER_GREY),
                        ("INNERGRID", (0, 0), (-1, -1), 0.5, BORDER_GREY),
                        ("TOPPADDING", (0, 0), (-1, -1), 5),
                        ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
                        ("LEFTPADDING", (0, 0), (-1, -1), 5),
                        ("RIGHTPADDING", (0, 0), (-1, -1), 5),
                    ]
                )
            )
            story.append(hist_tbl)

        story.append(Spacer(1, 0.35 * cm))

        # 4. Cash Flow Intelligence & Capital Allocation Summary
        story.append(Paragraph("Cash Flow & Capital Allocation Profile", s_sec))
        cap_alloc, cfo_q, capex_l, distress_txt = "N/A", "N/A", "N/A", "No"
        if not cf_df.empty:
            cf_match = cf_df.loc[cf_df["company_id"].astype(str).str.strip().str.upper() == cid]
            if not cf_match.empty:
                r_cf = cf_match.iloc[0]
                cap_alloc = str(r_cf.get("capital_allocation_label") or "N/A")
                cfo_q = str(r_cf.get("cfo_quality_label") or "N/A")
                capex_l = str(r_cf.get("capex_label") or "N/A")
                distress_txt = "Yes (CFO < 0 & CFF > 0)" if bool(r_cf.get("distress_flag")) else "No"

        cf_tbl = Table(
            [
                [
                    Paragraph(f"<b>Capital Allocation:</b> {_xml_safe(cap_alloc, 35)}", s_body),
                    Paragraph(f"<b>CFO Quality:</b> {_xml_safe(cfo_q, 25)}", s_body),
                ],
                [
                    Paragraph(f"<b>CapEx Intensity:</b> {_xml_safe(capex_l, 25)}", s_body),
                    Paragraph(f"<b>Distress Alert:</b> {_xml_safe(distress_txt, 30)}", s_body),
                ],
            ],
            colWidths=[USABLE_WIDTH / 2.0, USABLE_WIDTH / 2.0],
        )
        cf_tbl.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, -1), LIGHT_BG),
                    ("BOX", (0, 0), (-1, -1), 0.6, BORDER_GREY),
                    ("INNERGRID", (0, 0), (-1, -1), 0.5, BORDER_GREY),
                    ("TOPPADDING", (0, 0), (-1, -1), 6),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
                    ("LEFTPADDING", (0, 0), (-1, -1), 8),
                    ("RIGHTPADDING", (0, 0), (-1, -1), 8),
                ]
            )
        )
        story.append(cf_tbl)
        story.append(Spacer(1, 0.35 * cm))

        # 5. Top Qualitative Signals (Pros & Cons)
        story.append(Paragraph("Key Qualitative Highlights", s_sec))
        top_pro, top_con = "No automated strength triggered.", "No automated risk triggered."
        if not pc_df.empty:
            sub_pc = pc_df.loc[pc_df["company_id"].astype(str).str.strip().str.upper() == cid].sort_values(
                "confidence_pct", ascending=False
            )
            pros_list = sub_pc.loc[sub_pc["type"] == "pro", "text"].head(2).tolist()
            cons_list = sub_pc.loc[sub_pc["type"] == "con", "text"].head(2).tolist()
            if pros_list:
                top_pro = " | ".join(_xml_safe(t, 120) for t in pros_list)
            if cons_list:
                top_con = " | ".join(_xml_safe(t, 120) for t in cons_list)

        pc_tbl = Table(
            [
                [Paragraph(f"<b>Strengths:</b> {top_pro}", s_pro)],
                [Paragraph(f"<b>Risks:</b> {top_con}", s_con)],
            ],
            colWidths=[USABLE_WIDTH],
        )
        pc_tbl.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (0, 0), GREEN_BG),
                    ("BACKGROUND", (0, 1), (0, 1), RED_BG),
                    ("BOX", (0, 0), (-1, -1), 0.6, BORDER_GREY),
                    ("INNERGRID", (0, 0), (-1, -1), 0.5, BORDER_GREY),
                    ("TOPPADDING", (0, 0), (-1, -1), 6),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
                    ("LEFTPADDING", (0, 0), (-1, -1), 8),
                    ("RIGHTPADDING", (0, 0), (-1, -1), 8),
                ]
            )
        )
        story.append(pc_tbl)

        if idx < total_cos - 1:
            story.append(PageBreak())

    doc.build(story, onFirstPage=_draw_footer, onLaterPages=_draw_footer)
    logger.info("Generated %s (%d pages, %.1f KB)", output_pdf, total_cos, output_pdf.stat().st_size / 1024.0)
    return output_pdf


def main() -> None:
    """CLI entrypoint for Sprint 5 Day 35 Portfolio Summary PDF."""
    logging.basicConfig(level=logging.INFO, format="%(levelname)s | %(message)s")
    generate_portfolio_summary()


if __name__ == "__main__":
    main()

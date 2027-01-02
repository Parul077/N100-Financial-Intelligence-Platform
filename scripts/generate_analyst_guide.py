"""Generate the 10+ page Analyst Guide PDF (`docs/analyst_guide.pdf`) — Sprint 6 Day 44."""

from __future__ import annotations

import logging
import re
from pathlib import Path
from typing import Any

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.platypus import PageBreak, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

logger = logging.getLogger(__name__)

PROJECT_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_GUIDE_PDF = PROJECT_ROOT / "docs" / "analyst_guide.pdf"

PAGE_WIDTH, PAGE_HEIGHT = A4
MARGIN_LR = 2.2 * cm
MARGIN_TB = 1.8 * cm
USABLE_WIDTH = PAGE_WIDTH - 2 * MARGIN_LR  # 16.6 cm

NAVY = colors.HexColor("#17365D")
SLATE = colors.HexColor("#334155")
LIGHT_BG = colors.HexColor("#F1F5F9")
BORDER_GREY = colors.HexColor("#CBD5E1")
AMBER_BG = colors.HexColor("#FEF3C7")


def _draw_footer(canvas, doc) -> None:
    canvas.saveState()
    canvas.setFont("Helvetica", 7.5)
    canvas.setFillColor(colors.HexColor("#64748B"))
    canvas.drawString(MARGIN_LR, 0.9 * cm, "Nifty 100 Financial Intelligence Platform — Analyst User Guide v1.0")
    canvas.drawRightString(PAGE_WIDTH - MARGIN_LR, 0.9 * cm, f"Page {doc.page}")
    canvas.restoreState()


def _styled_table(rows: list[list[Any]], widths: list[float], styles: dict[str, ParagraphStyle]) -> Table:
    tbl_rows = [
        [Paragraph(str(cell), styles["th"] if r_i == 0 else styles["td"]) for cell in row]
        for r_i, row in enumerate(rows)
    ]
    tbl = Table(tbl_rows, colWidths=widths, repeatRows=1)
    st = [
        ("BACKGROUND", (0, 0), (-1, 0), NAVY),
        ("BOX", (0, 0), (-1, -1), 0.6, BORDER_GREY),
        ("INNERGRID", (0, 0), (-1, -1), 0.5, BORDER_GREY),
        ("TOPPADDING", (0, 0), (-1, -1), 5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
        ("LEFTPADDING", (0, 0), (-1, -1), 6),
        ("RIGHTPADDING", (0, 0), (-1, -1), 6),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
    ]
    for r_i in range(1, len(rows)):
        if r_i % 2 == 0:
            st.append(("BACKGROUND", (0, r_i), (-1, r_i), LIGHT_BG))
    tbl.setStyle(TableStyle(st))
    return tbl


def generate_analyst_guide(output_pdf: Path = DEFAULT_GUIDE_PDF) -> Path:
    """Build a 10+ page comprehensive Analyst Guide PDF."""
    output_pdf.parent.mkdir(parents=True, exist_ok=True)
    base = getSampleStyleSheet()
    styles = {
        "cover_title": ParagraphStyle("CT", parent=base["Normal"], fontName="Helvetica-Bold", fontSize=22, leading=26, textColor=colors.white, alignment=TA_LEFT),
        "cover_sub": ParagraphStyle("CS", parent=base["Normal"], fontName="Helvetica", fontSize=11, leading=15, textColor=colors.HexColor("#CBD5E1")),
        "h1": ParagraphStyle("H1", parent=base["Normal"], fontName="Helvetica-Bold", fontSize=14, leading=18, textColor=NAVY, spaceAfter=6),
        "h2": ParagraphStyle("H2", parent=base["Normal"], fontName="Helvetica-Bold", fontSize=10.5, leading=14, textColor=NAVY, spaceBefore=8, spaceAfter=4),
        "body": ParagraphStyle("Body", parent=base["Normal"], fontName="Helvetica", fontSize=9.5, leading=13.5, textColor=SLATE, spaceAfter=5),
        "code": ParagraphStyle("Code", parent=base["Normal"], fontName="Courier", fontSize=8, leading=11, textColor=NAVY, backColor=LIGHT_BG, leftIndent=6, rightIndent=6, spaceBefore=3, spaceAfter=5),
        "th": ParagraphStyle("TH", parent=base["Normal"], fontName="Helvetica-Bold", fontSize=8.5, leading=11, textColor=colors.white),
        "td": ParagraphStyle("TD", parent=base["Normal"], fontName="Helvetica", fontSize=8.2, leading=11, textColor=SLATE),
    }

    doc = SimpleDocTemplate(
        str(output_pdf),
        pagesize=A4,
        leftMargin=MARGIN_LR,
        rightMargin=MARGIN_LR,
        topMargin=MARGIN_TB,
        bottomMargin=MARGIN_TB,
        title="Nifty 100 Financial Intelligence Platform — Analyst Guide",
    )

    story: list[Any] = []

    # -------- PAGE 1: Cover & Executive Overview --------
    cover = Table(
        [
            [Paragraph("NIFTY 100 FINANCIAL INTELLIGENCE PLATFORM", styles["cover_title"])],
            [Paragraph("Analyst User Guide & Operations Manual (v1.0)", styles["cover_sub"])],
        ],
        colWidths=[USABLE_WIDTH],
    )
    cover.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), NAVY), ("LEFTPADDING", (0, 0), (-1, -1), 14), ("RIGHTPADDING", (0, 0), (-1, -1), 14), ("TOPPADDING", (0, 0), (0, 0), 18), ("BOTTOMPADDING", (0, 1), (0, 1), 18)]))
    story.append(cover)
    story.append(Spacer(1, 0.5 * cm))
    story.append(Paragraph("1. Platform Overview", styles["h1"]))
    story.append(Paragraph(
        "The Nifty 100 Financial Intelligence Platform transforms raw annual financial statements across 92 Nifty 100 constituents into a reproducible SQLite analytics warehouse (db/nifty100.db), 50+ computed KPIs, an 8-screen Streamlit dashboard, automated PDF reports, KMeans company clustering, and a 16-endpoint FastAPI REST API.",
        styles["body"],
    ))
    story.append(_styled_table(
        [
            ["Component", "Coverage / Output", "Primary Module"],
            ["Data Warehouse", "92 companies, 10+ tables, 10–14 annual periods", "src/etl/ & db/"],
            ["Ratio & Cash Flow Engine", "1,189 ratio rows, 14+ KPIs, 8-pattern allocation", "src/analytics/"],
            ["Screener & Peer Engine", "6 presets, 15 filters, 11 peer groups, 92 radar PNGs", "src/screener/ & peer.py"],
            ["Streamlit Dashboard", "8 interactive screens on localhost:8501", "src/dashboard/app.py"],
            ["Valuation & NLP", "FCF yield, Caution/Discount flags, 24 pro/con rules", "valuation.py & src/nlp/"],
            ["PDF Report Suite", "92 tearsheets (2-pg), 10 sector PDFs, 92-pg portfolio", "src/reports/"],
            ["Clustering & REST API", "5 KMeans clusters, 16 FastAPI endpoints on :8000", "clustering.py & src/api/"],
        ],
        [USABLE_WIDTH * 0.28, USABLE_WIDTH * 0.44, USABLE_WIDTH * 0.28],
        styles,
    ))
    story.append(Spacer(1, 0.35 * cm))
    story.append(Paragraph("<b>Simulated Data Notice:</b> <i>stock_prices.xlsx</i> and <i>market_cap.xlsx</i> (P/E, P/B, EV/EBITDA, market cap, dividend yield) are SIMULATED datasets for analytical demonstration.", styles["body"]))
    story.append(PageBreak())

    # -------- PAGE 2: Environment Setup & Quick-Start --------
    story.append(Paragraph("2. Environment Setup & Key Commands", styles["h1"]))
    story.append(Paragraph("Follow these steps to set up a clean Python 3.11+ virtual environment and run any platform module locally.", styles["body"]))
    story.append(Paragraph("python -m venv venv<br/>.\\venv\\Scripts\\Activate.ps1<br/>pip install -r requirements.txt", styles["code"]))
    story.append(Paragraph("Makefile Automation Targets", styles["h2"]))
    story.append(_styled_table(
        [
            ["Command", "Action", "When to Use"],
            ["make load", "Load & validate all 12 Excel sources into nifty100.db", "Initial setup or raw data refresh"],
            ["make ratios", "Compute KPIs & populate financial_ratios table", "After data load or formula edits"],
            ["make valuation", "Generate valuation_summary.xlsx & valuation_flags.csv", "Valuation refresh (Day 26)"],
            ["make report", "Generate 92 tearsheets, 10 sector PDFs, portfolio PDF", "Weekly reporting cycle"],
            ["make dashboard", "Launch 8-screen Streamlit app on http://localhost:8501", "Interactive analyst exploration"],
            ["make api", "Launch FastAPI/Uvicorn server on http://localhost:8000", "Programmatic REST queries"],
            ["make test", "Run pytest suite & write reports/pytest_report.html", "Before every Git commit"],
        ],
        [USABLE_WIDTH * 0.24, USABLE_WIDTH * 0.46, USABLE_WIDTH * 0.30],
        styles,
    ))
    story.append(PageBreak())

    # -------- PAGE 3: Using the Streamlit Screener --------
    story.append(Paragraph("3. Using the Investment Screener", styles["h1"]))
    story.append(Paragraph("The Stock Screener (Screen 3) lets analysts filter the 92-company universe using six pre-configured institutional strategies or 10 custom threshold sliders.", styles["body"]))
    story.append(_styled_table(
        [
            ["Preset Name", "Core Criteria", "Ranking Metric"],
            ["Quality Compounder", "ROE > 15%, D/E < 1.0, FCF > 0, Rev CAGR 5Y > 10%", "Composite Score (desc)"],
            ["Value Pick", "P/E < 35, P/B < 6.0, D/E < 2.0, Div Yield > 0.5%", "FCF Yield (desc)"],
            ["Growth Accelerator", "PAT CAGR 5Y > 20%, Rev CAGR 5Y > 15%, D/E < 2.0", "PAT CAGR 5Y (desc)"],
            ["Dividend Champion", "Div Yield > 2.0%, Payout < 80%, FCF > 0", "Dividend Yield (desc)"],
            ["Low-Debt Blue Chip", "D/E < 0.1, ROE > 12%, Sales > 5,000 Cr", "ROE (desc)"],
            ["Turnaround Watch", "Rev CAGR 3Y > 10%, FCF > 0, D/E declining YoY", "Rev CAGR 3Y (desc)"],
        ],
        [USABLE_WIDTH * 0.26, USABLE_WIDTH * 0.48, USABLE_WIDTH * 0.26],
        styles,
    ))
    story.append(Spacer(1, 0.3 * cm))
    story.append(Paragraph("Special Screener Rules", styles["h2"]))
    story.append(Paragraph("• <b>Financials Carve-Out:</b> Banks, NBFCs, and insurers (<i>broad_sector == 'Financials'</i>) are automatically exempted when applying a maximum D/E filter.<br/>• <b>Debt-Free ICR Rule:</b> Companies with zero interest expense display <i>Debt Free</i> and automatically pass any minimum ICR threshold.<br/>• <b>CSV Export:</b> Click <i>Download preset results (CSV)</i> or <i>Download filtered results (CSV)</i> to export UTF-8-SIG files directly to Excel.", styles["body"]))
    story.append(PageBreak())

    # -------- PAGE 4: Dashboard Navigation (Screens 1-4) --------
    story.append(Paragraph("4. Dashboard Navigation — Screens 1 to 4", styles["h1"]))
    story.append(Paragraph("Launch the dashboard with <b>streamlit run src/dashboard/app.py</b>. All SQLite queries are cached for 600 seconds via <i>@st.cache_data(ttl=600)</i>.", styles["body"]))
    story.append(_styled_table(
        [
            ["Screen", "File", "Key Interactive Features"],
            ["1. Home", "01_home.py", "Inline FY selector (2019–2024), 6 KPI cards (outlier-safe Median ROE, Median P/E, Median D/E, Companies, Median Rev CAGR, Debt-Free), Sector Donut, Top 5 Quality Leaders."],
            ["2. Company Profile", "02_profile.py", "Searchable ticker/name dropdown, company card & links, 6 KPI tiles, 10Y Revenue vs Net Profit bar chart, ROE/ROCE dual-axis trend, Strengths/Risks badges."],
            ["3. Stock Screener", "03_screener.py", "6 preset buttons, 10 optional metric sliders, live match counter, sortable results table, UTF-8-SIG CSV download."],
            ["4. Peer Comparison", "04_peers.py", "11 peer-group selector, 8-axis Plotly Scatterpolar radar overlay vs group average, benchmark highlight (★), raw & percentile tables."],
        ],
        [USABLE_WIDTH * 0.22, USABLE_WIDTH * 0.20, USABLE_WIDTH * 0.58],
        styles,
    ))
    story.append(PageBreak())

    # -------- PAGE 5: Dashboard Navigation (Screens 5-8) --------
    story.append(Paragraph("5. Dashboard Navigation — Screens 5 to 8", styles["h1"]))
    story.append(_styled_table(
        [
            ["Screen", "File", "Key Interactive Features"],
            ["5. Trend Analysis", "05_trends.py", "Company selector, reporting year snapshot, dual-axis Revenue vs Net Profit chart, ROE vs ROCE trend, partial-history notice (<10 yrs), CSV export."],
            ["6. Sector Analysis", "06_sectors.py", "Year selector, sector count donut, horizontal Median ROE ranking, grouped profitability & valuation bar charts, full sector summary CSV."],
            ["7. Capital Allocation", "07_capital.py", "CFO/CFI/CFF composition bar chart, historical cash flow + FCF trends, CapEx intensity, FCF conversion, CFO quality score, CSV export."],
            ["8. Annual Reports", "08_reports.py", "Website/NSE/BSE links, clickable BSE annual report PDF links, tabbed P&L/BS/CF/Ratios previews, multi-sheet Excel & individual CSV downloads."],
        ],
        [USABLE_WIDTH * 0.22, USABLE_WIDTH * 0.20, USABLE_WIDTH * 0.58],
        styles,
    ))
    story.append(PageBreak())

    # -------- PAGE 6: Valuation & Cash Flow Intelligence --------
    story.append(Paragraph("6. Valuation & Cash Flow Intelligence Modules", styles["h1"]))
    story.append(Paragraph("Valuation Module (src/analytics/valuation.py)", styles["h2"]))
    story.append(Paragraph("Computes FCF Yield (FCF / Market Cap × 100), 5-year median P/E (2020–2024), and sector-relative flags: <b>Caution</b> (P/E > 1.5× sector median), <b>Discount</b> (P/E < 0.7× sector median), and <b>Fair</b>. Outputs: <i>output/valuation_summary.xlsx</i> (92 rows, 4 sheets) and <i>output/valuation_flags.csv</i> (44 flagged rows).", styles["body"]))
    story.append(Paragraph("Cash Flow Intelligence & Capital Allocation (cashflow_kpis.py, capital_allocation_report.py)", styles["h2"]))
    story.append(Paragraph("• <b>CFO Quality Score:</b> 5-year average CFO/PAT (>1.0 High Quality, 0.5–1.0 Moderate, <0.5 Accrual Risk).<br/>• <b>CapEx Intensity:</b> |CFI|/Sales (<3% Asset Light, 3–8% Moderate, >8% Capital Intensive).<br/>• <b>Distress Signal:</b> CFO < 0 and CFF > 0 in latest year (13 alerts in <i>output/distress_alerts.csv</i>).<br/>• <b>Deleveraging Flag:</b> CFF < 0 with declining YoY borrowings (25 companies).<br/>• <b>YoY Pattern Changes:</b> Tracked in <i>output/pattern_changes.csv</i> (468 historical transitions).", styles["body"]))
    story.append(PageBreak())

    # -------- PAGE 7: Automated PDF Report Generation --------
    story.append(Paragraph("7. Generating Automated PDF Reports", styles["h1"]))
    story.append(Paragraph("All PDF reports are generated with ReportLab and Matplotlib using A4 portrait layout (Usable Width = 16.6 cm) and WORDWRAP table cells to prevent overflow.", styles["body"]))
    story.append(_styled_table(
        [
            ["Report Type", "Command", "Output Location & Scope"],
            ["Company Tearsheets", "python -m src.reports.tearsheet", "reports/tearsheets/<TICKER>_tearsheet.pdf — 92 PDFs, 2 pages each (KPIs, 4 charts, Pros/Cons)."],
            ["Sector Reports", "python -m src.reports.sector_report", "reports/sector/<SECTOR>_report.pdf — 10 broad-sector PDFs with median KPIs & 8-metric table."],
            ["Portfolio Summary", "python -m src.reports.portfolio_report", "reports/portfolio/portfolio_summary.pdf — 92 pages (1 page/company alphabetically, trend arrows ↑/↓/→)."],
        ],
        [USABLE_WIDTH * 0.24, USABLE_WIDTH * 0.34, USABLE_WIDTH * 0.42],
        styles,
    ))
    story.append(PageBreak())

    # -------- PAGE 8: NLP Insights & KMeans Clustering --------
    story.append(Paragraph("8. NLP Qualitative Insights & KMeans Clustering", styles["h1"]))
    story.append(Paragraph("NLP Analysis Parser & Auto Pros/Cons (src/nlp/)", styles["h2"]))
    story.append(Paragraph("• <b>parser.py:</b> Extracts structured period & CAGR percentages from <i>analysis.xlsx</i> into <i>output/analysis_parsed.csv</i> (65 rows), logs non-numeric labels (TTM, Last Year) to <i>output/parse_failures.csv</i> (15 rows), and flags >5% divergence vs Ratio Engine.<br/>• <b>pros_cons_generator.py:</b> Evaluates 12 Pro + 12 Con rules with confidence >60%, producing <i>output/pros_cons_generated.csv</i> (532 rows across all 92 companies).", styles["body"]))
    story.append(Paragraph("KMeans Clustering & Statistics (src/analytics/clustering.py, statistics.py)", styles["h2"]))
    story.append(Paragraph("• Imputes missing values with sector medians, scales via <i>StandardScaler</i>, and runs <i>KMeans(n_clusters=5, random_state=42)</i>.<br/>• Outputs: <i>reports/elbow_plot.png</i>, <i>output/cluster_labels.csv</i>, <i>output/cluster_profiles.csv</i>, <i>reports/correlation_heatmap.png</i>, <i>output/outlier_report.csv</i> (|Z| > 3), and <i>output/portfolio_stats.csv</i> (P10–P90).", styles["body"]))
    story.append(PageBreak())

    # -------- PAGE 9: Calling the REST API (curl Examples) --------
    story.append(Paragraph("9. Calling the REST API (FastAPI)", styles["h1"]))
    story.append(Paragraph("Start the API server locally with <b>uvicorn src.api.main:app --port 8000</b> (or <b>make api</b>). Interactive OpenAPI documentation is available at <b>http://localhost:8000/docs</b>. Import <i>docs/postman_collection.json</i> directly into Postman.", styles["body"]))
    story.append(Paragraph("Example curl Commands", styles["h2"]))
    story.append(Paragraph(
        "# Health check & DB row counts<br/>"
        "curl http://localhost:8000/api/v1/health<br/><br/>"
        "# Full company profile & historical ratios<br/>"
        "curl http://localhost:8000/api/v1/companies/TCS<br/>"
        "curl http://localhost:8000/api/v1/companies/TCS/ratios<br/>"
        "curl \"http://localhost:8000/api/v1/companies/TCS/pl?from_year=2020-03&to_year=2024-03\"<br/><br/>"
        "# Screener, sectors, peers, valuation, portfolio stats & tearsheet download<br/>"
        "curl \"http://localhost:8000/api/v1/screener?min_roe=15&max_de=1\"<br/>"
        "curl http://localhost:8000/api/v1/sectors<br/>"
        "curl \"http://localhost:8000/api/v1/peers/IT%20Services\"<br/>"
        "curl http://localhost:8000/api/v1/portfolio/stats<br/>"
        "curl -o TCS_tearsheet.pdf http://localhost:8000/api/v1/companies/TCS/tearsheet",
        styles["code"],
    ))
    story.append(PageBreak())

    # -------- PAGE 10: Data Quality Rules & Troubleshooting --------
    story.append(Paragraph("10. Data Quality Rules & Troubleshooting", styles["h1"]))
    story.append(_styled_table(
        [
            ["Issue / Symptom", "Root Cause", "Resolution / Expected Behaviour"],
            ["SBIN shows N/A for Balance Sheet", "0 BS rows in source dataset", "Handled gracefully; BS charts show informational note."],
            ["ABB 2024 FCF is blank in exports", "Conflicting Mar 2024 duplicate FCF rows (797 vs 1,095)", "Intentionally left blank to avoid arbitrary selection."],
            ["JIOFIN / LICI show <10 yrs history", "Recent listing / shorter reporting history", "Dashboard displays partial-history caption; CAGR <3yr flagged."],
            ["Port 8000 or 8501 already in use", "Previous server instance still running", "Pass --port 8001 or --server.port 8502."],
            ["BSE Annual Report link returns 404", "External BSE URL decay over time", "Dashboard displays unavailability note gracefully."],
            ["Extreme ROE values (BEL, HAL, INDIGO)", "Source-scale anomalies in raw statements", "Home dashboard shows Median ROE (16.72%) with outlier note."],
        ],
        [USABLE_WIDTH * 0.30, USABLE_WIDTH * 0.32, USABLE_WIDTH * 0.38],
        styles,
    ))
    story.append(Spacer(1, 0.35 * cm))
    story.append(Paragraph("Running Verification Tests", styles["h2"]))
    story.append(Paragraph("Always run <b>make test</b> (or <b>python -m pytest tests/ --html=reports/pytest_report.html --self-contained-html</b>) before committing changes. All 282 tests must pass with zero failures.", styles["body"]))

    doc.build(story, onFirstPage=_draw_footer, onLaterPages=_draw_footer)
    pages = len(re.findall(rb"/Type\s*/Page\b", output_pdf.read_bytes()))
    logger.info("Generated %s (%d pages, %.1f KB)", output_pdf, pages, output_pdf.stat().st_size / 1024.0)
    return output_pdf


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(levelname)s | %(message)s")
    generate_analyst_guide()

"""Archive all project deliverables into ``output/final_deliverables/`` (Sprint 6 Day 44)."""

from __future__ import annotations

import shutil
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
ARCHIVE_DIR = PROJECT_ROOT / "output" / "final_deliverables"

DELIVERABLES = [
    ("D-01", "nifty100.db", "db/nifty100.db"),
    ("D-02", "load_audit.csv", "output/load_audit.csv"),
    ("D-03", "validation_failures.csv", "output/validation_failures.csv"),
    ("D-04", "exploratory_queries.sql", "notebooks/exploratory_queries.sql"),
    ("D-05", "financial_ratios (SQLite)", "db/nifty100.db"),
    ("D-06", "capital_allocation.csv", "output/capital_allocation.csv"),
    ("D-07", "screener_output.xlsx", "output/screener_output.xlsx"),
    ("D-08", "screener_config.yaml", "config/screener_config.yaml"),
    ("D-09", "peer_comparison.xlsx", "output/peer_comparison.xlsx"),
    ("D-10", "radar_charts/ (92 PNGs)", "reports/radar_charts"),
    ("D-11", "Streamlit Dashboard (app.py)", "src/dashboard/app.py"),
    ("D-12", "valuation_summary.xlsx", "output/valuation_summary.xlsx"),
    ("D-13", "cashflow_intelligence.xlsx", "output/cashflow_intelligence.xlsx"),
    ("D-14", "pros_cons_generated.csv", "output/pros_cons_generated.csv"),
    ("D-15", "analysis_parsed.csv", "output/analysis_parsed.csv"),
    ("D-16", "Company Tearsheets (92 PDFs)", "reports/tearsheets"),
    ("D-17", "Sector Reports (10 PDFs)", "reports/sector"),
    ("D-18", "Portfolio Summary PDF", "reports/portfolio/portfolio_summary.pdf"),
    ("D-19", "cluster_labels.csv", "output/cluster_labels.csv"),
    ("D-20", "FastAPI Server (api/)", "src/api/main.py"),
    ("D-21", "pytest_report.html", "reports/pytest_report.html"),
    ("D-22", "analyst_guide.pdf", "docs/analyst_guide.pdf"),
    ("D-23", "acceptance_checklist.pdf", "docs/acceptance_checklist.pdf"),
]


def archive_deliverables() -> Path:
    ARCHIVE_DIR.mkdir(parents=True, exist_ok=True)
    lines = [
        "# Final Deliverables Archive Manifest",
        "",
        "| ID | Deliverable | Source Path | Status |",
        "|---|---|---|---|",
    ]
    for d_id, name, rel_path in DELIVERABLES:
        src = PROJECT_ROOT / rel_path
        exists = src.exists()
        status = "PRESENT" if exists else "PENDING (Day 45)"
        lines.append(f"| {d_id} | {name} | `{rel_path}` | {status} |")
        if exists and src.is_file():
            shutil.copy2(src, ARCHIVE_DIR / src.name)
    manifest = ARCHIVE_DIR / "MANIFEST.md"
    manifest.write_text("\n".join(lines), encoding="utf-8")
    print(f"Archived deliverables to {ARCHIVE_DIR}")
    return manifest


if __name__ == "__main__":
    archive_deliverables()

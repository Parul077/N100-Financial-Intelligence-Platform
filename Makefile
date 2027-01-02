
# N100 Financial Intelligence Platform
# Project automation commands

PYTHON = python
DB_PATH = data/nifty100.db

.PHONY: help load ratios test report dashboard api clean

# Display available commands
help:
	@echo "N100 Financial Intelligence Platform"
	@echo "Available commands:"
	@echo "  make load       - Load source data into SQLite database"
	@echo "  make ratios     - Calculate financial ratios"
	@echo "  make test       - Run project tests"
	@echo "  make report     - Generate financial reports"
	@echo "  make dashboard  - Start Streamlit dashboard"
	@echo "  make api        - Start FastAPI server"
	@echo "  make clean      - Remove temporary files"

# Sprint 1: Data loading
# Will be connected to the database loader in Day 4-5
load:
	@echo "Data loading pipeline will be configured during Day 4-5."

# Sprint 2: Financial ratio calculations
ratios:
	@echo "Financial ratio engine will be implemented in Sprint 2."

# Run all automated tests
test:
	$(PYTHON) -m pytest tests/ --html=reports/pytest_report.html --self-contained-html -v

# Sprint 5: Report generation
report:
	$(PYTHON) -m src.reports.tearsheet
	$(PYTHON) -m src.reports.sector_report
	$(PYTHON) -m src.reports.portfolio_report

# Sprint 4: Valuation & Streamlit dashboard
valuation:
	$(PYTHON) -m src.analytics.valuation

dashboard:
	$(PYTHON) -m streamlit run src/dashboard/app.py

# Sprint 6: FastAPI server
api:
	$(PYTHON) -m uvicorn src.api.main:app --port 8000

# Remove temporary Python and pytest cache files
clean:
	$(PYTHON) -c "import shutil; shutil.rmtree('.pytest_cache', ignore_errors=True); [shutil.rmtree(p, ignore_errors=True) for p in __import__('pathlib').Path('.').rglob('__pycache__')]; print('Temporary cache files cleaned.')"

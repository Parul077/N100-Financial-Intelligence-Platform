
from pathlib import Path
from openpyxl import load_workbook

file_path = Path("data/raw/cashflow.xlsx")

workbook = load_workbook(
    file_path,
    read_only=False,
    data_only=True
)

print("\nWORKBOOK SHEETS")
print("=" * 80)

for sheet in workbook.worksheets:
    print(
        f"Sheet: {sheet.title} | "
        f"Rows: {sheet.max_row} | "
        f"Columns: {sheet.max_column} | "
        f"State: {sheet.sheet_state}"
    )

sheet = workbook[workbook.sheetnames[0]]

print("\nCOLUMN HEADERS")
print("=" * 80)

for row in sheet.iter_rows(min_row=1, max_row=3, values_only=True):
    print(row)

print("\nROWS AROUND ABB RECORDS")
print("=" * 80)

for row_number in range(10, 40):
    values = [
        sheet.cell(row=row_number, column=column).value
        for column in range(1, sheet.max_column + 1)
    ]
    print(f"Excel row {row_number}: {values}")

print("\nHIDDEN ROWS AND COLUMNS")
print("=" * 80)

hidden_rows = [
    row for row, details in sheet.row_dimensions.items()
    if details.hidden
]

hidden_columns = [
    column for column, details in sheet.column_dimensions.items()
    if details.hidden
]

print("Hidden rows:", hidden_rows)
print("Hidden columns:", hidden_columns)

workbook.close()

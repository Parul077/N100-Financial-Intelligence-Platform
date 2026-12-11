
from pathlib import Path
from openpyxl import load_workbook

file_path = Path("data/raw/cashflow.xlsx")

workbook = load_workbook(
    file_path,
    read_only=False,
    data_only=False
)

print("\nWORKBOOK METADATA")
print("=" * 80)

properties = workbook.properties

print("Title:", properties.title)
print("Subject:", properties.subject)
print("Creator:", properties.creator)
print("Description:", properties.description)
print("Keywords:", properties.keywords)
print("Created:", properties.created)
print("Modified:", properties.modified)
print("Last Modified By:", properties.lastModifiedBy)

sheet = workbook[workbook.sheetnames[0]]

print("\nWORKSHEET INFORMATION")
print("=" * 80)

print("Sheet name:", sheet.title)
print("Dimensions:", sheet.calculate_dimension())
print("Auto filter:", sheet.auto_filter.ref)
print("Merged cells:", list(sheet.merged_cells.ranges))
print("Freeze panes:", sheet.freeze_panes)

print("\nTABLES")
print("=" * 80)

for table_name in sheet.tables:
    print(table_name)

workbook.close()

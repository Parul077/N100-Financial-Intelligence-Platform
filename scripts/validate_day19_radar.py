from pathlib import Path
import pandas as pd

root = Path("reports/radar_charts")
manifest_path = root / "radar_chart_manifest.csv"

manifest = pd.read_csv(manifest_path)
manifest["peer_group"] = manifest["peer_group"].fillna("").astype(str).str.strip()

manifest_files = set(manifest["filename"].astype(str))
png_files = {p.name for p in root.glob("*_radar.png")}

peer_count = (manifest["peer_group"] != "").sum()
nifty_count = (manifest["peer_group"] == "").sum()

extra_files = png_files - manifest_files
missing_files = manifest_files - png_files

print("\n========== DAY 19 RADAR VALIDATION ==========")
print("Manifest records:", len(manifest))
print("PNG files:", len(png_files))
print("Peer-group charts:", peer_count)
print("Nifty 100 reference charts:", nifty_count)
print("Extra PNG files:", len(extra_files))
print("Missing output files:", len(missing_files))

if extra_files:
    print("\nExtra files:")
    for filename in sorted(extra_files):
        print(filename)

if missing_files:
    print("\nMissing files:")
    for filename in sorted(missing_files):
        print(filename)

print("\nCharts by peer group:")
print(
    manifest.loc[manifest["peer_group"] != ""]
    .groupby("peer_group")["company_id"]
    .count()
    .to_string()
)

assert len(manifest) == 92
assert manifest["company_id"].nunique() == 92
assert peer_count == 56
assert nifty_count == 36
assert len(missing_files) == 0

# Extra files are reported separately and must be resolved.
assert len(extra_files) == 0

print("\nDAY 19 RADAR VALIDATION PASSED")

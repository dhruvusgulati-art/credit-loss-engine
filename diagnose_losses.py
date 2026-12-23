"""Diagnostic: check how loss fields look in your Freddie Mac performance files.

    python diagnose_losses.py

Prints which vintages were found and, for loans that ended in a liquidation (zero-balance codes
02, 03, 09, 15), the raw loss fields. Send a screenshot of the output.
"""
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "src"))
from cle.config import load_config  # noqa: E402
from cle.data_freddie import SVCG_COLS  # noqa: E402

cfg = load_config()
folder = cfg["paths"]["freddie_dir"]
files = sorted(folder.glob("*.txt"))
orig = sorted(int(f.stem[-4:]) for f in files if "orig" in f.name)
perf = sorted(int(f.stem[-4:]) for f in files if "perf" in f.name or "svcg" in f.name)
print(f"Folder: {folder}")
print(f"orig files ({len(orig)}): {orig}")
print(f"perf files ({len(perf)}): {perf}")
print(f"years with orig but no perf: {sorted(set(orig) - set(perf))}")

pick = [y for y in (2007, 2008, 2006, 2009, 2010) if y in perf] or perf
f = next(x for x in files if ("perf" in x.name or "svcg" in x.name) and x.stem.endswith(str(pick[0])))
with open(f, encoding="latin-1") as fh:
    ncol = fh.readline().count("|") + 1
print(f"\nReading {f.name}: {ncol} columns per row (code expects {len(SVCG_COLS)})")

rows = []
for chunk in pd.read_csv(f, sep="|", header=None, dtype=str, keep_default_na=False,
                         chunksize=500_000, encoding="latin-1"):
    chunk = chunk.iloc[:, :len(SVCG_COLS)]
    chunk.columns = SVCG_COLS[:chunk.shape[1]]
    z = chunk["zb_code"].str.strip().str.zfill(2)
    rows.append(chunk[z.isin(["02", "03", "09", "15"])])
liq = pd.concat(rows)
print(f"liquidation records found: {len(liq):,}")
if len(liq):
    show = ["loan_id", "period", "zb_code", "mi_recov", "net_sale_proceeds", "non_mi_recov",
            "expenses", "actual_loss", "zb_removal_upb", "dlq_accrued_int"]
    pd.set_option("display.width", 250)
    pd.set_option("display.max_columns", 20)
    print("\nFirst 8 liquidation records (raw values):")
    print(liq[[c for c in show if c in liq]].head(8).to_string(index=False))
    al = pd.to_numeric(liq["actual_loss"], errors="coerce")
    upb = pd.to_numeric(liq["zb_removal_upb"], errors="coerce")
    print(f"\nactual_loss: {al.notna().mean():.0%} numeric, {(al < 0).mean():.0%} negative, "
          f"{(al > 0).mean():.0%} positive, median {al.median():,.0f}")
    print(f"zb_removal_upb: {upb.notna().mean():.0%} numeric, median {upb.median():,.0f}")
    print(f"median |actual_loss| / removal UPB: {(al.abs() / upb).median():.1%}")
    print("\nAll columns of the first liquidation record (position: name = value):")
    for i, (k, v) in enumerate(liq.iloc[0].items(), 1):
        print(f"  {i:2d}: {k:20s} = {v}")

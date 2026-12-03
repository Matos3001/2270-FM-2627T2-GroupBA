"""Convert a Morningstar Direct export (.xlsx) into the .csv the code reads.

Same data, same layout (one row per security; static columns, then "Monthly Return YYYY-MM USD"
and "Market Cap (in Mil) - Monthly YYYY-MM USD" columns), but a CSV loads in under a second
instead of several seconds, and is a plain text file in the repository. Morningstar's summary
footer (rows with no SecId) is left out.

    python morningstar/convert_export.py morningstar/morningstar_monthly_v3.xlsx

writes morningstar/morningstar_monthly_v3.csv next to it and checks that the code reads
identical returns and market caps from both files.
"""
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import core  # noqa: E402

src = Path(sys.argv[1])
dst = src.with_suffix(".csv")
table = pd.read_excel(src)
table = table[table["SecId"].notna()]          # drop the summary footer
table.to_csv(dst, index=False)
_, r1, m1 = core._ms_wide(str(src))
_, r2, m2 = core._ms_wide(str(dst))
assert r1.equals(r2) and m1.equals(m2), "CSV and XLSX give different data"
print(f"wrote {dst} ({dst.stat().st_size / 1e6:.1f} MB); returns and market caps identical to the xlsx")

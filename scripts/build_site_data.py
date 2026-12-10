"""
Export Shanghai_cadastre_V5.xlsx to docs/data/cadastre.json for the static
GitHub Pages explorer (docs/index.html).

Run from the repository root whenever the spreadsheet changes:
    python scripts/build_site_data.py

The JSON is column-oriented. Text columns are dictionary-encoded
(a list of distinct values plus one integer index per row, -1 = blank),
which keeps the file small enough to load in a browser.
"""

import json
import math
import os

import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "Shanghai_cadastre_V5.xlsx")
OUT = os.path.join(ROOT, "docs", "data", "cadastre.json")

TEXT_COLS = [
    "cadastre", "name_owner_normalized", "name_owner_as_in_source", "District",
    "Ownership_Status", "Ownership_Type", "Owner_Nationality", "Gender",
    "Title_in_Source", "consular_lot_identifier", "consular_title",
    "source", "lot_notes", "consulate",
]
NUM_COLS = ["total_area_in_mu", "value_per_area_unit", "total_value"]


def clean_text(v):
    if v is None or (isinstance(v, float) and math.isnan(v)):
        return None
    if isinstance(v, float) and v.is_integer():
        v = int(v)
    s = str(v).strip()
    return s or None


def main():
    df = pd.read_excel(SRC)
    df = df.rename(columns={"Onwnership_Status": "Ownership_Status"})
    for col in NUM_COLS:
        df[col] = pd.to_numeric(df[col], errors="coerce")

    out = {"n": len(df), "cols": {}}
    out["cols"]["year"] = {"type": "int", "values": df["year"].astype(int).tolist()}

    for col in NUM_COLS:
        vals = [None if pd.isna(v) else round(float(v), 4) for v in df[col]]
        out["cols"][col] = {"type": "num", "values": vals}

    for col in TEXT_COLS:
        texts = [clean_text(v) for v in df[col]]
        dictionary = sorted({t for t in texts if t is not None})
        index = {t: i for i, t in enumerate(dictionary)}
        codes = [-1 if t is None else index[t] for t in texts]
        out["cols"][col] = {"type": "dict", "dict": dictionary, "codes": codes}

    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, separators=(",", ":"))
    print(f"Wrote {OUT}: {len(df):,} rows, {os.path.getsize(OUT) / 1e6:.1f} MB")


if __name__ == "__main__":
    main()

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


# ── Title deed genealogy (docs/genealogy.html) ────────────────────────────────
# Reads the six *_genealogy_*.csv files made by scripts/build_genealogy.py and
# writes docs/data/genealogy_fc.json and docs/data/genealogy_is.json.

def _num(v):
    return None if pd.isna(v) else round(float(v), 4)


def build_genealogy_site():
    for s in ("fc", "is"):
        read = lambda t: pd.read_csv(os.path.join(ROOT, f"{s}_genealogy_{t}.csv"),
                                     dtype={"deed_id_normalized": str, "cadastre": str},
                                     keep_default_na=False, na_values=[""])
        deeds, lots, table = read("deed_summary"), read("lot_summary"), read("table")

        owners = sorted(set(table["name_owner_normalized"].dropna().astype(str)))
        oidx = {o: i for i, o in enumerate(owners)}
        types = sorted(deeds["deed_type"].dropna().unique())
        dists = sorted(deeds["district"].dropna().unique()) if "district" in deeds else []

        d_out = []
        for r in deeds.itertuples():
            d_out.append([r.deed_id_normalized, types.index(r.deed_type),
                          dists.index(r.district) if dists and isinstance(r.district, str) else -1,
                          int(r.n_lots), int(r.first_year), int(r.last_year), int(r.n_owner_transfers)])
        deed_pos = {d[0]: i for i, d in enumerate(d_out)}

        l_out = []
        for r in lots.itertuples():
            l_out.append([deed_pos[r.deed_id_normalized], r.cadastre, int(r.first_year), int(r.last_year),
                          int(r.n_surveys), int(r.n_owner_transfers), r.owner_sequence,
                          _num(r.area_first), _num(r.area_last)])

        # one history per lot (the table repeats it for every deed the lot belongs to)
        h = table.drop_duplicates(["cadastre", "year", "name_owner_normalized",
                                   "total_area_in_mu", "value_per_area_unit"])
        hist = {}
        for r in h.sort_values(["cadastre", "year"]).itertuples():
            hist.setdefault(r.cadastre, []).append(
                [int(r.year), oidx.get(str(r.name_owner_normalized), -1),
                 _num(r.total_area_in_mu), _num(r.value_per_area_unit)])

        out = {"types": types, "districts": dists, "owners": owners,
               "deeds": d_out, "lots": l_out, "hist": hist}
        path = os.path.join(ROOT, "docs", "data", f"genealogy_{s}.json")
        with open(path, "w", encoding="utf-8") as f:
            json.dump(out, f, ensure_ascii=False, separators=(",", ":"))
        print(f"Wrote {path}: {len(d_out):,} deeds, {len(l_out):,} deed-lot links, "
              f"{os.path.getsize(path) / 1e6:.1f} MB")


if __name__ == "__main__":
    main()
    build_genealogy_site()

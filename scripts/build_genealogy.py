"""
Rebuild the title-deed genealogy tables used by the Streamlit pages
pages/2_Genealogy_FC.py and pages/3_Genealogy_IS.py.

    python scripts/build_genealogy.py                      # uses Shanghai_cadastre_V5.xlsx
    python scripts/build_genealogy.py Shanghai_cadastre_norm.xlsx

Writes six CSV files to the repository root:
    fc_genealogy_table.csv, fc_genealogy_deed_summary.csv, fc_genealogy_lot_summary.csv
    is_genealogy_table.csv, is_genealogy_deed_summary.csv, is_genealogy_lot_summary.csv

Method (reconstructed from pages/Cadastre_Lot_Genealogy.md):
  * The title deed is read from `consular_title`. Placeholders (n.a., N.A., …) are blank.
  * French Concession:
      - plain integers                 -> type "plain"
      - "156 L2" (Livret 2, 3, 4)      -> type "livret": an independent deed, not a child of 156
      - "22_2e" / "22 2e"              -> type "child_letter": a lot split off from deed 22,
                                          kept as its own node "22_2e"
      - lists such as "83, 149 L2"     -> type "compound", kept as one deed
      - consulate deeds, 1924-1941     -> "French consulate", "British consulate", "US consulate",
        ("FC 2005", "BC 7287", ...)       "Japanese consulate", "other consulate". The 1930s
                                          registers drop the prefix; it is restored from the same
                                          lot's 1920s entry (see fc_prepare).
  * International Settlement:
      - plain integers                 -> "plain"
      - "22B", "5C"                    -> "child_letter"
      - "late123"                      -> "late"
      - US consulate numbers           -> "us_consulate"
      - compound entries ("290/1244", "236, 268") are split: the lot is linked
        to each of the deeds listed.
  * A deed's lots are the cadastral lots recorded under it in at least one survey.
    Each such lot is then followed through every survey year in which it appears,
    including years where the deed column is blank (the "fix" in the notes).
  * An ownership transfer is a change in the set of owners of a lot between two
    consecutive surveys in which it appears.
"""

import os
import re
import sys

import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OWNER_COL = "name_owner_normalized"

PLACEHOLDER = re.compile(r"^(n\.?\s*a\.?|na\d*|n/a|[.…\s]+|divers|tt|\?+|-+|0)$", re.I)


def clean(v):
    if pd.isna(v):
        return None
    s = str(v).replace("_x000B_", " ").strip()
    if re.fullmatch(r"\d+\.0", s):
        s = s[:-2]
    s = re.sub(r"\s+", " ", s)
    return None if not s or PLACEHOLDER.match(s) else s


# ── French Concession ─────────────────────────────────────────────────────────
CONSULATES = {"FC": "French consulate", "BC": "British consulate", "USC": "US consulate",
              "JC": "Japanese consulate"}
CONSULATE_RE = re.compile(r"([A-Za-z][A-Za-z.\s]*?)\s*(\d+)")


def consulate_split(s):
    """'B. C. 7287' -> ('BC', '7287'); None if not a consulate-prefixed number."""
    m = CONSULATE_RE.fullmatch(s)
    if not m:
        return None
    pre = re.sub(r"[\s.]", "", m[1]).upper()
    return (pre, str(int(m[2]))) if pre.endswith(("C", "G")) and len(pre) <= 4 else None


def fc_prepare(df):
    """French Concession titles in V5:
    * 1925 (and part of 1928) keep the deed in consular_lot_identifier: use it when the title is blank.
    * 1924-1929 give the issuing consulate ('F. C. 2005', 'B. C. 7287', 'U.S.C. 3005').
      1932-1941 give the bare number. A bare number from 1924 onwards takes the prefix
      that the same lot had with the same number in 1924-1929."""
    df = df.copy()
    title = df["consular_title"].map(clean)
    alt = df["consular_lot_identifier"].map(clean) if "consular_lot_identifier" in df else None
    if alt is not None:
        title = title.fillna(alt)
    cad = df["cadastre"].map(clean)
    known = {}
    for c, t, y in zip(cad, title, df["year"]):
        if t and c and 1924 <= y <= 1929:
            cs = consulate_split(t)
            if cs:
                known[(c, cs[1])] = cs[0]
    out = []
    for c, t, y in zip(cad, title, df["year"]):
        if t and y >= 1924 and re.fullmatch(r"\d+", t) and (c, str(int(t))) in known:
            t = f"{known[(c, str(int(t)))]} {int(t)}"
        out.append(t)
    df["consular_title"] = out
    return df


def fc_deeds(raw):
    s = clean(raw)
    if s is None:
        return []
    if re.fullmatch(r"\d+", s):
        return [(s, "plain")]
    cs = consulate_split(s)
    if cs:
        return [(f"{cs[0]} {cs[1]}", CONSULATES.get(cs[0], "other consulate"))]
    m = re.fullmatch(r"(\d+)\s*L\s*(\d)", s)
    if m:
        return [(f"{m[1]} L{m[2]}", "livret")]
    m = re.fullmatch(r"(\d+)[_ ]2e", s)
    if m:
        return [(f"{m[1]}_2e", "child_letter")]
    m = re.fullmatch(r"(\d+)\s*([A-Za-z])", s)
    if m:
        return [(f"{m[1]}{m[2].upper()}", "child_letter")]
    if re.search(r"[,/]|\d\s*-\s*\d", s):
        norm = re.sub(r"\s*([,/])\s*", r"\1 ", s).replace(" ,", ",")
        return [(norm, "compound")]
    return [(s, "other")]


# ── International Settlement ──────────────────────────────────────────────────
OCR = str.maketrans({"o": "0", "O": "0", "l": "1", "I": "1", "S": "5"})


def is_one(part):
    p = clean(part)
    if p is None:
        return None
    p = p.strip("*#;: ").strip()
    # consulate notes: "1014(U.S.)" is a US consulate deed; "(Brit.)", "(Jap.)" etc. are dropped
    us = re.search(r"\(\s*U\.?\s*S\.?\s*A?\.?\s*\)?", p)
    p = re.sub(r"\(.*?(\)|$)", "", p).strip("*#;:() ").strip()
    if not p or PLACEHOLDER.match(p):
        return None
    if us and re.fullmatch(r"\d+", p):
        return (f"USC{p}", "us_consulate")
    # OCR slips inside numbers: 26o6 -> 2606, 2l6l -> 2161, 17I5 -> 1715
    if re.fullmatch(r"[\doOlIS]+", p) and len(re.findall(r"\d", p)) >= 2:
        p = p.translate(OCR)
    if re.fullmatch(r"\d+", p):
        return (str(int(p)), "plain")
    m = re.fullmatch(r"late\s*(\d+)|(\d+)\s*late", p, re.I)
    if m:
        return (f"late{m[1] or m[2]}", "late")
    m = re.fullmatch(r"(?:U\.?\s*S\.?\s*C\.?|USC|U\.S\.)\s*(\d+)", p, re.I)
    if m:
        return (f"USC{m[1]}", "us_consulate")
    m = re.fullmatch(r"(\d+)\s*([A-Za-z])", p)
    if m:
        return (f"{m[1]}{m[2].upper()}", "child_letter")
    return (p, "other")


def is_deeds(raw):
    s = clean(raw)
    if s is None:
        return []
    out = []
    # lists of deeds: "290/1244", "236, 268", "349and350", "1052.1053", "1855 1884", "207A; 210"
    s = re.sub(r"(\d{2,})\.(\d{2,})", r"\1/\2", s)
    s = re.sub(r"(\d)\s+(?=\d)", r"\1/", s)
    s = re.sub(r"\s*\b(?:and|or)\b\s*|(?<=\d)(?:and|or)(?=\d)", "/", s, flags=re.I)
    for part in re.split(r"\s*[/,&;+]\s*", s):
        d = is_one(part)
        if d and d not in out:
            out.append(d)
    return out


# ── Genealogy ─────────────────────────────────────────────────────────────────
def owner_sets(g):
    """One entry per survey year: the sorted set of owners of the lot that year."""
    per_year = g.groupby("year")[OWNER_COL].apply(
        lambda s: " & ".join(sorted({str(x) for x in s.dropna()})) or "(unknown)")
    return per_year


def build(df, settlement, parse):
    df = df.copy()
    df["cadastre"] = df["cadastre"].map(clean)
    df = df[df["cadastre"].notna()]

    # deed links observed in the source
    links = []
    for i, (raw, cad) in enumerate(zip(df["consular_title"], df["cadastre"])):
        for deed_id, dtype in parse(raw):
            links.append((deed_id, dtype, cad))
    links = pd.DataFrame(links, columns=["deed_id_normalized", "deed_type", "cadastre"])
    deed_type = links.drop_duplicates("deed_id_normalized").set_index("deed_id_normalized")["deed_type"]
    pairs = links[["deed_id_normalized", "cadastre"]].drop_duplicates()

    # full history of each linked lot
    cols = ["year", "cadastre", OWNER_COL, "name_owner_as_in_source", "total_area_in_mu",
            "value_per_area_unit", "total_value", "consular_title", "District"]
    table = pairs.merge(df[cols], on="cadastre", how="left")
    table = table.sort_values(["deed_id_normalized", "cadastre", "year"]).reset_index(drop=True)

    # lot summary
    lot_rows = []
    for (deed, cad), g in table.groupby(["deed_id_normalized", "cadastre"], sort=False):
        owners = owner_sets(g)
        seq = [owners.iloc[0]] + [o for prev, o in zip(owners.iloc[:-1], owners.iloc[1:]) if o != prev]
        yr = g.groupby("year").agg(area=("total_area_in_mu", "first"),
                                   value=("value_per_area_unit", "first"))
        lot_rows.append({
            "deed_id_normalized": deed, "cadastre": cad,
            "first_year": int(owners.index.min()), "last_year": int(owners.index.max()),
            "n_surveys": len(owners),
            "owner_first": owners.iloc[0], "owner_last": owners.iloc[-1],
            "owner_sequence": " → ".join(seq), "n_owner_transfers": len(seq) - 1,
            "area_first": yr["area"].dropna().iloc[0] if yr["area"].notna().any() else None,
            "area_last": yr["area"].dropna().iloc[-1] if yr["area"].notna().any() else None,
            "value_first": yr["value"].dropna().iloc[0] if yr["value"].notna().any() else None,
            "value_last": yr["value"].dropna().iloc[-1] if yr["value"].notna().any() else None,
            "district": g["District"].mode().iloc[0] if g["District"].notna().any() else None,
        })
    lots = pd.DataFrame(lot_rows)

    def lot_key(c):
        try:
            return (0, int(c), c)
        except ValueError:
            return (1, 0, c)

    # deed summary
    deed_rows = []
    for deed, g in lots.groupby("deed_id_normalized", sort=False):
        lot_list = sorted(g["cadastre"], key=lot_key)
        transfers = int(g["n_owner_transfers"].sum())
        deed_rows.append({
            "deed_id_normalized": deed, "deed_type": deed_type[deed],
            "district": g["district"].mode().iloc[0] if g["district"].notna().any() else None,
            "n_lots": len(lot_list), "lots": ", ".join(lot_list),
            "first_year": int(g["first_year"].min()), "last_year": int(g["last_year"].max()),
            "n_owner_transfers": transfers,
            "is_split": len(lot_list) > 1, "is_transfer": transfers > 0,
        })
    deeds = pd.DataFrame(deed_rows)
    if settlement == "fc":
        deeds = deeds.drop(columns="district")
        lots = lots.drop(columns="district")
    table = table.drop(columns="District")
    return table, deeds, lots


def main():
    src = sys.argv[1] if len(sys.argv) > 1 else "Shanghai_cadastre_V5.xlsx"
    df = pd.read_excel(os.path.join(ROOT, src), dtype={"consular_title": str, "cadastre": str})
    df = df.rename(columns={"Onwnership_Status": "Ownership_Status"})
    for c in ("total_area_in_mu", "value_per_area_unit", "total_value"):
        df[c] = pd.to_numeric(df[c], errors="coerce")
    fc = fc_prepare(df[df["District"] == "French concession"])
    is_ = df[df["District"] != "French concession"]

    for name, part, parse in (("fc", fc, fc_deeds), ("is", is_, is_deeds)):
        table, deeds, lots = build(part, name, parse)
        table.to_csv(os.path.join(ROOT, f"{name}_genealogy_table.csv"), index=False)
        deeds.to_csv(os.path.join(ROOT, f"{name}_genealogy_deed_summary.csv"), index=False)
        lots.to_csv(os.path.join(ROOT, f"{name}_genealogy_lot_summary.csv"), index=False)
        cat = deeds.apply(lambda r: ("split+transfer" if r.is_transfer else "split only") if r.is_split
                          else ("transfer only" if r.is_transfer else "simple"), axis=1).value_counts()
        print(f"{name.upper()}: {len(deeds):,} deeds, {len(lots):,} deed-lot links, "
              f"{len(table):,} timeline rows | " + ", ".join(f"{k} {v:,}" for k, v in cat.items()))
        print("   types:", deeds["deed_type"].value_counts().to_dict())


if __name__ == "__main__":
    main()

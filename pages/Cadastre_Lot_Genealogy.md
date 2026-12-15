# Cadastre Lot Genealogy

French Concession

**The** `_2e` **entries are not just formatting variants. They are a second lot that has already split from the original deed by 1877**, with a _different owner_. Example: deed 22 (plain) → Adamson; deed 22_2e → Yates, M.T. — same deed number, two different people, two different lots. This confirms they belong in the genealogy as split-off child nodes, consistent with your decision.

**However, the** `L2`**/**`L3`**/**`L4` **suffix is structurally different.** `156 L2` does not mean deed 156 was subdivided — it means deed 156 registered in _Livret 2_ (a different French registration book). 54 base numbers appear both as plain integers and with an L-suffix, confirming these are two completely independent deeds that happen to share the same number. They should be treated as **independent roots**, not children of the plain deed.

Two tables saved. Here is what they contain and what the data reveals.

`fc_genealogy_deed_summary.csv` — one row per deed, with columns: deed ID, type, number of lots, list of cadastral lots, first/last year seen, total ownership transfers, and two boolean flags (`is_split`, `is_transfer`).

`fc_genealogy_lot_summary.csv` — one row per deed × cadastral lot, with the full owner sequence, area and value at first and last observation.

**Key findings from the FC genealogy**

Out of 3,485 usable deeds linked to 7,911 cadastral lots:

All three tables rebuilt and saved. The difference is striking — deed 59 now correctly shows **10 ownership transfers spanning 1880–1941** instead of 0 transfers over just 1880–1885. Deed 129 (the most complex with 6 lots) now shows 25 transfers across 60 years.

The overall picture also shifted meaningfully:

|Category          |Before fix|After fix|
|------------------|----------|---------|
|Splits + transfers|140       |267      |
|Splits only       |255       |128      |
|Transfers only    |582       |1,046    |
|Simple            |2,507     |2,041    |

Most of the complexity is concentrated in a minority of deeds. The 10 most complex deeds (by number of lots) are almost all first seen in **1880–1885**, suggesting the early expansion of the FC produced the most fragmented title deed lineages. Deed **#129** and **#59** each trace to 6 cadastral lots; deed **#29.63** (likely a data entry error for a real deed number — worth checking in the source) traces to 5 lots.

**Coverage — how much of the genealogy is reconstructible**

|Settlement              |Rows  |Deed present|Coverage|
|------------------------|------|------------|--------|
|International Settlement|38,717|23,636      |61%     |
|French Concession       |23,025|11,054      |48%     |

Coverage varies sharply by year. The key problem years are:

- **IS 1907** (0%), **IS 1916** (17%), **IS 1924** (0%): these three years are essentially blind — the title deed column was not populated. Genealogy reconstruction will have gaps spanning those survey cycles.
- **FC 1895, 1902, 1908** (0%): same problem for the FC.
- **IS 1900** (35%): the post-1899 extension year, many new lots without deeds yet recorded.
- Good coverage elsewhere: IS 1911, 1920, 1933 are all ≥99%; FC 1877, 1906 are 100%.

**Format consistency**

The IS is messier than the FC:

- ~20,400 plain integers — usable directly as deed IDs
- ~1,800 **compound entries** (slash-separated, e.g. `290/1244`, `111/156/188/193`) — these likely represent lots that straddle multiple original deeds, a genuine historical fact but requires a parsing decision
- ~770 entries **with letters** (e.g. `22B`, `487B`, `5B / 5C`) — suffix variants of parent deeds, interpretable as sub-deeds
- ~230 **placeholders** (`n.a.`, `…`) — genuinely unknown, treat as null
- ~400 **other** — need inspection

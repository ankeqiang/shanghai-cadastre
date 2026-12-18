# Data dictionary: Shanghai_cadastre_V5

`Shanghai_cadastre_V5.xlsx` (repository root) and `data/Shanghai_cadastre_V5.csv` (UTF-8, comma-separated) hold the same data: **79,713 rows**, one row per owner entry per lot per survey, for the International Settlement (1853–1933) and the French Concession (1869–1941).

A lot held by several owners has several rows in the same survey. A lot appears again in each survey in which it was assessed.

| Column | Type | Description |
|---|---|---|
| `name_owner_normalized` | text | Standardised owner name, used to group the same owner across surveys and spelling variants. |
| `name_owner_as_in_source` | text | Owner name as written in the ledger. |
| `Ownership_Status` | category | `Single_ownership`, `Pluri_ownership` (several named co-owners) or `Family_ownership`. |
| `Ownership_Type` | category | `Individual`, `Company` or `Institution`. Filled for 25,608 rows. |
| `Owner_Nationality` | category | `Chinese`, `Japanese` or `Other`. |
| `Gender` | category | `Female` where the source indicates it (1,319 rows); blank otherwise. |
| `Title_in_Source` | text | Title given in the ledger (Mrs., Miss, Sir, Reverend …). |
| `name_id` | text | Earlier owner identifier from the source tables (e.g. `0000286C`). Partial. |
| `year` | integer | Year of the assessment survey. |
| `cadastre` | text | Cadastral (municipal) lot number in that survey. Can include letters (e.g. `1111A`). |
| `lot_id` | number | Sub-lot identifier where the ledger gives one (744 rows). |
| `total_area_in_mu` | number | Area of the lot in mu (mow). From 1890 the SMC mow is 7,260 sq ft (about 674.5 m²). |
| `value_per_area_unit` | number | Assessed value per mu, in taels (Haiguan or Customs taels, the Council's unit of account). |
| `total_value` | number | Total assessed value of the lot, in taels. |
| `consular_lot_identifier` | text | Consular lot number(s) of the title deed(s). Several numbers are separated by commas. |
| `consular_title` | text | Title-deed (daoqi) number(s) as written in the ledger. |
| `District` | category | International Settlement: `Central`, `Northern`, `Western`, `Eastern` (from 1899), `Hongkew` (before 1899). French Concession: `French concession`. |
| `District_id` | code | District code (e.g. `ICA`, `IWB`, `IHA`). |
| `import_files` | text | Label of the transcription table the row came from (e.g. `IS_1930_Central-v2`). |
| `source` | text | Printed source: the land assessment schedule and year. |
| `lot_notes` | text | Notes in the ledger, e.g. "Outside survey", "Part of 83". |
| `consulate` | text | Consulate that registered the title deed. |
| `heurist_owner_id` | integer | ID of the Legal owner record in the Heurist database. |
| `heurist_owner_name` | text | Name of that Legal owner record in Heurist. |

## Surveys used in the JHG article

The International Settlement surveys of 1903, 1907, 1911, 1916, 1920, 1924, 1930 and 1933 cover all four districts and record area and value for every lot: 36,691 rows. Before 1903 the series is partial (1899: Central and Hongkew; 1900: Western, Northern and Eastern).

## Known limits

- The database totals fall short of the official totals published in the Feetham Report (1931), notably for the Western District (13–18 per cent short in value, 1907–1920). In 1930 the settlement total is Tls 577.4 million in the database, against 597.2 million in Feetham.
- `cadastre` numbers are unique only within a district and survey.
- Cleaning, standardisation and the Heurist import are documented in `docs/Heurist_cadastre_methodological_note_2026-12.md`.

## `data/deed_lot_matches.csv`

991 British title deeds (Cai Yutian, *Shanghai daoqi*, 2005), dated from 1899, matched to lots in the 1903–1916 ledgers by deed number, keeping only matches whose areas agree within 5 per cent and whose deed records a price. One row per deed, matched to the nearest survey.

| Column | Description |
|---|---|
| `deed_number` | British consular title-deed number. |
| `deed_year` | Year of the deed. |
| `deed_consulate` | Consulate of registration. |
| `ledger_year`, `district`, `cadastre_lot` | The matched lot in the land assessment ledger. |
| `matched_on` | Ledger field the deed number was found in (`consular_title` or `consular_lot_identifier`). |
| `area_ratio_ledger_to_deed` | Ledger area divided by deed area. |
| `area_within_5pct` | True when the two areas agree within 5 per cent. |

# Shanghai Cadastre Database: restructuring, cleaning and import (5–6 December 2026, updated 17 December 2026)

This note records the work done on the Heurist database `Shanghai_Cadastre_Database` and on the source dataset `Shanghai_cadastre_V4.xlsx`. The aims were:
- make the import of lots and ownership possible;
- remove duplicate owners;
- correct errors found in the source tables.

All changes to the database were made through the Heurist API. Before each step, backups of the database structure and of the records were taken. Each step that deleted or merged data was reviewed and approved by the project's author first.

## 1. Diagnosis: why the import failed

The database has four record types for the cadastral data: **Lot**, **Lot property** (area and value of a lot in a given survey), **Legal owner** and **Ownership**. Only the Legal owner records had been loaded. Each attempt to link owners and lots through Ownership failed at the last step.

The causes were structural:

- **Ownership was defined as a "child" record of two parents.** The same field (`ownership`) pointed from both Lot and Legal owner to Ownership, with "create child record" switched on. In Heurist a child record has exactly one parent. Linking an Ownership to a lot and to an owner therefore either re-assigned its parent or failed.
- **The links accepted only one value.** An owner could have only one ownership, and a lot only one across all surveys.
- **The links pointed the wrong way.** Ownership pointed to Lot but not to Legal owner. Owners could only be attached afterwards, by re-importing the owner records with Ownership IDs, which is the reverse of a normal import.
- **Survey-specific facts were stored on the person.** These were the ownership status (single, plural or family) and the import file of each survey.

## 2. Changes to the database structure

Ownership was redefined as the record that links a lot and an owner (or several co-owners) in a given survey:

- Ownership gained a repeatable `legal owner(s)` link, one value per co-owner.
- Ownership gained `Ownership Status`, `consular title` and `consular lot identifier`.
- Ownership gained a link to the `lot property` from the same ledger entry.
- The child-record field `ownership` was removed from Lot and Legal owner. Their ownerships are shown through Heurist's reverse links.
- The consular title and consular lot number were moved from Lot to Ownership, because they change over time: 5,354 lots have more than one title-deed number across surveys.
- Lot property gained a `notes` field for ledger notes. Examples: "Valeur foncière de 1924 par mow", "Part of 83".
- The survey-specific fields were removed from Legal owner.

The import order is now:
1. Legal owner
2. Lot
3. Lot property
4. Ownership

Each record points only to records created before it.

## 3. Cleaning the Legal owner records

The 34,631 Legal owner records combined two kinds of entry:
- a master list of names (11,553 records);
- one copy of each name per survey file (23,078 records). Some names were also repeated within a single file, one record per lot held.

The cleaning, reviewed name by name in spreadsheets:

- **One record per name.**
  - The master record was kept and the survey copies were deleted.
  - Owner type, nationality, title and gender were taken from the survey copies and written onto the kept record. Where the copies disagreed (74 names), the author decided.
  - The survey-specific information belongs to Ownership and was re-imported from the source tables (section 7).
- **Near-duplicate spellings.**
  - 181 groups of names were identified by ignoring case, accents, punctuation, word order and company suffixes. The author decided, group by group, which to merge.
  - A further 18 pairs differed only in punctuation, mostly the apostrophe of aspirated romanisations (e.g. *Fou Seng T'ai* / *Fou Seng Tai*). All were merged after review.
  - In every merge, the discarded spelling was kept as a variant (`name(s) as recorded in source`), so that later imports still match it.
- **The "Mrs." rule.** A name with "Mrs." is kept separate from the same name without it. "Mrs." may mark ownership by a woman in her own right, often as a widow. Example: *Burkill, C.C.L.* holds lot 193 in 1916–1924, and *Burkill, Mrs. C. C. L.* holds the same lot in 1930–1933.

Result: 11,410 Legal owner records.

## 4. The 1930 and 1933 surveys

The source tables include two sets of files for the International Settlement around 1930. They looked like two versions of the 1930 survey, but they are two different surveys:

- The files `DB_IS_1930_Eastern`, `DB_IS_1930_North` and `DB_IS_1930_Western` actually contain the **1933** Land Assessment Schedule. Their year column, their source and their lots and values match the 1933 files almost entirely, so they are copies.
- The genuine 1930 data for those three districts survived only in the V4 dataset, under the labels `-V1`/`-v1`.
- Compared lot by lot, the two surveys share most lot numbers, but almost every lot was revalued and about one in five changed owner.
- Only `DB_IS_1930_Central` is a genuine 1930 table among the local files. The version used in December 2026 was incomplete: values had been entered only for owners A to C (211 of 856 entries). It was replaced by the complete table on 17 December 2026 (section 8).

The genuine 1930 Eastern, North and Western tables were rebuilt from V4 in the DB_IS column layout (folder `IS_1930_genuine_from_V4/`). To check the method, a 1933 table was rebuilt the same way and compared with the original file.

## 5. Corrections to the V4 dataset

- **Standardised owner names.**
  - 374 rows were found where the standardised name shares no word with the name as written in the source. Most of these are legitimate spelling corrections.
  - 36 rows assigned a lot to the wrong owner, for example the East Asia Industrial Company's lots standardised as *Luthy, C.*, and Ho Hong Bank lots as the Hongkong and Shanghai Banking Corporation. These were corrected after review, and their now-invalid `name_id` was cleared.
  - Five owners created by these corrections were added to Heurist.
- **Import label for 1907.** All 3,523 rows of the 1907 survey carried the label `IS_1903_V3`. They were relabelled `DB_IS_1907-V1`.
- **Nationality.** *Ebara, K.* was recorded as Japanese.

## 6. Effect on the published analysis

The V5 analysis scripts were re-run on the corrected data. Running them on the uncorrected file first reproduced the earlier results exactly, so the differences come from the corrections alone.

- Values, growth rates and the repeat-valuation index are unchanged.
- The figures for concentration of ownership moved slightly, by at most 0.6 percentage points:

| Year | Registered owners | Holders of ≥100 mu: share of area (%) | Holders of ≥200 mu excl. lawyers and agents (%) |
|---|---|---|---|
| 1920 | 748 → 749 | 61.1 | 28.3 |
| 1924 | 689 → 691 | 66.8 → 66.2 | 32.7 |
| 1933 | 609 → 613 | 71.8 → 71.2 | 44.0 → 43.9 |

The manuscript (V6) was updated with tracked changes.

## 7. Import of lots, lot properties and ownership

The source was `Shanghai_cadastre_V4.xlsx`: 79,785 ledger entries, 1853–1941, for the International Settlement and the French Concession. The International Settlement part was replaced by the corrected file.

- **Lot.** One record per settlement, district and cadastral number: 16,629 lots.
  - Identifier: `IS-<District>-<number>` or `FC-<number>`.
  - Lots are not linked across renumbering, splits or mergers. That remains to be done.
- **Lot property.** One record per ledger entry with a lot number (78,617), giving area, value per mu, total value, year, source and notes.
  - Where a lot was divided among several owners in the same survey (1,007 lot-years), each part keeps its own record, so no area or value is lost.
- **Ownership.** One record per ledger entry (79,785), linking:
  - the lot;
  - the owner;
  - the Lot property of the same entry.
  
  It also records the name as written, the year, the ownership status, the title-deed number and the source.
  - The 1,168 entries without a lot number are imported as Ownership records without a lot: International Settlement 1853 and 1864, and French Concession 1877.
- **Owner matching.** 76,513 entries match a Legal owner by name, 3,250 through a merged spelling, and 21 after ignoring punctuation. The one remaining entry was linked by hand after review: *Duncan, Mc Neill and Jones*, French Concession lot 37, 1934.

The import was run through the Heurist API with a script that can resume if interrupted.

The result was checked against the database (figures as of 6 December 2026, before the 1930 Central update in section 8):
- 16,629 Lots, 78,617 Lot properties and 79,785 Ownerships.
- Every Lot property has its Lot as parent, and every Lot lists its Lot properties.
- Every Ownership is linked to an existing owner.
- Every Ownership with a lot number is linked to its Lot and to its own Lot property.

## 8. Re-entry of the 1930 Central survey (17 December 2026)

The 1930 Central table used so far was incomplete. All entries were listed, but values had been entered only for owners A to C (211 valued entries, ending with *Cushny*). From *Dallas* onward the value columns were empty. As a result the 1930 Central median rested on about 470 of the district's 2,137 mu.

A complete table (`DB_IS_1930_Central.xls`, with a value for every lot) replaced it:

- **Names.** Every name in the new table was standardised against `name_owner_normalized` in `Shanghai_cadastre_V5.xlsx` and reviewed by the author (`IS_1930_Central_name_review_2026-12-17.xlsx`). One owner is new: *Taylor, C. S.*
- **V5 dataset.** The 856 old 1930 Central rows (import label `IS_1930_Central`) were removed and replaced by 784 new rows, all valued, on 780 lots (import label `IS_1930_Central-v2`). Total: 1,965.7 mu, 214.8 million taels. V5 now has 79,713 rows. The previous file is kept as `Cadastre_Paper/Shanghai_cadastre_V5_backup_2026-12-17_before_1930_Central.xlsx`.
- **Heurist.** The 856 old Ownership records and their Lot property records were deleted. Then one Legal owner, 784 Lot properties and 784 Ownerships were imported. No new Lot was needed: all 780 lot numbers already existed. The import log records the Heurist ID of every new record. The old records were saved before deletion (`Heurist_backup_2026-12-05/IS_1930_Central_before_reimport_2026-12-17.json`).
- **Figures.** Figures 1–3 of the manuscript were redrawn from the updated V5 (`Cadastre_Paper/JHG_V6_Figures_1-3.R`).

After this update the database holds 16,629 Lots, 78,545 Lot properties and 79,713 Ownerships.

The concentration figures in section 6 cover 1920, 1924 and 1933 and are not affected.

## 9. Open questions

- Linking lots across renumbering, subdivision and merger.
- Whether the remaining name variants, especially Chinese names in different romanisations, refer to the same owners.
- The value of `Owner Type` for joint holdings (stored as a single "owner").

## Files

In this repository, `Shanghai_cadastre_V5.xlsx` is the dataset as imported into Heurist (79,713 rows since the 1930 Central update of 17 December 2026). It has the V4 columns plus two more: the Heurist ID and the Heurist name of the Legal owner each entry is linked to (`heurist_owner_id`, `heurist_owner_name`).

Working files are kept in the folder `Cadastre/`, Dropbox:

| File | Content |
|---|---|
| `Heurist_backup_2026-12-05/` | database structure before and after each change; Legal owner records before deletion; merge and correction logs; scripts |
| `Legal_owner_dedup_proposal_2026-12-05.xlsx`, `Legal_owner_pending_2026-12-06.xlsx`, `Legal_owner_punctuation_pairs_2026-12-06.xlsx` | reviewed decisions on owner records |
| `V4_name_mismatch_check_2026-12-06.xlsx`, `V4_name_corrections_applied_2026-12-06.xlsx` | reviewed name check and the corrections applied |
| `IS_1930_genuine_from_V4/` | rebuilt 1930 tables for the Eastern, North and Western districts |
| `Cadastre_Paper/Shanghai_cadastre_V4_IS_backup_2026-12-06*.xlsx` | V4 (International Settlement) before corrections |
| `Cadastre_Paper/V5_analysis/V5_rerun_2026-12-06/` | re-run results and summary |
| `Cadastre_Paper/IS_1930_Central_name_review_2026-12-17.xlsx`, `Cadastre_Paper/DB_IS_1930_Central_standardized_2026-12-17.xlsx` | name review and standardised complete 1930 Central table |
| `Cadastre_Paper/Heurist_import_IS_1930_Central_2026-12-17/` | 1930 Central import files and import log |
| `Cadastre_Paper/Shanghai_cadastre_V5_backup_2026-12-17_before_1930_Central.xlsx` | V5 before the 1930 Central update |

This repository contains a Streamlit-based data explorer for the Shanghai Foreign Settlements Cadastre dataset, covering land surveys conducted by the Shanghai Municipal Council (International Settlement) and the French Municipal Council (French Concession) between 1853 and 1941. The dataset (`Shanghai_cadastre_V5.xlsx`, 79,713 ledger entries) records cadastral lot numbers, owner names, land area (in mu), assessed value per mu, and total value (in Customs Tael), along with ownership status, nationality, and district. The dashboard allows filtering and visualisation across all survey years and both settlements.

## Web explorer (GitHub Pages)

A static version of the explorer, which runs in any browser with no installation, lives in `docs/`:

- `docs/index.html`: the explorer page (filters, summary figures, charts, table, CSV download)
- `docs/data/cadastre.json`: the data, exported from `Shanghai_cadastre_V5.xlsx`
- `docs/Heurist_cadastre_methodological_note_2026-12.md`: how the dataset was cleaned and imported into the Heurist database

After changing the spreadsheet, rebuild the data file and commit it:

```
python scripts/build_site_data.py
```

GitHub Pages serves the site from the `docs/` folder of the `main` branch.

## Title deed genealogy

The pages in `pages/` (French Concession and International Settlement) show how cadastral lots descend from title deeds. They read six CSV files in the repository root (`fc_genealogy_*.csv`, `is_genealogy_*.csv`), built from `Shanghai_cadastre_V5.xlsx` by:

```
python scripts/build_genealogy.py
```

The method is described at the top of `scripts/build_genealogy.py` and in `pages/Cadastre_Lot_Genealogy.md`.

The web explorer has a genealogy page too (`docs/genealogy.html`). After rebuilding the genealogy CSV files, refresh the site data with `python scripts/build_site_data.py`.

## Data updates

- **17 December 2026.** The 1930 Central District survey was re-entered from the complete Land Assessment Schedule. The earlier table had values only for owners A to C. Its 856 rows were replaced by 784 rows, all valued, on 780 lots (import label `IS_1930_Central-v2`). The site data and genealogy files were rebuilt from the updated spreadsheet, and the same rows were re-imported into Heurist. `Shanghai_cadastre_norm.xlsx`, an older copy of the dataset, was removed. Details are in section 8 of the methodological note.

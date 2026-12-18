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

## Data

- `Shanghai_cadastre_V5.xlsx` and `data/Shanghai_cadastre_V5.csv`: the full dataset (79,713 rows), as Excel and as UTF-8 CSV. Columns are described in `docs/data_dictionary.md`.
- `data/sources/DB_IS_1930_Central.xls`: the complete transcription of the 1930 Central District Land Assessment Schedule, re-entered in December 2026.
- `data/deed_lot_matches.csv`: 991 British title deeds matched to ledger lots by deed number and area. The deeds are published in Cai Yutian 蔡育天, ed., *Shanghai daoqi* 上海道契 (2005); only the matches are given here.

## The JHG article

Henriot, Christian and Mou Zhenyu, "The Fiscal Geography of a Treaty Port: Cadastral Valuation in Shanghai's International Settlement, 1903–1933", submitted to the *Journal of Historical Geography*. The folder `paper/` holds everything needed to reproduce its figures, tables and maps from `Shanghai_cadastre_V5.xlsx`.

- `paper/scripts/R/JHG_V6_Figures_1-3.R`: Figures 1–3 (median value per mu, interquartile range and assessed area by district, 1903–1933). The plotted numbers are in `paper/figures/Figures1-3_data.csv`.
- `paper/scripts/python/`: the analyses, numbered in the order they run.
  - `01_tables.py`: survey and district statistics (Tables 1, 2 and 4).
  - `02_concentration.py`: repeat-valuation index (Table 3) and concentration of ownership (Table 5).
  - `03_nominees.py`: nominee holders (lawyers and agents) and the sensitivity of concentration to them.
  - `04_deed_match.py`, `05_price_vs_assessment.py`: title deeds matched to the ledgers, and sale prices compared with assessed values.
  - `07`–`12`: map data (join tables, styles, `V5_maps.gpkg`, Map 1 layers).
  - `13`–`15`: inventory and reorganisation of the cadastral GIS layers.
  - `make_V6_tables.py`, `write_V6_tables_docx.py`: format Tables 1–5.
  - Each script takes its input and output paths as arguments; see the first lines of each file.
- `paper/tables/V6_Tables_1-5.xlsx`: Tables 1–5 of the article.

Run the R script with `src_file` set to `Shanghai_cadastre_V5.xlsx`. It needs the R packages `readxl`, `dplyr`, `tidyr`, `ggplot2` and `scales`.

## Maps and GIS layers

`gis/` contains the QGIS projects for Maps 1–4 of the article, their PNG exports, and every layer they use. Open a `.qgz` file in QGIS (the projects were saved with QGIS 4.2); all paths are relative. One hidden layer, `walled_city_gates`, is not included; if QGIS asks about it, remove it.

| Folder or file | Content |
|---|---|
| `Map1_reference/` | Map 1: districts, streets, waterways and landmarks. |
| `Map2/`, `Map3_1933/` | Maps 2 and 3: assessed value per mu in 1903 and 1933, on a common 7-class scale. |
| `Map4_value_change/` | Map 4: change in value per mu on revalued lots, 1920–1933. |
| `V5_maps/V5_maps.gpkg` | Lots for each survey from 1903 to 1933 with their values (`lots_1903` … `lots_1933`), the 1920–1933 change layer, districts (1933), streets (1939) and water. EPSG:32651 (UTM 51N). |
| `GIS_layers/` | Base layers: streets of 1939, the water network, and the outlines of the foreign settlements. |
| `places.gpkg`, `racecourse.gpkg`, `Map_annotations.gpkg` | Landmarks, the Racecourse, and the patterns marked on Map 4. |
| `styles/` | QGIS styles for the value and change classes. |

The lot outlines for all surveys from 1855 to 1941, and the scans of the original cadastral maps, are deposited on Zenodo: *Shanghai Cadastre: land registers and GIS layers of the International Settlement and French Concession, 1855–1941*, [doi:10.5281/zenodo.25393445](https://doi.org/10.5281/zenodo.25393445).

## Licence and citation

The data are released under CC BY 4.0 (`LICENSE-DATA.md`) and the code under the MIT licence (`LICENSE`). Please cite the dataset as given in `CITATION.cff`, and the article.

## Data updates

- **17 December 2026.** The 1930 Central District survey was re-entered from the complete Land Assessment Schedule. The earlier table had values only for owners A to C. Its 856 rows were replaced by 784 rows, all valued, on 780 lots (import label `IS_1930_Central-v2`). The site data and genealogy files were rebuilt from the updated spreadsheet, and the same rows were re-imported into Heurist. `Shanghai_cadastre_norm.xlsx`, an older copy of the dataset, was removed. Details are in section 8 of the methodological note.
- **18 December 2026.** Added the materials of the JHG article (`paper/`), the QGIS map projects and layers (`gis/`), a CSV copy of the dataset, the 1930 Central source transcription and the title deed matches (`data/`), a data dictionary, licences (MIT for code, CC BY 4.0 for data) and `CITATION.cff`.

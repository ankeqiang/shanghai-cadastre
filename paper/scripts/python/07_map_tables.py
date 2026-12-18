"""Join tables for the V5 maps (QGIS): common value classes per survey and 1920-1933 change per lot.
usage: python -I 07_map_tables.py <Shanghai_cadastre_V4_IS.xlsx> <outdir>"""
import sys, os, re
import pandas as pd, numpy as np
SRC, OUT = sys.argv[1], sys.argv[2]; os.makedirs(OUT, exist_ok=True)
YEARS = [1903, 1907, 1911, 1916, 1920, 1924, 1930, 1933]
df = pd.read_excel(SRC)
df = df[df.year.isin(YEARS) & df.District.isin(['Central', 'Northern', 'Western', 'Eastern'])].copy()
df['lot_key'] = df.cadastre.astype(str).str.strip().str.upper().str.replace(r'\.0$', '', regex=True)

# common absolute classes (log steps, same as Figure 1 axis), taels per mu
BREAKS = [0, 2000, 5000, 10000, 20000, 50000, 100000, np.inf]
LABELS = ['< 2,000', '2,000–4,999', '5,000–9,999', '10,000–19,999', '20,000–49,999', '50,000–99,999', '≥ 100,000']
# lot-level table: aggregate duplicated lot rows (pluri-ownership) to one record per year/district/lot
g = df.groupby(['year', 'District', 'lot_key']).agg(area_mu=('total_area_in_mu', 'sum'), value_mu=('value_per_area_unit', 'max'),
                                                    total_value=('total_value', 'sum'), n_rows=('lot_key', 'size')).reset_index()
g['value_class'] = pd.cut(g.value_mu, BREAKS, labels=range(1, 8), right=False).astype('Int64')
g['value_class_label'] = g.value_class.map(dict(zip(range(1, 8), LABELS)))
med = g.groupby('year').value_mu.median()
g['rel_to_settlement_median'] = (g.value_mu / g.year.map(med)).round(2)
for y in YEARS:
    g[g.year == y].to_csv(os.path.join(OUT, f'lots_{y}.csv'), index=False)

# change 1920-1933 on lots of unchanged area (+-2 %)
a = g[g.year == 1920].set_index(['District', 'lot_key']); b = g[g.year == 1933].set_index(['District', 'lot_key'])
m = a[['area_mu', 'value_mu']].join(b[['area_mu', 'value_mu']], lsuffix='_1920', rsuffix='_1933', how='outer')
same = (m.area_mu_1933 / m.area_mu_1920 - 1).abs() < 0.02
m['annual_change_pct'] = np.where(same & (m.value_mu_1920 > 0), 100 * ((m.value_mu_1933 / m.value_mu_1920) ** (1 / 13) - 1), np.nan)
m['annual_change_pct_any'] = np.where(m.value_mu_1920.gt(0) & m.value_mu_1933.gt(0), 100 * ((m.value_mu_1933 / m.value_mu_1920) ** (1 / 13) - 1), np.nan)
m['same_area'] = same.astype(int)
CB = [-np.inf, 5, 10, 15, 20, np.inf]; CL = ['< 5 %', '5–9.9 %', '10–14.9 %', '15–19.9 %', '≥ 20 %']
m['change_class'] = pd.cut(m.annual_change_pct_any, CB, labels=range(1, 6), right=False).astype('Int64')
m['change_class_label'] = m.change_class.map(dict(zip(range(1, 6), CL)))
m['status'] = np.select([m.annual_change_pct.notna(), m.area_mu_1933.notna() & m.area_mu_1920.isna(), m.area_mu_1920.notna() & m.area_mu_1933.isna()],
                        ['revalued, same area', 'new or renumbered by 1933', 'absent in 1933 (merged/subdivided)'], 'area changed')
m.reset_index().round(3).to_csv(os.path.join(OUT, 'change_1920_1933.csv'), index=False)

# summaries for the plan
pd.set_option('display.width', 200)
print('value classes, share of lots (%) by year')
print((pd.crosstab(g.year, g.value_class_label, normalize='index') * 100).round(1)[LABELS].to_string())
print(m.status.value_counts().to_string()); print('lots with change value (any area):', m.annual_change_pct_any.notna().sum())
print('change classes (revalued lots) by district (%)')
r = m[m.annual_change_pct.notna()].reset_index()
print((pd.crosstab(r.District, r.change_class_label, normalize='index') * 100).round(1)[CL].to_string())

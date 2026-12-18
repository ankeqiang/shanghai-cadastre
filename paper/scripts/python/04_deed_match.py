"""Match British title deeds (Cai Yutian, Shanghai daoqi) to SMC assessment ledgers via deed number + area check."""
import pandas as pd, numpy as np, sys
P, DEEDS, OUT = sys.argv[1], sys.argv[2], sys.argv[3]
c = pd.read_excel(P); c = c[c.year.isin([1903, 1907, 1911, 1916]) & c.District.isin(['Central','Northern','Western','Eastern'])]
d = pd.read_excel(DEEDS); d['Y'] = pd.to_numeric(d.YEAR, errors='coerce'); d = d[d.Y >= 1899].copy()
d['deed'] = pd.to_numeric(d['CONSTIT (deed)'], errors='coerce'); d['area'] = pd.to_numeric(d.AREA, errors='coerce')
d['price'] = pd.to_numeric(d.TOTALVAL, errors='coerce')
def num(s): return pd.to_numeric(s.astype(str).str.extract(r'(\d+)')[0], errors='coerce')
res = []
for fld in ['consular_title', 'consular_lot_identifier']:
    cc = c.assign(deed=num(c[fld])).dropna(subset=['deed'])
    m = d.merge(cc[['year','District','cadastre','deed','total_area_in_mu','value_per_area_unit']], on='deed')
    m['area_ratio'] = m.total_area_in_mu/m.area
    m['ok'] = (m.area_ratio - 1).abs() < 0.05
    m['field'] = fld; res.append(m)
    print(fld, 'raw matches', len(m), 'area-consistent', m.ok.sum(), 'distinct deeds ok', m[m.ok].deed.nunique())
m = pd.concat(res); m = m[m.ok & m.price.gt(0) & m.area.gt(0)].copy()
m['gap'] = (m.year - m.Y).abs()
m = m.sort_values('gap').drop_duplicates('deed')  # nearest survey per deed
m['price_mu'] = m.price/m.area
print(m.T_currency.value_counts().to_dict())
print(m.groupby('gap').size().to_dict())
m.to_excel(OUT, index=False)

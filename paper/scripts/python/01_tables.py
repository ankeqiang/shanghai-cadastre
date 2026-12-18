"""Eight-survey tables for V5 (International Settlement, 1903-1933)."""
import pandas as pd, numpy as np, sys
SRC = sys.argv[1]; OUT = sys.argv[2]
YEARS = [1903, 1907, 1911, 1916, 1920, 1924, 1930, 1933]
df = pd.read_excel(SRC)
df = df[df.year.isin(YEARS) & df.District.isin(['Central','Northern','Western','Eastern'])].copy()

def stats(g):
    v = g.value_per_area_unit.dropna(); a = g.total_area_in_mu
    gv = g.dropna(subset=['value_per_area_unit'])
    return pd.Series({
        'lots': len(g), 'lots_with_value': len(gv),
        'area_mu': a.sum(),
        'median_value_mu': v.median(), 'mean_value_mu': v.mean(),
        'q1': v.quantile(.25), 'q3': v.quantile(.75), 'iqr': v.quantile(.75)-v.quantile(.25),
        'area_weighted_value_mu': gv.total_value.sum()/gv.total_area_in_mu.sum(),
        'total_value': g.total_value.sum(),
        'mean_lot_mu': a.mean(), 'median_lot_mu': a.median(),
    })

sett = df.groupby('year').apply(stats)
dist = df.groupby(['year','District']).apply(stats)
tot = dist.groupby(level=0)[['area_mu','total_value']].transform('sum')
dist['area_share_pct'] = 100*dist.area_mu/tot.area_mu
dist['value_share_pct'] = 100*dist.total_value/tot.total_value
# value per mu ratio relative to settlement (fiscal burden intensity)
dist['burden_index'] = dist.value_share_pct/dist.area_share_pct

def cagr(s):
    out = {}
    ys = list(s.index)
    for a, b in zip(ys[:-1], ys[1:]):
        out[f'{a}-{b}'] = (s[b]/s[a])**(1/(b-a))-1
    return pd.Series(out)
growth = {'Settlement': cagr(sett.median_value_mu)}
for d in ['Central','Northern','Western','Eastern']:
    growth[d] = cagr(dist.xs(d, level='District').median_value_mu)
growth = pd.DataFrame(growth)*100

with pd.ExcelWriter(OUT) as w:
    sett.round(2).to_excel(w, 'settlement')
    dist.round(2).to_excel(w, 'district')
    growth.round(1).to_excel(w, 'median_growth_pct_per_yr')
pd.set_option('display.width', 250)
print(sett[['lots','lots_with_value','area_mu','median_value_mu','area_weighted_value_mu','iqr','total_value','mean_lot_mu','median_lot_mu']].round(1).to_string())
print(dist[['lots','area_mu','median_value_mu','iqr','area_share_pct','value_share_pct','burden_index','mean_lot_mu']].round(1).to_string())
print(growth.round(1).to_string())

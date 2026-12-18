"""Repeat-valuation index, ownership concentration, nominee candidates."""
import pandas as pd, numpy as np, sys, re
SRC, OUT = sys.argv[1], sys.argv[2]
YEARS = [1903, 1907, 1911, 1916, 1920, 1924, 1930, 1933]
df = pd.read_excel(SRC)
df = df[df.year.isin(YEARS) & df.District.isin(['Central','Northern','Western','Eastern'])].copy()
df['owner'] = df.name_owner_normalized.fillna(df.name_owner_as_in_source).str.strip()

# --- repeat-valuation index: same District + cadastral lot + same area (+-2%) in consecutive surveys
rv = []
for a, b in zip(YEARS[:-1], YEARS[1:]):
    A = df[df.year == a].groupby(['District','cadastre']).agg(va=('value_per_area_unit','mean'), aa=('total_area_in_mu','sum'))
    B = df[df.year == b].groupby(['District','cadastre']).agg(vb=('value_per_area_unit','mean'), ab=('total_area_in_mu','sum'))
    m = A.join(B, how='inner').dropna()
    m = m[(m.aa > 0) & ((m.ab/m.aa - 1).abs() < .02) & (m.va > 0) & (m.vb > 0)]
    m['lr'] = np.log(m.vb/m.va)
    for d, g in [('Settlement', m)] + [(d, m.xs(d, level=0)) for d in ['Central','Northern','Western','Eastern']]:
        rv.append({'interval': f'{a}-{b}', 'district': d, 'matched_lots': len(g),
                   'median_change_pct': 100*(np.exp(g.lr.median())-1),
                   'annual_pct': 100*(np.exp(g.lr.median()/(b-a))-1),
                   'share_lots_falling_pct': 100*(g.lr < 0).mean()})
rv = pd.DataFrame(rv)

# --- concentration by registered name
conc = []
for y in YEARS:
    g = df[df.year == y].groupby('owner').agg(area=('total_area_in_mu','sum'), value=('total_value','sum'), lots=('cadastre','size'))
    T = g.area.sum()
    row = {'year': y, 'owners': len(g)}
    for t in [50, 100, 200]:
        s = g[g.area >= t]; row[f'n_ge{t}'] = len(s); row[f'share_area_ge{t}'] = 100*s.area.sum()/T
    gs = g.area.sort_values(ascending=False)
    row['top10_share_area'] = 100*gs.head(10).sum()/T
    row['top10_share_value'] = 100*g.value.sort_values(ascending=False).head(10).sum()/g.value.sum()
    conc.append(row)
conc = pd.DataFrame(conc)

# --- nominee candidates: legal/agency vocabulary or known names, plus large multi-lot holders
pat = re.compile(r'platt|stokes|macleod|teesdale|lawyer|solicitor|barrister|attorney|trustee|agent|nominee|& ?co\b|legal|law', re.I)
cand = df[df.owner.fillna('').str.contains(pat)].groupby('owner').agg(
    years=('year', lambda s: ','.join(map(str, sorted(set(s))))), lots=('cadastre','size'),
    max_area_in_a_year=('total_area_in_mu', 'sum'), types=('Ownership_Type', lambda s: ','.join(sorted(set(s.dropna())))))
big = df.groupby(['year','owner']).agg(area=('total_area_in_mu','sum'), lots=('cadastre','size'), mean_lot=('total_area_in_mu','mean'),
                                       otype=('Ownership_Type', lambda s: ','.join(sorted(set(s.dropna()))))).reset_index()
big = big[big.area >= 50].sort_values(['year','area'], ascending=[True, False])

with pd.ExcelWriter(OUT) as w:
    rv.round(1).to_excel(w, sheet_name='repeat_valuation', index=False)
    conc.round(1).to_excel(w, sheet_name='concentration', index=False)
    big.round(1).to_excel(w, sheet_name='holders_ge50mu', index=False)
    cand.sort_values('lots', ascending=False).round(1).to_excel(w, sheet_name='nominee_keyword_hits')
pd.set_option('display.width', 250)
print(rv[rv.district=='Settlement'].round(1).to_string(index=False))
print(rv.pivot(index='interval', columns='district', values='annual_pct').round(1).to_string())
print(conc.round(1).to_string(index=False))
print(big[big.year.isin([1903,1933])].head(70).round(1).to_string(index=False))

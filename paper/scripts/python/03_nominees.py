"""Nominee candidate list and concentration sensitivity."""
import pandas as pd, numpy as np, sys
SRC, OUT = sys.argv[1], sys.argv[2]
YEARS = [1903, 1907, 1911, 1916, 1920, 1924, 1930, 1933]
df = pd.read_excel(SRC)
df = df[df.year.isin(YEARS) & df.District.isin(['Central','Northern','Western','Eastern'])].copy()
df['owner'] = df.name_owner_normalized.fillna(df.name_owner_as_in_source).str.strip()
g = df.groupby(['year','owner']).agg(area=('total_area_in_mu','sum'), lots=('cadastre','size'),
        mean_lot=('total_area_in_mu','mean'), otype=('Ownership_Type', lambda s: ','.join(sorted(set(s.dropna())))),
        status=('Ownership_Status', lambda s: ','.join(sorted(set(s.dropna()))))).reset_index()
# candidate rule: in some year holds >=40 lots with mean lot < 6 mu, and is not an Institution
rule = g[(g.lots >= 40) & (g.mean_lot < 6) & (~g.otype.str.contains('Institution'))]
known = g[g.owner.str.contains(r'Platt|Stokes|Macleod|Teesdale', case=False, regex=True)]
names = sorted(set(rule.owner) | set(known.owner))
summ = g[g.owner.isin(names)].pivot_table(index='owner', columns='year', values='lots', aggfunc='sum').fillna(0).astype(int)
summ['max_area_mu'] = g[g.owner.isin(names)].groupby('owner').area.max().round(0)
summ['type'] = g[g.owner.isin(names)].groupby('owner').otype.agg(lambda s: ','.join(sorted(set(','.join(s).split(',')) - {''})))
summ['flag_rule'] = summ.index.isin(rule.owner); summ['flag_known_lawyer'] = summ.index.isin(known.owner)
summ = summ.sort_values('max_area_mu', ascending=False)
summ['CONFIRM_nominee (Y/N)'] = ''
# sensitivity: concentration excluding all candidates
rows = []
for y in YEARS:
    gy = g[g.year == y]; T = gy.area.sum(); ex = gy[~gy.owner.isin(names)]
    rows.append({'year': y, 'candidates_share_area_pct': 100*gy[gy.owner.isin(names)].area.sum()/T,
                 'share_ge200_all': 100*gy[gy.area>=200].area.sum()/T,
                 'share_ge200_excl_candidates': 100*ex[ex.area>=200].area.sum()/T,
                 'share_ge100_all': 100*gy[gy.area>=100].area.sum()/T,
                 'share_ge100_excl_candidates': 100*ex[ex.area>=100].area.sum()/T})
sens = pd.DataFrame(rows)
with pd.ExcelWriter(OUT) as w:
    summ.to_excel(w, sheet_name='candidates_to_confirm')
    sens.round(1).to_excel(w, sheet_name='sensitivity_provisional', index=False)
pd.set_option('display.width', 250); pd.set_option('display.max_rows', 200)
print(len(names), 'candidates'); print(summ.drop(columns=['CONFIRM_nominee (Y/N)']).to_string()); print(sens.round(1).to_string(index=False))

# --- provisional tiers: A lawyers (known), B individual/partnership agents, C companies (treated as genuine owners)
summ['tier'] = np.where(summ.flag_known_lawyer, 'A_lawyer', np.where(summ.type.str.contains('Company'), 'C_company', 'B_agent_partnership'))
A = set(summ[summ.tier=='A_lawyer'].index); B = set(summ[summ.tier=='B_agent_partnership'].index)
rows = []
for y in YEARS:
    gy = g[g.year == y]; T = gy.area.sum()
    r = {'year': y, 'owners_all': len(gy), 'tierA_share_area': 100*gy[gy.owner.isin(A)].area.sum()/T,
         'tierB_share_area': 100*gy[gy.owner.isin(B)].area.sum()/T}
    for lab, ex in [('all', set()), ('exA', A), ('exAB', A | B)]:
        k = gy[~gy.owner.isin(ex)]
        r[f'ge200_{lab}'] = 100*k[k.area>=200].area.sum()/T
        r[f'ge100_{lab}'] = 100*k[k.area>=100].area.sum()/T
    rows.append(r)
tiers = pd.DataFrame(rows)
with pd.ExcelWriter(OUT) as w:
    summ.to_excel(w, sheet_name='candidates_to_confirm')
    tiers.round(1).to_excel(w, sheet_name='sensitivity_by_tier', index=False)
print(summ.tier.value_counts().to_dict()); print(tiers.round(1).to_string(index=False))

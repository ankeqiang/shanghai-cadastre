"""Build V6 Tables 1-5 from the outputs of 01_tables.py, 02_concentration.py, 03_nominees.py and compare them with the tables in the V6 manuscript."""
import pandas as pd, sys
SRC, W, V6 = sys.argv[1], sys.argv[2], sys.argv[3]   # V5 xlsx, folder with outputs of 01-03, V6 docx
raw=pd.read_excel(SRC); raw=raw[raw.District!='French concession']
tabs=pd.ExcelFile(W+'V5_tables.xlsx'); sett=tabs.parse('settlement',index_col=0); dist=tabs.parse('district',index_col=[0,1])
cx=pd.ExcelFile(W+'V5_concentration.xlsx'); rv=cx.parse('repeat_valuation'); conc=cx.parse('concentration')
tiers=pd.read_excel(W+'V5_nominee_candidates.xlsx',sheet_name='sensitivity_by_tier')
YEARS=[1903,1907,1911,1916,1920,1924,1930,1933]
sp=lambda x:f'{x:,.0f}'.replace(',',' ')       # space thousands (Tables 2,4,5 style)
cm=lambda x:f'{x:,.0f}'                          # comma thousands (Table 1 style)
d1=lambda x:f'{x:.1f}'.replace('.',',')
T={}
t=[['Survey','Districts covered','Lots','Lots with value','Assessed area (mu)','Map','Used']]
for y,cov,used in [(1899,'Central, Hongkew','no: before full four-district assessment'),(1900,'Western, Northern, Eastern','no: Central missing')]+[(y,'all four','yes') for y in YEARS]:
    g=raw[raw.year==y]; t.append([str(y),cov,cm(len(g)),cm(g.value_per_area_unit.notna().sum()),cm(g.total_area_in_mu.sum()),'yes',used])
T['Table 1']=t
t=[['Survey','Lots','Assessed area (mu)','Median value/mu','Area-weighted mean value/mu','IQR value/mu','Total value (m taels)','Median lot (mu)']]
for y in YEARS:
    r=sett.loc[y]; t.append([str(y),sp(r.lots),sp(r.area_mu),sp(r.median_value_mu),sp(r.area_weighted_value_mu),sp(r.iqr),d1(r.total_value/1e6),d1(r.median_lot_mu)])
T['Table 2']=t
t=[['Interval','Matched lots','Settlement','Central','Northern','Western','Eastern','Lots falling (%)']]
for iv in rv.interval.unique():
    s=rv[rv.interval==iv].set_index('district')
    t.append([iv.replace('-','–'),sp(s.loc['Settlement','matched_lots'])]+[('0,0' if round(s.loc[d,'annual_pct'],1)==0 else f"{s.loc[d,'annual_pct']:+.1f}".replace('.',',')) for d in ['Settlement','Central','Northern','Western','Eastern']]+[d1(s.loc['Settlement','share_lots_falling_pct'])])
T['Table 3']=t
t=[['Survey','District','Median value/mu (taels)','Assessed area (mu)','Share of area (%)','Share of value (%)','Burden index']]
for y in YEARS:
    for d in ['Central','Northern','Western','Eastern']:
        r=dist.loc[(y,d)]; t.append([str(y),d,sp(r.median_value_mu),sp(r.area_mu),d1(r.area_share_pct),d1(r.value_share_pct),f'{r.burden_index:.2f}'.replace('.',',')])
T['Table 4']=t
t=[['Survey','Registered owners','Holders ≥200 mu','Their share of area (%)','Holders ≥100 mu','Their share of area (%)','Share ≥200 mu excl. lawyers and agents (%)']]
for y in YEARS:
    c=conc[conc.year==y].iloc[0]; tt=tiers[tiers.year==y].iloc[0]
    t.append([str(y),sp(c.owners),sp(c.n_ge200),d1(c.share_area_ge200),sp(c.n_ge100),d1(c.share_area_ge100),d1(tt.ge200_exAB)])
T['Table 5']=t
import pickle; pickle.dump(T,open(W+'T.pkl','wb'))
# compare with V6 docx tables
import docx
D=docx.Document(V6); old=[[[c.text.strip() for c in r.cells] for r in tb.rows] for tb in D.tables]
for (k,new),o in zip(T.items(),old):
    print('==',k, 'rows new/old',len(new),len(o))
    for i,(rn,ro) in enumerate(zip(new,o)):
        if i==0: 
            if rn!=ro: print('  header differs:',ro)
            continue
        diffs=[(new[0][j],ro[j],rn[j]) for j in range(min(len(rn),len(ro))) if rn[j]!=ro[j]]
        if diffs: print('  ',rn[0],rn[1] if k=='Table 4' else '',diffs)

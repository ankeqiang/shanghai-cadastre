"""Compare deed price per mu with assessed value per mu (nearest survey, gap <= 2 years)."""
import pandas as pd, numpy as np, sys
m = pd.read_excel(sys.argv[1])
DOLLAR_TO_TAEL = float(sys.argv[2]) if len(sys.argv) > 2 else 0.72   # assumption, stated in text
m['price_tael_mu'] = np.where(m.T_currency == '洋', m.price_mu*DOLLAR_TO_TAEL, np.where(m.T_currency == '银', m.price_mu, np.nan))
m = m.dropna(subset=['price_tael_mu','value_per_area_unit'])
m = m[(m.price_tael_mu > 0) & (m.value_per_area_unit > 0)]
out = []
for lab, s in [('gap<=2', m[m.gap <= 2]), ('gap<=4', m[m.gap <= 4]), ('all', m)]:
    r = np.log(s.value_per_area_unit/s.price_tael_mu)
    out.append({'sample': lab, 'n': len(s), 'spearman': s[['price_tael_mu','value_per_area_unit']].corr('spearman').iloc[0,1],
                'pearson_log': np.corrcoef(np.log(s.price_tael_mu), np.log(s.value_per_area_unit))[0,1],
                'median_assessed_over_price': np.exp(r.median()), 'q1': np.exp(r.quantile(.25)), 'q3': np.exp(r.quantile(.75))})
print(pd.DataFrame(out).round(2).to_string(index=False))
s = m[m.gap <= 2]
print(s.groupby('District').apply(lambda g: pd.Series({'n': len(g), 'spearman': g[['price_tael_mu','value_per_area_unit']].corr('spearman').iloc[0,1],
      'median_ratio': np.exp(np.log(g.value_per_area_unit/g.price_tael_mu).median()), 'median_price': g.price_tael_mu.median(), 'median_assessed': g.value_per_area_unit.median()})).round(2).to_string())
print(s.groupby('T_currency').apply(lambda g: np.exp(np.log(g.value_per_area_unit/g.price_tael_mu).median())).round(2).to_dict())
print('deed years', s.Y.value_counts().sort_index().to_dict())

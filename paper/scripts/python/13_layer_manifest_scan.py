"""Scan Cadastre_GIS for IS lot layers and score each copy against the ledgers (read-only).

Run with the QGIS bundle's Python (PyQGIS), then 14_layer_manifest_xlsx.py with ordinary python3:
    QGISPY 13_layer_manifest_scan.py <Cadastre_GIS dir> <V5_maps_join dir> <out csv>
For every polygon shapefile that has a lot-number field it records: copies (identical .dbf), feature count,
empty / invalid geometries, lot numbers present, and the share of ledger lots (V5_maps_join/lots_YEAR.csv,
by District + lot_key) that find a polygon = match rate. Year and district are read from the file name.
"""
import sys, os, csv, re, hashlib
from qgis.core import QgsApplication, QgsVectorLayer, QgsFeatureRequest

GIS, JOIN, OUT = sys.argv[1:4]
app = QgsApplication([], False); app.initQgis()

SURVEYS = [1903, 1907, 1911, 1916, 1920, 1924, 1930, 1933]
LEDGER = {}
for y in SURVEYS:
    with open(os.path.join(JOIN, f'lots_{y}.csv'), encoding='utf-8') as fh:
        for r in csv.DictReader(fh):
            LEDGER.setdefault((y, r['District']), set()).add(r['lot_key'])

def district_of(rel):
    s = rel.lower()
    if '1903_merge' in s or 'cad_merge' in s:
        return 'Central/Northern/Eastern (merged)'
    for key, d in [('central', 'Central'), ('cent', 'Central'), ('is_c_', 'Central'), ('northern', 'Northern'), ('north', 'Northern'),
                   ('is_n_', 'Northern'), ('eastern', 'Eastern'), ('east', 'Eastern'), ('is_e_', 'Eastern'),
                   ('western', 'Western'), ('west', 'Western'), ('is_w_', 'Western')]:
        if key in os.path.basename(s):
            return d
    for key, d in [('central', 'Central'), ('north', 'Northern'), ('east', 'Eastern'), ('west', 'Western')]:
        if key in s:
            return d
    return ''

def year_of(rel):
    m = re.findall(r'(18\d\d|19\d\d)', os.path.basename(rel))
    return int(m[0]) if m else None

def norm(v):
    return re.sub(r'\.0$', '', str(v).strip().upper())

LOTF = re.compile(r'(?i)cad_?lots?|cadastre')
rows = []
for dp, _, fns in os.walk(GIS):
    if 'Urban-Atlas' in dp or 'FC' in dp or 'francaise' in dp:
        continue
    for fn in sorted(fns):
        if not fn.lower().endswith('.shp'):
            continue
        p = os.path.join(dp, fn); rel = os.path.relpath(p, GIS)
        if os.path.basename(fn).upper().startswith('FC'):
            continue
        l = QgsVectorLayer(p, 'x', 'ogr')
        if not l.isValid() or l.geometryType() != 2:
            continue
        lf = next((f.name() for f in l.fields() if LOTF.fullmatch(f.name())), '')
        if not lf:
            continue
        n = empty = invalid = 0; keys = []
        for f in l.getFeatures(QgsFeatureRequest().setSubsetOfAttributes([lf], l.fields())):
            n += 1; g = f.geometry()
            if g.isNull() or g.isEmpty():
                empty += 1
            elif not g.isGeosValid():
                invalid += 1
            v = f[lf]
            if v not in (None, '') and norm(v) not in ('', '0', 'NULL'):
                keys.append(norm(v))
        ks = set(keys)
        y = year_of(rel); d = district_of(rel)
        survey = {1921: 1920, 1939: 1933}.get(y, y)
        match = {}
        ds = ['Central', 'Northern', 'Eastern'] if 'merged' in d else [d]
        for sy in SURVEYS:   # share of each survey's ledger lots found in this layer (for borrowed geometry)
            led = set().union(*[LEDGER.get((sy, x), set()) for x in ds])
            if led:
                match[f'm{sy}'] = round(100 * len(led & ks) / len(led), 1)
                if sy == survey:
                    match.update(ledger_lots=len(led), matched=len(led & ks), match_pct=match[f'm{sy}'])
        dbf = p[:-4] + '.dbf'
        rows.append(dict(path=rel, folder=rel.split('/')[0], file_year=y, survey=survey if survey in SURVEYS else '',
                         district=d, crs=l.crs().authid() or 'none (.prj missing)', features=n, empty_geom=empty,
                         invalid_geom=invalid, lot_field=lf, lots_numbered=len(keys), lots_distinct=len(ks),
                         dbf_md5=hashlib.md5(open(dbf, 'rb').read()).hexdigest()[:10], **match))

cols = ['path', 'folder', 'file_year', 'survey', 'district', 'crs', 'features', 'empty_geom', 'invalid_geom', 'lot_field',
        'lots_numbered', 'lots_distinct', 'ledger_lots', 'matched', 'match_pct', 'dbf_md5'] + [f'm{y}' for y in SURVEYS]
with open(OUT, 'w', newline='', encoding='utf-8') as fh:
    w = csv.DictWriter(fh, cols, extrasaction='ignore'); w.writeheader(); w.writerows(rows)
print(len(rows), 'layers ->', OUT)
sys.stdout.flush(); os._exit(0)

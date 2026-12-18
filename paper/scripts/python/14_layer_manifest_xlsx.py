"""Turn the scan from 13_layer_manifest_scan.py into a manifest workbook: one recommended layer per survey and district.

    python3 14_layer_manifest_xlsx.py <scan csv> <inventory csv or ''> <out xlsx>

Rule for each survey year x district:
  1. same-year layer (file year 1921 counts as the 1920 survey, 1939 as 1933) with the highest match rate, if >= 85 %;
  2. otherwise the layer of any year whose lot numbers match that survey's ledger best (= borrowed geometry);
  ties go to the copy in the district folder, then IS_shapes_cadastres, IS_shapefile, Cadastre_Shanghai_Shape.
"""
import sys, csv, collections
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment

SCAN, INV, OUT = sys.argv[1:4]
SURVEYS = [1903, 1907, 1911, 1916, 1920, 1924, 1930, 1933]
DISTRICTS = ['Central', 'Northern', 'Western', 'Eastern']
PREF = {'Central_District': 0, 'Northern_District': 0, 'Eastern_District': 0, 'Western_District': 0,
        'IS_shapes_cadastres': 1, 'IS_shapefile': 2, 'Cadastre_Shanghai_Shape': 3}

rows = [r for r in csv.DictReader(open(SCAN, encoding='utf-8'))
        if 'river' not in r['path'].lower() and 'rue' not in r['path'].lower()]
for r in rows:
    for k in ['features', 'empty_geom', 'invalid_geom', 'lots_distinct']:
        r[k] = int(r[k] or 0)
    for y in SURVEYS:
        r[f'm{y}'] = float(r[f'm{y}']) if r.get(f'm{y}') else None
    r['file_year'] = int(r['file_year']) if r['file_year'] else None
    r['survey'] = int(r['survey']) if r['survey'] else None
    if r['path'] == 'IS_shapes_cadastres/Western_1933.shp':   # relabelled copy of western_cad_1930 (same polygons and lots)
        r['file_year'], r['survey'] = 1930, 1930

def nearest(cands, y):
    """among layers within 1 point of the best match, take the one closest in date (exact year first)"""
    top = cands[0][f'm{y}']
    near = [r for r in cands if r[f'm{y}'] >= top - 1.0]
    return sorted(near, key=lambda r: (abs((r['file_year'] or 0) - y), PREF.get(r['folder'], 9)))[0]

def key(r, y):
    return (-(r[f'm{y}'] or 0), PREF.get(r['folder'], 9), -r['features'])

def copies(r):
    return [x['path'] for x in rows if x['district'] == r['district'] and x['file_year'] == r['file_year']
            and x['features'] == r['features'] and x['lots_distinct'] == r['lots_distinct'] and x['path'] != r['path']]

rec = []
for y in SURVEYS:
    for d in DISTRICTS:
        own = [r for r in rows if r['district'] == d]
        if y == 1903 and d != 'Western':
            own += [r for r in rows if 'merged' in r['district'] and r['file_year'] == 1903]
        same = sorted([r for r in own if r['survey'] == y and r[f'm{y}'] is not None], key=lambda r: key(r, y))
        if same and same[0][f'm{y}'] >= 85:
            best, how = nearest(same, y), 'same survey'
        else:
            pool = sorted([r for r in own if r[f'm{y}'] is not None], key=lambda r: key(r, y))
            best = nearest(pool, y) if pool else None
            how = f"borrowed from {best['file_year']}" if best else 'none'
        why = []
        if best:
            if 'merged' in best['district']:
                why.append('only 1903 geometry for this district: settlement-wide merged layer, no District field; assign districts by location before use')
            if how.startswith('borrowed'):
                if same:
                    why.append(f"the {y} layer ({same[0]['path']}) matches only {same[0][f'm{y}']} % of ledger lots")
                else:
                    why.append(f'no {y} layer for this district')
            if y == 1933 and d == 'Western':
                why.append('IS_shapes_cadastres/Western_1933.shp is western_cad_1930 relabelled (same polygons and lots); the 1939 sheet matches only 80.9 %')
            if best['file_year'] == 1939:
                why.append('1939 sheet: its lot numbers match the 1924 ledger best (see m1903-m1933 in All_IS_lot_layers); check against the 1933 scans')
            alt = [r for r in same if r is not best][:1]
            if alt and alt[0]['features'] != best['features']:
                why.append(f"chosen over {alt[0]['path']} ({alt[0]['features']} polygons, {alt[0][f'm{y}']} %)")
        rec.append(dict(survey=y, district=d, how=how, path=best['path'] if best else '',
                        lot_field=best['lot_field'] if best else '', features=best['features'] if best else '',
                        match_pct=best[f'm{y}'] if best else '', invalid=best['invalid_geom'] if best else '',
                        empty=best['empty_geom'] if best else '', crs=best['crs'] if best else '',
                        identical_copies='; '.join(copies(best)) if best else '', notes='; '.join(why)))

wb = Workbook()
H = Font(bold=True); FILL = PatternFill('solid', fgColor='EDEBE4'); WARN = PatternFill('solid', fgColor='FBE3D6')
def sheet(ws, cols, data, widths):
    ws.append(cols)
    for c in ws[1]:
        c.font = H; c.fill = FILL
    for r in data:
        ws.append([r.get(c, '') for c in cols])
    for i, w in enumerate(widths):
        ws.column_dimensions[chr(65 + i)].width = w
    ws.freeze_panes = 'A2'

ws = wb.active; ws.title = 'Recommended'
cols = ['survey', 'district', 'how', 'path', 'lot_field', 'features', 'match_pct', 'invalid', 'empty', 'crs', 'identical_copies', 'notes']
sheet(ws, cols, rec, [8, 10, 18, 52, 10, 9, 10, 8, 7, 12, 60, 90])
for row in ws.iter_rows(min_row=2):
    if row[2].value != 'same survey' or (row[6].value or 0) < 90:
        for c in row[:4]:
            c.fill = WARN
    row[11].alignment = Alignment(wrap_text=True, vertical='top')

ws = wb.create_sheet('All_IS_lot_layers')
cols = ['path', 'folder', 'file_year', 'survey', 'district', 'crs', 'features', 'empty_geom', 'invalid_geom', 'lot_field',
        'lots_distinct', 'match_pct'] + [f'm{y}' for y in SURVEYS] + ['dbf_md5']
sheet(ws, cols, sorted(rows, key=lambda r: (r['district'], r['file_year'] or 0, PREF.get(r['folder'], 9))),
      [58, 22, 9, 8, 14, 12, 9, 9, 9, 10, 10, 10] + [7] * 8 + [12])

notes = [
    ('match_pct', 'Share of the ledger lots of that survey and district (V5_maps_join/lots_YEAR.csv, key District + lot_key) that find a polygon with the same lot number in the layer. m1903 ... m1933 give the same measure against every survey.'),
    ('Copies', 'Most layers exist in up to four folders. "identical_copies" lists copies with the same polygon count and lot numbers; their .dbf files can still differ slightly (field order, extra columns).'),
    ('Red rows', 'Borrowed geometry or a match below 90 %: these need a decision or checking against the scans.'),
    ('CRS', 'IS layers are EPSG:4326 (degrees); Cadastre_Shanghai_Shape has no .prj (also degrees). Reproject the chosen set to EPSG:32651 (UTM 51N), the CRS of the FC layers and of V5_maps.gpkg.'),
    ('V5_maps.gpkg', 'lots_1903 ... lots_1933 in JHG_Tables_Figures/V5_maps/V5_maps.gpkg were built from the corrected gpkg layers on the FiveDom drive (Cadastre_PaperEG), which are not in Cadastre_GIS. Their 1903 match rates were higher (Central 93 %, Northern 96 %, Eastern 88 %) than the raw merged layer here.'),
    ('Not scored', 'Pre-1903 layers (1849, 1855, 1864, 1890, 1896, 1900), French Concession layers, networks, river/road ("rue") polygons, scans and Urban-Atlas_Shanghai.'),
    ('Scripts', 'V5_analysis/13_layer_manifest_scan.py (PyQGIS, reads Cadastre_GIS) and 14_layer_manifest_xlsx.py (this workbook). Both are read-only on Cadastre_GIS.'),
]
ws = wb.create_sheet('Notes')
for k, v in notes:
    ws.append([k, v])
ws.column_dimensions['A'].width = 16; ws.column_dimensions['B'].width = 140
for c in ws['A']:
    c.font = H
wb.save(OUT)
for r in rec:
    print(r['survey'], f"{r['district']:9}", f"{r['how']:20}", f"{r['match_pct']!s:5}", r['path'])

"""Build V5_maps.gpkg (EPSG:32651) for QGIS: lots per survey with joined values, change layer, districts, streets, water.
Run with QGIS python:  QT_QPA_PLATFORM=offscreen PROJ_LIB=... /Applications/QGIS.app/Contents/MacOS/bin/python3 09_build_map_gpkg.py <GISROOT> <JOINDIR> <OUTGPKG>
"""
import sys, os, csv, re
from qgis.core import (QgsApplication, QgsVectorLayer, QgsCoordinateReferenceSystem, QgsCoordinateTransform, QgsProject,
                       QgsFeature, QgsField, QgsFields, QgsGeometry, QgsVectorFileWriter, QgsWkbTypes, QgsSpatialIndex, QgsFeatureRequest)
from qgis.PyQt.QtCore import QVariant

GIS, JOIN, OUT = sys.argv[1], sys.argv[2], sys.argv[3]
app = QgsApplication([], False); app.initQgis()
UTM = QgsCoordinateReferenceSystem('EPSG:32651')
E = os.path.join(GIS, 'Cadastre_PaperEG')

LAYERS = {
    1903: [('Central', f'{E}/IS1903_corrected.gpkg', 'Cad_lots'), ('Northern', f'{E}/IS1903_corrected.gpkg', 'Cad_lots'),
           ('Eastern', f'{E}/IS1903_corrected.gpkg', 'Cad_lots'), ('Western', f'{GIS}/Western_District/western_cad_1903.shp', 'Cad_lot')],
    1907: [('Central', f'{E}/central1907.gpkg', 'CADASTRE'), ('Northern', f'{E}/northern1907.gpkg', 'cad_lots'),
           ('Eastern', f'{E}/eactern1907cad.gpkg', 'cad_lots'), ('Western', f'{E}/western1907.gpkg', 'Cad_lot')],
    1911: [('Central', f'{E}/central1911.gpkg', 'cad_lots'), ('Northern', f'{E}/northern1916.gpkg', 'cad_lots'),  # northern1911: lot numbers on only 251 of 792 polygons; 1916 geometry matches 653/688
           ('Eastern', f'{E}/eastern1911.gpkg', 'cad_lots'), ('Western', f'{E}/western1911.gpkg', 'Cad_lot')],
    1916: [('Central', f'{E}/central1916.gpkg', 'cad_lots'), ('Northern', f'{E}/northern1916.gpkg', 'cad_lots'),
           ('Eastern', f'{GIS}/Eastern_District/Eastern_Cad_1916.shp', 'cad_lots'), ('Western', f'{E}/western1916.gpkg', 'Cad_lot')],
    1920: [('Central', f'{E}/central1921.gpkg', 'cad_lots'), ('Northern', f'{E}/northern1921.gpkg', 'cad_lots'),
           ('Eastern', f'{E}/eastern1921.gpkg', 'cad_lots'), ('Western', f'{GIS}/Western_District/western_cad_1920.shp', 'Cad_lot')],
    # Central has no 1924 or 1930 geometry: nearest surveys (1921, 1933) are used
    1924: [('Central', f'{E}/central1921.gpkg', 'cad_lots'), ('Northern', f'{E}/northern1924.gpkg', 'cad_lots'),
           ('Eastern', f'{E}/eastern1924.gpkg', 'Cad_lots'), ('Western', f'{GIS}/Western_District/western_cad_1924.shp', 'Cad_lot')],
    1930: [('Central', f'{E}/central1933.gpkg', 'Cad_lots'), ('Northern', f'{E}/northern_1939_m.gpkg', 'Cad_lots'),
           ('Eastern', f'{GIS}/Eastern_District/Eastern_cad_1930.shp', 'cad_lots'), ('Western', f'{GIS}/Western_District/western_cad_1930.shp', 'cad_lot')],
    1933: [('Central', f'{E}/central1933.gpkg', 'Cad_lots'), ('Northern', f'{E}/northern_1939_m.gpkg', 'Cad_lots'),
           ('Eastern', f'{GIS}/Eastern_District/Eastern_cad_1930.shp', 'cad_lots'), ('Western', f'{E}/western1933.gpkg', 'cad_lot')],
}

def norm(v):
    s = str(v).strip().upper() if v is not None else ''
    return re.sub(r'\.0$', '', s)

def load(path):
    lyr = QgsVectorLayer(path, os.path.basename(path), 'ogr')
    if not lyr.isValid():
        raise RuntimeError('cannot open ' + path)
    return lyr

def feats_utm(lyr):
    xf = None if lyr.crs() == UTM else QgsCoordinateTransform(lyr.crs(), UTM, QgsProject.instance())
    for f in lyr.getFeatures():
        g = QgsGeometry(f.geometry())
        if g.isNull() or g.isEmpty():
            continue
        if xf:
            g.transform(xf)
        if not g.isGeosValid():
            g = g.makeValid()
        yield f, g

def read_csv(path, key=('District', 'lot_key')):
    with open(path, newline='', encoding='utf-8') as fh:
        return {(r[key[0]], r[key[1]]): r for r in csv.DictReader(fh)}

def writer(name, fields, wkb, first):
    opt = QgsVectorFileWriter.SaveVectorOptions()
    opt.driverName = 'GPKG'; opt.layerName = name; opt.fileEncoding = 'UTF-8'
    opt.actionOnExistingFile = QgsVectorFileWriter.CreateOrOverwriteFile if first else QgsVectorFileWriter.CreateOrOverwriteLayer
    return QgsVectorFileWriter.create(OUT, fields, wkb, UTM, QgsProject.instance().transformContext(), opt)

def dissolve_by_district(geoms_by_d, close=25):
    """closed outlines: buffer out then in to bridge streets between lots"""
    out = {}
    for d, gs in geoms_by_d.items():
        u = QgsGeometry.unaryUnion(gs).buffer(close, 4).buffer(-close, 4)
        out[d] = u
    return out

first = True
# ---- 1) district outlines from 1920 lots (covers the 1903 extent) for assigning 1903 polygons
g20 = {}
for d, path, key in LAYERS[1920]:
    g20[d] = [g for _, g in feats_utm(load(path))]
outline20 = dissolve_by_district(g20)

# ---- 2) lot layers per year
fields = QgsFields()
for n, t in [('year', QVariant.Int), ('District', QVariant.String), ('lot_key', QVariant.String), ('matched', QVariant.Int),
             ('area_mu', QVariant.Double), ('value_mu', QVariant.Double), ('total_value', QVariant.Double),
             ('value_class', QVariant.Int), ('value_class_label', QVariant.String), ('rel_to_median', QVariant.Double)]:
    fields.append(QgsField(n, t))
report = []
geoms33 = {}
for year, specs in LAYERS.items():
    j = read_csv(os.path.join(JOIN, f'lots_{year}.csv'))
    w = writer(f'lots_{year}', fields, QgsWkbTypes.MultiPolygon, first); first = False
    seen_is1903 = False
    for d, path, key in specs:
        if year == 1903 and path.endswith('IS1903_corrected.gpkg'):
            if seen_is1903:
                continue
            seen_is1903 = True
            lyr = load(path)
            idx = {k: v for k, v in outline20.items()}
            n_tot = n_match = 0
            for f, g in feats_utm(lyr):
                c = g.pointOnSurface()
                dd = next((k for k, o in idx.items() if o.contains(c)), None)
                if dd is None or dd == 'Western':
                    continue
                n_tot += 1
                lk = norm(f[key]); r = j.get((dd, lk))
                n_match += r is not None
                nf = QgsFeature(fields); nf.setGeometry(g)
                nf.setAttributes([year, dd, lk, int(r is not None),
                                  float(r['area_mu']) if r else None, float(r['value_mu']) if r and r['value_mu'] else None,
                                  float(r['total_value']) if r and r['total_value'] else None,
                                  int(r['value_class']) if r and r['value_class'] else None, r['value_class_label'] if r else None,
                                  float(r['rel_to_settlement_median']) if r and r['rel_to_settlement_median'] else None])
                w.addFeature(nf)
            report.append((year, 'Central/Northern/Eastern (IS1903)', n_tot, n_match))
            continue
        lyr = load(path); n_tot = n_match = 0
        for f, g in feats_utm(lyr):
            n_tot += 1
            lk = norm(f[key]); r = j.get((d, lk))
            n_match += r is not None
            nf = QgsFeature(fields); nf.setGeometry(g)
            nf.setAttributes([year, d, lk, int(r is not None),
                              float(r['area_mu']) if r else None, float(r['value_mu']) if r and r['value_mu'] else None,
                              float(r['total_value']) if r and r['total_value'] else None,
                              int(r['value_class']) if r and r['value_class'] else None, r['value_class_label'] if r else None,
                              float(r['rel_to_settlement_median']) if r and r['rel_to_settlement_median'] else None])
            w.addFeature(nf)
            if year == 1933:
                geoms33.setdefault(d, []).append((f, g, lk))
        report.append((year, d, n_tot, n_match))
    del w

# ---- 3) change layer on 1933 geometry
ch = read_csv(os.path.join(JOIN, 'change_1920_1933.csv'))
cf = QgsFields()
for n, t in [('District', QVariant.String), ('lot_key', QVariant.String), ('value_mu_1920', QVariant.Double), ('value_mu_1933', QVariant.Double),
             ('annual_change_pct', QVariant.Double), ('same_area', QVariant.Int), ('change_class', QVariant.Int),
             ('change_class_label', QVariant.String), ('status', QVariant.String)]:
    cf.append(QgsField(n, t))
w = writer('change_1920_1933', cf, QgsWkbTypes.MultiPolygon, False)
def fl(x): return float(x) if x not in (None, '') else None
for d, items in geoms33.items():
    for f, g, lk in items:
        r = ch.get((d, lk))
        nf = QgsFeature(cf); nf.setGeometry(g)
        nf.setAttributes([d, lk, fl(r['value_mu_1920']) if r else None, fl(r['value_mu_1933']) if r else None,
                          fl(r['annual_change_pct_any']) if r else None, int(r['same_area']) if r and r['same_area'] else None,
                          int(r['change_class']) if r and r['change_class'] else None, r['change_class_label'] if r else None,
                          r['status'] if r else 'no ledger match'])
        w.addFeature(nf)
del w

# ---- 4) district outlines (1933)
outline33 = dissolve_by_district({d: [g for _, g, _ in it] for d, it in geoms33.items()})
df = QgsFields(); df.append(QgsField('District', QVariant.String))
w = writer('districts_1933', df, QgsWkbTypes.MultiPolygon, False)
for d, g in outline33.items():
    nf = QgsFeature(df); nf.setGeometry(g); nf.setAttributes([d]); w.addFeature(nf)
del w
settlement = QgsGeometry.unaryUnion(list(outline33.values()))
frame = settlement.boundingBox(); frame.grow(400)

# ---- 5) streets (StreetGrid 1939) and water, clipped to the frame
sg = load(f'{E}/StreetGrid.gpkg')
sf = QgsFields(); sf.append(QgsField('NAME', QVariant.String))
w = writer('streets_1939', sf, QgsWkbTypes.MultiLineString, False)
fg = QgsGeometry.fromRect(frame)
for f, g in feats_utm(sg):
    if f['YEAR'] != 1939 or not g.intersects(fg):
        continue
    nf = QgsFeature(sf); nf.setGeometry(g.intersection(fg)); nf.setAttributes([f['NAME']]); w.addFeature(nf)
del w
wf = QgsFields(); wf.append(QgsField('source', QVariant.String))
w = writer('water', wf, QgsWkbTypes.MultiPolygon, False)
for p in [f'{GIS}/Western_District/Western_river_1930.shp', f'{GIS}/Eastern_District/Eastern_river_1930.shp']:
    for f, g in feats_utm(load(p)):
        nf = QgsFeature(wf); nf.setGeometry(g); nf.setAttributes([os.path.basename(p)]); w.addFeature(nf)
del w

for r in report:
    print('%s %-36s polygons %5d  with ledger value %5d' % r)
print('frame', frame.toString(0))
app.exitQgis()

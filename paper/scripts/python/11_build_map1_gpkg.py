"""Map 1 (reference map): build Map1_reference.gpkg (EPSG:32651) from local sources.

Run with the QGIS bundle's Python (see run_map1.sh, which sets the environment):
    ./run_map1.sh            # builds the gpkg, then renders the layout

Sources (all EPSG:32651, all on Dropbox, nothing from the FiveDom drive):
  V5_maps.gpkg                 districts_1933 (dissolved 1933 lots), lots_1933 (Racecourse), streets_1939 (Whangpoo Rd)
  Streets_1939.shp             1939 street centrelines with full names (Shopkeepers project)
  WaterNetwork.shp             Huangpu, Soochow Creek (Suzhou He / Wusong Jiang) and creeks (Virtual Shanghai, I. Durand)
  Concessions etrangeres.shp   outlines of the International Settlement (1899-1943) and French Concession
  Street_networkPolyLines.shp  unnamed street network of greater Shanghai, used only for context outside the settlements
  walled_city_gates.gpkg       the nine gates of the walled city (no CRS set; coordinates are UTM 51N)

Every hand-placed coordinate (landmark points, area labels) is in the POINTS table below: edit it and rerun,
or move the points in QGIS afterwards (the layout reads the gpkg).
"""
import sys, os, glob
from qgis.core import (QgsApplication, QgsVectorLayer, QgsCoordinateReferenceSystem, QgsProject, QgsFeature, QgsField,
                       QgsFields, QgsGeometry, QgsPointXY, QgsRectangle, QgsVectorFileWriter, QgsWkbTypes, QgsFeatureRequest)
from qgis.PyQt.QtCore import QVariant

DROP = os.path.expanduser('~/Library/CloudStorage/Dropbox')
PAPER = f'{DROP}/1-Research/Claude_Cowork/Cadastre/Cadastre_Paper'
V5 = f'{PAPER}/JHG_Tables_Figures/V5_maps/V5_maps.gpkg'
OUTDIR = sys.argv[1] if len(sys.argv) > 1 else f'{PAPER}/JHG_Tables_Figures/V6_maps'
OUT = os.path.join(OUTDIR, 'Map1_reference.gpkg')
STREETS = f'{DROP}/1-Research/ChatGPT_Work/Shopkeepers/Streets1939/Streets_1939.shp'
WATER = f'{DROP}/1-Research/ChatGPT_Work/Shopkeepers/Water_Street_network_polylines/WaterNetwork.shp'
NETWORK = f'{DROP}/1-Research/ChatGPT_Work/Shopkeepers/Water_Street_network_polylines/Street_networkPolyLines.shp'
CONC = glob.glob(f'{DROP}/CACH_Shared/FC_FrenchPop_1942/FC_French_ALL/Cecile/FrenchPop1942/FrenchPop_ProjectData/Concessions*.shp')[0]
GATES = f'{DROP}/1-Research/Claude_Cowork/Shopkeepers/GIS_Locations/6_gates/walled_city_gates.gpkg'

# Context extent (also covers the locator inset): everything is clipped to it.
CONTEXT = QgsRectangle(343000, 3449000, 366500, 3467500)

# Streets named in the text -> label used on the map (spelling as in the article). Keys are Streets_1939 FIRST_FULL.
NAMED = {
    'BUND ROAD': 'The Bund',
    'NANKING ROAD': 'Nanking Road',
    'FOOCHOW ROAD': 'Foochow Road',
    'CANTON ROAD': 'Canton Road',
    'FOKIEN ROAD': 'Fukien Road',        # 1939 spelling Fokien
    'KIANGSE ROAD': 'Kiangse Road',
    'TIENTSIN ROAD': 'Tientsin Road',
    'NORTH SZECHUEN ROAD': 'North Szechuen Road',
    'NORTH HONAN ROAD': 'North Honan Road',
    'DIXWELL ROAD': 'Dixwell Road',
}

# Hand-placed points: (label, kind, x, y, note). kind drives the style in 12_render_map1.py.
#   landmark = dot + label;  area = italic area label, no symbol;  district = district name;  water = water label
POINTS = [
    ('CENTRAL',            'district', 355050, 3456980, ''),
    ('NORTHERN',           'district', 354950, 3458700, ''),
    ('EASTERN',            'district', 359300, 3460050, ''),
    ('WESTERN',            'district', 352000, 3457150, ''),
    ('Huangpu',            'water',    360200, 3457900, 'label on the river'),
    ('Soochow Creek',      'water',    352900, 3457950, 'label on the creek'),
    ('Consular Row',       'landmark', 355930, 3457890, 'Whangpoo Road, east of the Garden Bridge: US, Japanese and German consulates'),
    ('British Consulate',  'landmark', 355730, 3457620, 'former consular land, north end of the Bund; approximate'),
    ('Outside Roads',      'area',     349400, 3456400, 'schematic: extra-settlement roads west of the 1899 boundary'),
    ('French Concession',  'area',     352900, 3454900, ''),
    ('Walled city',        'area',     355850, 3455420, 'Chinese city; outline drawn through its nine gates (schematic)'),
    ('Zhabei',             'area',     353300, 3459600, 'Chinese district north of the settlement'),
    ('Hongkew',            'area',     356600, 3458450, 'former Hongkew (American) Settlement, later Northern and western Eastern districts'),
]

app = QgsApplication([], False); app.initQgis()
UTM = QgsCoordinateReferenceSystem('EPSG:32651')
os.makedirs(OUTDIR, exist_ok=True)

def load(path):
    l = QgsVectorLayer(path, os.path.basename(path), 'ogr')
    if not l.isValid():
        raise RuntimeError('cannot open ' + path)
    return l

_first = [True]
def writer(name, fields, wkb):
    o = QgsVectorFileWriter.SaveVectorOptions()
    o.driverName = 'GPKG'; o.layerName = name; o.fileEncoding = 'UTF-8'
    o.actionOnExistingFile = QgsVectorFileWriter.CreateOrOverwriteFile if _first[0] else QgsVectorFileWriter.CreateOrOverwriteLayer
    _first[0] = False
    return QgsVectorFileWriter.create(OUT, fields, wkb, UTM, QgsProject.instance().transformContext(), o)

def flds(*spec):
    fs = QgsFields()
    for n, t in spec:
        fs.append(QgsField(n, t))
    return fs

def add(w, fs, geom, attrs):
    f = QgsFeature(fs); f.setGeometry(geom); f.setAttributes(attrs); w.addFeature(f)

def valid(g):
    return g if g.isGeosValid() else g.makeValid()

ctx = QgsGeometry.fromRect(CONTEXT)
log = []

# ---- districts (four-district system of 1899, drawn from the 1933 lots as in V5) -------------------------------
dl = load(f'{V5}|layername=districts_1933')
fs = flds(('District', QVariant.String))
w = writer('districts', fs, QgsWkbTypes.MultiPolygon)
dist = {}
for f in dl.getFeatures():
    dist[f['District']] = f.geometry(); add(w, fs, f.geometry(), [f['District']])
del w
settled = QgsGeometry.unaryUnion(list(dist.values()))

# ---- settlement outlines (IS 1899-1943, French Concession) ------------------------------------------------------
fs = flds(('territory', QVariant.String), ('source_note', QVariant.String))
w = writer('territories', fs, QgsWkbTypes.MultiPolygon)
for f in load(CONC).getFeatures():
    add(w, fs, valid(f.geometry()), [str(f['TERRITORY']).title(), 'Concessions etrangeres.shp (Cecile, FrenchPop1942)'])
    log.append(('territory', f['TERRITORY'], round(f.geometry().area() / 1e6, 2)))
# walled city: smoothed outline through the gates (schematic)
gates = [f.geometry().asPoint() for f in load(GATES).getFeatures()]
hull = QgsGeometry.fromMultiPointXY(gates).convexHull().buffer(60, 8).buffer(-60, 8).smooth(3)
add(w, fs, hull, ['Walled city', 'schematic: convex outline through the nine gates (walled_city_gates.gpkg)'])
del w

# ---- water ------------------------------------------------------------------------------------------------------
NAME_EN = {'HUANGPU JIANG': 'Huangpu', 'SUZHOU HE': 'Soochow Creek', 'WUSONG JIANG': 'Soochow Creek'}
fs = flds(('name', QVariant.String), ('name_en', QVariant.String), ('major', QVariant.Int))
w = writer('water', fs, QgsWkbTypes.MultiPolygon)
for f in load(WATER).getFeatures():
    g = valid(f.geometry())
    if not g.intersects(ctx):
        continue
    n = str(f['NAME']); en = NAME_EN.get(n)
    add(w, fs, g.intersection(ctx), [n, en, int(en is not None)])
del w

# ---- streets: all 1939 streets, the named ones, and the context network outside the settlements -----------------
fs = flds(('name', QVariant.String))
w = writer('streets_1939', fs, QgsWkbTypes.MultiLineString)
named = {}
for f in load(STREETS).getFeatures():
    n = f['FIRST_FULL']
    if not n or n == 'HEPING LU':            # HEPING LU is a 70 km composite line, not a street
        continue
    add(w, fs, f.geometry(), [n])
    if n in NAMED:
        named.setdefault(NAMED[n], []).append(f.geometry())
del w
fs = flds(('label', QVariant.String), ('length_m', QVariant.Double))
w = writer('streets_named', fs, QgsWkbTypes.MultiLineString)
for lab, gs in named.items():
    g = QgsGeometry.unaryUnion(gs).mergeLines()
    add(w, fs, g, [lab, round(g.length())])
    log.append(('street', lab, round(g.length())))
del w
missing = sorted(set(NAMED.values()) - set(named))
if missing:
    print('WARNING named streets not found:', missing)

# Whangpoo Road (Consular Row) is not in Streets_1939: take it from the StreetGrid 1939 in V5_maps.gpkg
fs = flds(('label', QVariant.String))
w = writer('consular_row', fs, QgsWkbTypes.MultiLineString)
wg = [f.geometry() for f in load(f'{V5}|layername=streets_1939').getFeatures() if f['NAME'] == 'WHANGPOO']
add(w, fs, QgsGeometry.unaryUnion(wg).mergeLines(), ['Whangpoo Road (Consular Row)'])
del w

# context network: Virtual Shanghai streets outside the two foreign settlements
terr = QgsGeometry.unaryUnion([valid(f.geometry()) for f in load(CONC).getFeatures()] + [settled]).buffer(30, 4)
fs = flds(('src', QVariant.String))
w = writer('streets_context', fs, QgsWkbTypes.MultiLineString)
for f in load(NETWORK).getFeatures(QgsFeatureRequest().setFilterRect(CONTEXT)):
    g = f.geometry()
    if g.isNull():
        continue
    g = g.intersection(ctx).difference(terr)
    if not g.isEmpty():
        add(w, fs, g, ['Street_networkPolyLines'])
del w

# ---- Racecourse: lot 1310 (Western, the track) plus the unassessed ground it encloses, 1933 --------------------
lots = load(f'{V5}|layername=lots_1933')
track = [f.geometry() for f in lots.getFeatures() if f['District'] == 'Western' and f['lot_key'] == '1310']
hullrc = QgsGeometry.unaryUnion(track).convexHull()
inner = [f.geometry() for f in lots.getFeatures(QgsFeatureRequest().setFilterRect(hullrc.boundingBox()))
         if not f['matched'] and hullrc.contains(f.geometry().pointOnSurface()) and f.geometry().area() < 300000]
rc = QgsGeometry.unaryUnion(track + inner).buffer(8, 4).buffer(-8, 4)
rc = QgsGeometry.fromPolygonXY([rc.asPolygon()[0]]) if not rc.isMultipart() else rc
fs = flds(('label', QVariant.String), ('note', QVariant.String))
w = writer('racecourse', fs, QgsWkbTypes.MultiPolygon)
add(w, fs, rc, ['Racecourse', 'lot 1310 (Western, 1933) and the unassessed ground inside it'])
del w
log.append(('racecourse', 'ha', round(rc.area() / 1e4, 1)))

# ---- hand-placed labels and landmarks ---------------------------------------------------------------------------
fs = flds(('label', QVariant.String), ('kind', QVariant.String), ('note', QVariant.String), ('in_district', QVariant.String))
w = writer('places', fs, QgsWkbTypes.Point)
for lab, kind, x, y, note in POINTS:
    p = QgsGeometry.fromPointXY(QgsPointXY(x, y))
    d = next((k for k, g in dist.items() if g.buffer(40, 4).contains(p)), '')
    add(w, fs, p, [lab, kind, note, d])
    if kind == 'landmark':
        log.append(('landmark', lab, d or 'outside districts'))
del w

for r in log:
    print(*r)
print('written', OUT)
sys.stdout.flush()
os._exit(0)   # avoids a Qt mutex abort at interpreter exit in the headless bundle

"""Reorganise Cadastre_GIS: core layers into numbered folders, everything else into 9_archive (nothing deleted).

    python3 15_reorganize_cadastre_gis.py <Cadastre_GIS dir>            # dry run: prints the plan
    python3 15_reorganize_cadastre_gis.py <Cadastre_GIS dir> --apply    # moves, and writes MOVE_LOG.csv
    python3 15_reorganize_cadastre_gis.py <Cadastre_GIS dir> --undo     # moves everything back using MOVE_LOG.csv

A shapefile moves with all its sidecars (.dbf .shx .prj .cpg .sbn .sbx .shp.xml ...); stale ArcGIS .sr.lock files stay
behind and end up in the archive. Choices for the IS lot layers follow Cadastre_GIS_manifest_2026-12-17.xlsx.
"""
import sys, os, shutil, csv, glob

ROOT = os.path.abspath(sys.argv[1]); MODE = sys.argv[2] if len(sys.argv) > 2 else '--dry'
LOG = os.path.join(ROOT, 'MOVE_LOG.csv')

# (source shapefile without .shp, destination folder, new name without .shp)
L = '1_IS_lots'; P = '1_IS_lots/pre1903'; R = '2_IS_reference'
SHP = [
    # IS lot layers, survey years 1903-1939 (manifest picks; district-folder copies)
    ('Northern_District/1903_Merge1', L, 'IS_CNE_1903_merged'),
    ('Western_District/western_cad_1903', L, 'IS_Western_1903'),
    ('Central_District/1907_Cent', L, 'IS_Central_1907'),
    ('Northern_District/Northern_1907_cad', L, 'IS_Northern_1907'),
    ('Western_District/western_cad_1907', L, 'IS_Western_1907'),
    ('Eastern_District/Eastern_cad_1907', L, 'IS_Eastern_1907'),
    ('Central_District/Central_cad_1911', L, 'IS_Central_1911'),
    ('Northern_District/Northern_Cad_1911', L, 'IS_Northern_1911_partial_lot_numbers'),
    ('Western_District/western_cad_1911', L, 'IS_Western_1911'),
    ('Eastern_District/Eastern_Cad_1911', L, 'IS_Eastern_1911'),
    ('Central_District/Central_cad_1916', L, 'IS_Central_1916'),
    ('Northern_District/Northern_1916_cad', L, 'IS_Northern_1916'),
    ('Western_District/western_cad_1916', L, 'IS_Western_1916'),
    ('Eastern_District/Eastern_Cad_1916', L, 'IS_Eastern_1916'),
    ('Central_District/Central_cad_1921', L, 'IS_Central_1921'),
    ('Northern_District/Northern_1921_cad', L, 'IS_Northern_1921'),
    ('Western_District/western_cad_1920', L, 'IS_Western_1920'),
    ('Eastern_District/Eastern_Cad_1921', L, 'IS_Eastern_1921'),
    ('Northern_District/Northern_1924_cad', L, 'IS_Northern_1924'),
    ('Western_District/western_cad_1924', L, 'IS_Western_1924'),
    ('Eastern_District/Eastern_cad_1924', L, 'IS_Eastern_1924'),
    ('Western_District/western_cad_1930', L, 'IS_Western_1930'),
    ('Eastern_District/Eastern_cad_1930', L, 'IS_Eastern_1930'),
    ('Central_District/central_cad_1933', L, 'IS_Central_1933'),
    ('Central_District/central_cad_1939_source', L, 'IS_Central_1939'),
    ('Northern_District/Northern_1939_cad', L, 'IS_Northern_1939'),
    ('Western_District/1939_western_cad', L, 'IS_Western_1939'),
    ('Eastern_District/Eastern_Cad_1939', L, 'IS_Eastern_1939'),
    # before 1903
    ('Central_District/1864-66/1864_plots', P, 'IS_Central_1864'),
    ('Central_District/Central_cad_1890', P, 'IS_Central_1890'),
    ('Central_District/1896', P, 'IS_Central_1896'),
    ('Northern_District/Northern_1900_cad', P, 'IS_Northern_1900'),
    ('Western_District/western_cad_1900', P, 'IS_Western_1900'),
    ('Eastern_District/east_1900', P, 'IS_Eastern_1900'),
    ('Eastern_District/hongkou_1866', P, 'IS_Hongkew_1866'),
    ('Central_District/central_cad_1855', P, 'IS_Central_1855_outline'),
    # reference layers: 1939 streets, paths, lot lines and numbers; roads ("rue") and rivers by survey; owners
    ('Central_District/Central_district_1939', R, 'Central_district_1939'),
    ('Central_District/central_cad_1939', R, 'Central_lotlines_1939'),
    ('Central_District/central_num_cad_1939', R, 'Central_lotnumbers_1939'),
    ('Central_District/central_path_1939', R, 'Central_path_1939'),
    ('Central_District/central_street_1939', R, 'Central_street_1939'),
    ('Central_District/multiowners', R, 'Central_multiowners'),
    ('Northern_District/Northern_1939_street', R, 'Northern_street_1939'),
    ('Western_District/western_cad_1939', R, 'Western_lotlines_1939'),
    ('Western_District/western_num_cad_1939', R, 'Western_lotnumbers_1939'),
    ('Western_District/western_path_1939', R, 'Western_path_1939'),
    ('Western_District/western_street_1939', R, 'Western_street_1939'),
    ('Eastern_District/Eastern_path_1939', R, 'Eastern_path_1939'),
    ('Eastern_District/Eastern_street_1939', R, 'Eastern_street_1939'),
] + [(f'Eastern_District/Eastern_{k}_{y}', R, f'Eastern_{k}_{y}') for k in ('river', 'rue') for y in (1900, 1911, 1920, 1930)] \
  + [(f'Western_District/Western_{k}_{y}', R, f'Western_{k}_{y}') for k in ('river', 'Rue') for y in (1900, 1911, 1920, 1930)] + [
    # French Concession lots (copies with a CRS)
    *[(f'FCshapes_cadastres/FC_{y}', '3_FC/lots', f'FC_{y}') for y in (1877, 1895, 1902, 1931, 1939, 1941)],
    ('Network/ARCS_FS', '4_networks', 'ARCS_FS'),
    ('FC_network/FC_network', '4_networks', 'FC_network'),
    ('Land_lots_IS and FC/land_lot_UTM51N', '6_other', 'land_lot_IS_FC_UTM51N'),
]
# whole folders: (source, destination)
DIRS = [
    ('Central_District/1855_Central', '1_IS_lots/pre1903/Central_1849-1855_project'),
    ('FC_Topics', '3_FC/topics'),
    ('Urban-Atlas_Shanghai', '6_other/Urban-Atlas_Shanghai'),
    ('mxd_files', '6_other/mxd_files'),
]
# scan folders: every remaining sub-folder of the district folders that holds images or PDFs
for d in ('Central_District', 'Northern_District', 'Eastern_District', 'Western_District'):
    for sub in sorted(os.listdir(os.path.join(ROOT, d))) if os.path.isdir(os.path.join(ROOT, d)) else []:
        p = os.path.join(ROOT, d, sub)
        if os.path.isdir(p) and f'{d}/{sub}' not in [x for x, _ in DIRS] and sub != '1864-66':
            DIRS.append((f'{d}/{sub}', f'5_scans/{d}/{sub}'))
ARCHIVE = ['Central_District', 'Northern_District', 'Eastern_District', 'Western_District', 'IS_shapefile',
           'IS_shapes_cadastres', 'Cadastre_Shanghai_Shape', 'Cadastre_concession_francaise', 'FCshapes_cadastres',
           'Network', 'FC_network', 'Land_lots_IS and FC']

def sidecars(stem):
    base = os.path.basename(stem)
    return [f for f in glob.glob(os.path.join(ROOT, glob.escape(stem)) + '.*')
            if os.path.basename(f).startswith(base + '.') and not f.endswith('.lock')]

def plan():
    moves = []
    for src, dst, new in SHP:
        files = sidecars(src)
        if not any(f.endswith('.shp') for f in files):
            print('MISSING', src); continue
        for f in files:
            ext = os.path.basename(f)[len(os.path.basename(src)):]
            moves.append((f, os.path.join(ROOT, dst, new + ext)))
    for src, dst in DIRS:
        if os.path.isdir(os.path.join(ROOT, src)):
            moves.append((os.path.join(ROOT, src), os.path.join(ROOT, dst)))
    return moves

def move(a, b, log):
    if os.path.exists(b):
        raise SystemExit(f'destination exists, stopping: {b}')
    os.makedirs(os.path.dirname(b), exist_ok=True)
    shutil.move(a, b); log.writerow([os.path.relpath(a, ROOT), os.path.relpath(b, ROOT)])

if MODE == '--undo':
    rows = list(csv.reader(open(LOG)))[1:]
    for a, b in reversed(rows):
        if not os.path.exists(os.path.join(ROOT, b)):   # e.g. empty archive folders removed afterwards
            os.makedirs(os.path.join(ROOT, a), exist_ok=True); continue
        os.makedirs(os.path.dirname(os.path.join(ROOT, a)), exist_ok=True)
        shutil.move(os.path.join(ROOT, b), os.path.join(ROOT, a))
    os.rename(LOG, LOG + '.undone'); print('undone', len(rows), 'moves'); sys.exit()

moves = plan()
if MODE != '--apply':
    for a, b in moves:
        print(os.path.relpath(a, ROOT), '->', os.path.relpath(b, ROOT))
    print(len(moves), 'moves planned; archive afterwards:', ARCHIVE)
    sys.exit()
if os.path.exists(LOG):
    raise SystemExit('MOVE_LOG.csv exists: already applied?')
with open(LOG, 'w', newline='') as fh:
    log = csv.writer(fh); log.writerow(['from', 'to'])
    for a, b in moves:
        move(a, b, log)
    for d in ARCHIVE:   # whatever is left of the old folders: duplicates, superseded and empty layers, tables, locks
        if os.path.isdir(os.path.join(ROOT, d)):
            move(os.path.join(ROOT, d), os.path.join(ROOT, '9_archive', d), log)
print('applied; log in', LOG)

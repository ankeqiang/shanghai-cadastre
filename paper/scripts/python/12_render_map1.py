"""Map 1 (reference map): style Map1_reference.gpkg, build the print layout, save Map1_reference.qgz and render previews.

Run through run_map1.sh (QGIS 4.2 bundle, headless). Output folder: JHG_Tables_Figures/V6_maps/.
Layout (one page, 190 x 235 mm, Elsevier full width):
  (a) the whole settlement, ~1:75,000, with district names, waters, landmarks and context areas;
  (b) detail of the Central and Northern districts, ~1:28,000, where the named streets are labelled;
  locator of greater Shanghai, legend, scale bars and north arrow in the lower-right column.
Every label can be dragged in QGIS: the hand-placed ones are points in the 'places' layer.
PDF export crashes in headless QGIS on macOS (as with V5), so this writes PNG (300 dpi) and SVG; export the
final PDF / 600-dpi TIFF from Project > Layouts > Map1_reference in QGIS desktop.
"""
import sys, os
from qgis.core import *
from qgis.PyQt.QtGui import QColor, QFont
from qgis.PyQt.QtCore import QRectF, Qt

D = os.path.abspath(sys.argv[1])
GPKG = os.path.join(D, 'Map1_reference.gpkg')
app = QgsApplication([], False); app.initQgis()
prj = QgsProject.instance(); prj.setCrs(QgsCoordinateReferenceSystem('EPSG:32651'))
prj.setFileName(os.path.join(D, 'Map1_reference.qgz'))
prj.writeEntryBool('Paths', '/Absolute', False)
MM = Qgis.LayoutUnit.Millimeters
FONT = 'Helvetica'                       # Figures 1-3 use the R 'sans' family (Helvetica on macOS)
INK, MID, LIGHT = QColor('#1f1f1e'), QColor('#5f5e58'), QColor('#9a9992')
WATER_C = '#d7e3ea'

# extents (EPSG:32651)
EXT_A = QgsRectangle(348450, 3453950, 363050, 3462250)   # whole settlement + Outside Roads + walled city
EXT_B = QgsRectangle(353560, 3455780, 356640, 3459380)   # Central and Northern districts
EXT_L = QgsRectangle(343000, 3449000, 366500, 3467500)   # locator

def layer(name, title):
    l = QgsVectorLayer(f'{GPKG}|layername={name}', title, 'ogr')
    assert l.isValid(), name
    prj.addMapLayer(l)
    return l

def tf(size, color=INK, italic=False, bold=False, buffer=True, spacing=0.0, caps=False):
    t = QgsTextFormat(); f = QFont(FONT); f.setItalic(italic); f.setBold(bold)
    if spacing:
        f.setLetterSpacing(QFont.SpacingType.AbsoluteSpacing, spacing)
    t.setFont(f); t.setSize(size); t.setSizeUnit(Qgis.RenderUnit.Points); t.setColor(color)
    if caps:
        t.setCapitalization(Qgis.Capitalization.AllUppercase)
    if buffer:
        b = QgsTextBufferSettings(); b.setEnabled(True); b.setSize(0.7); b.setColor(QColor(255, 255, 255, 230)); t.setBuffer(b)
    return t

def single(l, sym):
    l.setRenderer(QgsSingleSymbolRenderer(sym))

def fill(color='0,0,0,0', outline='no', ow='0.2', ostyle='solid'):
    return QgsFillSymbol.createSimple({'color': color, 'outline_color': outline if outline != 'no' else '0,0,0,0',
                                       'outline_width': ow, 'outline_style': 'no' if outline == 'no' else ostyle})

def line(color, width, style='solid', cap='round'):
    return QgsLineSymbol.createSimple({'color': color, 'width': str(width), 'line_style': style, 'capstyle': cap, 'joinstyle': 'round'})

# ------------------------------------------------------------------------------------------------ layers & styles
terr = layer('territories', 'French Concession and walled city')
terr.setSubsetString("territory <> 'International Settlement'")
single(terr, fill('#ecebe6', '#9a9992', '0.25', 'dash'))

ctx = layer('streets_context', 'Streets outside the settlements (context)')
single(ctx, line('#d2d1cb', 0.12))

water = layer('water', 'Water')
single(water, fill(WATER_C, '#a9bcc8', '0.1'))

rc = layer('racecourse', 'Racecourse')
single(rc, fill('#dfe6d3', '#8f9a7e', '0.2'))

streets = layer('streets_1939', 'Streets, 1939')
single(streets, line('#bdbcb5', 0.13))

named = layer('streets_named', 'Streets named in the text')
single(named, line('#3d3d3a', 0.45))
ls = QgsPalLayerSettings(); ls.fieldName = 'label'; ls.placement = Qgis.LabelPlacement.Curved
ls.setFormat(tf(6.2, INK, italic=True))
lns = ls.lineSettings(); lns.setMergeLines(True)
lns.setPlacementFlags(Qgis.LabelLinePlacementFlag.AboveLine | Qgis.LabelLinePlacementFlag.BelowLine)
ls.setLineSettings(lns)
ls.scaleVisibility = True; ls.maximumScale = 1; ls.minimumScale = 45000      # street names only in panel (b)
named.setLabeling(QgsVectorLayerSimpleLabeling(ls)); named.setLabelsEnabled(True)

cr = layer('consular_row', 'Consular Row (Whangpoo Road)')
single(cr, line('#8a3b2e', 0.9))

isl = layer('territories', 'International Settlement boundary')
isl.setSubsetString("territory = 'International Settlement'")
single(isl, fill('0,0,0,0', '#1f1f1e', '0.55'))

dist = layer('districts', 'District boundaries, 1899')
single(dist, fill('0,0,0,0', '#5f5e58', '0.3', 'dash'))

places = layer('places', 'Places and landmarks')
# landmark = small dark dot; other kinds have no symbol (label only)
lm = QgsMarkerSymbol.createSimple({'name': 'circle', 'color': '#8a3b2e', 'outline_color': 'white', 'outline_width': '0.15', 'size': '1.4'})
none = QgsMarkerSymbol.createSimple({'name': 'circle', 'color': '0,0,0,0', 'outline_style': 'no', 'size': '0.1'})
cats = [QgsRendererCategory('landmark', lm, 'Landmark named in the text')]
for k in ('district', 'area', 'water'):
    cats.append(QgsRendererCategory(k, none.clone(), k, False))
places.setRenderer(QgsCategorizedSymbolRenderer('kind', cats))

def rule_label(expr, fmt, placement=Qgis.LabelPlacement.OverPoint, maxscale_den=None, dist_mm=0, quad=None):
    s = QgsPalLayerSettings(); s.fieldName = 'label'; s.placement = placement; s.setFormat(fmt)
    if placement == Qgis.LabelPlacement.AroundPoint:
        s.dist = dist_mm
    if quad is not None:
        s.quadOffset = quad
    if maxscale_den:
        s.scaleVisibility = True; s.maximumScale = 1; s.minimumScale = maxscale_den
    s.multilineAlign = Qgis.LabelMultiLineAlignment.Center
    s.wrapChar = '|'
    r = QgsRuleBasedLabeling.Rule(s); r.setFilterExpression(expr)
    return r

root = QgsRuleBasedLabeling.Rule(QgsPalLayerSettings())
root.appendChild(rule_label("kind='district'", tf(7.5, INK, bold=True, spacing=0.8)))
root.appendChild(rule_label("kind='water'", tf(7, QColor('#4f6b7c'), italic=True)))
root.appendChild(rule_label("kind='area'", tf(6.5, MID, italic=True)))
root.appendChild(rule_label("kind='landmark'", tf(6.3, QColor('#6e2c22'), bold=False), Qgis.LabelPlacement.AroundPoint, dist_mm=0.8))
places.setLabeling(QgsRuleBasedLabeling(root)); places.setLabelsEnabled(True)

# Racecourse label
rcl = QgsPalLayerSettings(); rcl.fieldName = 'label'; rcl.placement = Qgis.LabelPlacement.OverPoint
rcl.setFormat(tf(6.3, QColor('#55603f'), italic=True))
rc.setLabeling(QgsVectorLayerSimpleLabeling(rcl)); rc.setLabelsEnabled(True)

# drawing order (top first) for the map items
STACK = [places, dist, isl, cr, named, streets, rc, water, ctx, terr]
LOCATOR = [isl, terr, water, ctx]

# ------------------------------------------------------------------------------------------------ layout
lay = QgsPrintLayout(prj); lay.initializeDefaults(); lay.setName('Map1_reference')
PW, PH = 190, 235
lay.pageCollection().page(0).setPageSize(QgsLayoutSize(PW, PH, MM))

def add_map(x, y, w, h, ext, layers, frame=True, sid=''):
    m = QgsLayoutItemMap(lay); m.setRect(QRectF(0, 0, 10, 10))
    lay.addLayoutItem(m)
    m.attemptMove(QgsLayoutPoint(x, y, MM)); m.attemptResize(QgsLayoutSize(w, h, MM))
    m.setLayers(layers); m.setKeepLayerSet(True); m.setExtent(ext)
    m.setFrameEnabled(frame); m.setFrameStrokeColor(LIGHT); m.setFrameStrokeWidth(QgsLayoutMeasurement(0.25, MM))
    m.setBackgroundColor(QColor('#ffffff'))
    if sid:
        m.setId(sid)
    return m

def label(text, x, y, size=8, bold=True, color=INK, w=None):
    t = QgsLayoutItemLabel(lay); t.setText(text)
    t.setTextFormat(tf(size, color, bold=bold, buffer=False))
    lay.addLayoutItem(t); t.adjustSizeToText()
    if w:
        t.attemptResize(QgsLayoutSize(w, t.sizeWithUnits().height(), MM))
    t.attemptMove(QgsLayoutPoint(x, y, MM))
    return t

def scalebar(m, x, y, seg_m, nseg, li=False):
    sb = QgsLayoutItemScaleBar(lay); sb.setStyle('Single Box'); sb.setLinkedMap(m)
    if li:   # 1 li = 576 m in the treaty-port convention used for Shanghai (1,800 chi of 0.32 m)
        sb.setUnits(Qgis.DistanceUnit.Meters); sb.setMapUnitsPerScaleBarUnit(576); sb.setUnitLabel('li')
    else:
        sb.setUnits(Qgis.DistanceUnit.Meters); sb.setUnitLabel('m')
    sb.setNumberOfSegments(nseg); sb.setNumberOfSegmentsLeft(0); sb.setUnitsPerSegment(seg_m)
    sb.setHeight(1.3); sb.setLineWidth(0.2); sb.setTextFormat(tf(6, buffer=False))
    sb.setFillColor(QColor('#3d3d3a')); sb.setFillColor2(QColor('white'))
    lay.addLayoutItem(sb); sb.attemptMove(QgsLayoutPoint(x, y, MM))
    return sb

M = 5
# (a) whole settlement
aw = PW - 2 * M
ah = aw * EXT_A.height() / EXT_A.width()
mA = add_map(M, M, aw, ah, EXT_A, STACK, sid='map_a')
label('a', M + 1.5, M + 1.0, 9)
# frame of (b) drawn on (a)
ov = QgsLayoutItemMapOverview('b', mA); mA.overviews().addOverview(ov)
# (b) Central and Northern detail
by = M + ah + 4
bw = 110
bh = bw * EXT_B.height() / EXT_B.width()
mB = add_map(M, by, bw, bh, EXT_B, STACK, sid='map_b')
label('b', M + 1.5, by + 1.0, 9)
ov.setLinkedMap(mB)
ov.setFrameSymbol(fill('0,0,0,0', '#8a3b2e', '0.35'))
# locator
lx = M + bw + 5; lw = PW - M - lx
lh = lw * EXT_L.height() / EXT_L.width()
mL = add_map(lx, by, lw, lh, EXT_L, LOCATOR, sid='locator')
lov = QgsLayoutItemMapOverview('a', mL); mL.overviews().addOverview(lov); lov.setLinkedMap(mA)
lov.setFrameSymbol(fill('0,0,0,0', '#8a3b2e', '0.3'))
label('Greater Shanghai', lx + 1.5, by + 1.2, 6.5, bold=False, color=MID)
PH = min(PH, by + bh + M)
lay.pageCollection().page(0).setPageSize(QgsLayoutSize(PW, PH, MM))

# legend
lg = QgsLayoutItemLegend(lay); lg.setLinkedMap(mA); lg.setAutoUpdateModel(False); lg.setTitle('')
lt = QgsLayerTree()
for l in [isl, dist, named, cr, streets, rc, water, terr, places]:
    lt.addLayer(l)
lg.model().setRootGroup(lt)
for st in (Qgis.LegendComponent.Group, Qgis.LegendComponent.Subgroup, Qgis.LegendComponent.SymbolLabel):
    lg.rstyle(st).setTextFormat(tf(6.5, buffer=False))
lg.setSymbolHeight(2.6); lg.setSymbolWidth(5); lg.setColumnCount(1)
lay.addLayoutItem(lg)
# show the places layer only through its landmark class
lg.adjustBoxSize()
lg.attemptMove(QgsLayoutPoint(lx, by + lh + 3, MM))
# legend nodes: hide the non-landmark categories of 'places'
lgm = lg.model()
nl = lgm.rootGroup().findLayer(places.id())
QgsMapLayerLegendUtils.setLegendNodeOrder(nl, [0])
lgm.refreshLayerLegend(nl)
lg.adjustBoxSize()

# scale bars and north arrow
sbA = scalebar(mA, M + 3, M + ah - 7, 1000, 2)
sbB = scalebar(mB, M + 3, by + bh - 13, 250, 2)
sbB2 = scalebar(mB, M + 3, by + bh - 7, 576 / 2, 2, li=True)
sbB2.setUnitsPerSegment(0.5)
na = QgsLayoutItemPicture(lay); na.setPicturePath(':/images/north_arrows/layout_default_north_arrow.svg')
lay.addLayoutItem(na); na.attemptResize(QgsLayoutSize(4.5, 7, MM)); na.attemptMove(QgsLayoutPoint(PW - M - 7, M + 2, MM))

prj.layoutManager().addLayout(lay)
prj.write()
print('written', prj.fileName())

ex = QgsLayoutExporter(lay)
im = QgsLayoutExporter.ImageExportSettings(); im.dpi = 300
r1 = ex.exportToImage(os.path.join(D, 'Map1_reference_DRAFT.png'), im)
r2 = ex.exportToSvg(os.path.join(D, 'Map1_reference_DRAFT.svg'), QgsLayoutExporter.SvgExportSettings())
print('png', r1, 'svg', r2, 'page', PW, 'x', round(PH, 1), 'mm',
      'scale a 1:%d' % round(mA.scale(), -2), 'b 1:%d' % round(mB.scale(), -2))
sys.stdout.flush()
os._exit(0)

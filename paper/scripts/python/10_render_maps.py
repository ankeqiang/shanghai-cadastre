"""Draft Maps 2-4 (+1920) from V5_maps.gpkg and save an editable QGIS project with one layout per map.
QT_QPA_PLATFORM=offscreen PROJ_LIB=... /Applications/QGIS.app/Contents/MacOS/bin/python3 10_render_maps.py <V5_maps dir> <styles dir>
"""
import sys, os
from qgis.core import *
from qgis.PyQt.QtGui import QColor, QFont
from qgis.PyQt.QtCore import QRectF

D, STY = sys.argv[1], sys.argv[2]
GPKG = os.path.join(D, 'V5_maps.gpkg')
QgsApplication.setPrefixPath('/Applications/QGIS.app/Contents/MacOS', True)
app = QgsApplication([], False); app.initQgis()
prj = QgsProject.instance(); prj.setCrs(QgsCoordinateReferenceSystem('EPSG:32651'))
prj.setFileName(os.path.join(D, 'V5_maps.qgz'))
INK = QColor('#1f1f1e')

def gl(name, title):
    l = QgsVectorLayer(f'{GPKG}|layername={name}', title, 'ogr')
    assert l.isValid(), name
    prj.addMapLayer(l)
    return l

def textfmt(size, color=INK, italic=False, bold=False, buffer=True):
    tf = QgsTextFormat(); f = QFont('Helvetica'); f.setItalic(italic); f.setBold(bold); tf.setFont(f)
    tf.setSize(size); tf.setSizeUnit(QgsUnitTypes.RenderPoints); tf.setColor(color)
    if buffer:
        b = QgsTextBufferSettings(); b.setEnabled(True); b.setSize(0.6); b.setColor(QColor(255, 255, 255, 220)); tf.setBuffer(b)
    return tf

# ---------------------------------------------------------------- base layers
water = gl('water', 'Water')
water.setRenderer(QgsSingleSymbolRenderer(QgsFillSymbol.createSimple({'color': '#dfe7ec', 'outline_style': 'no'})))
streets = gl('streets_1939', 'Streets (1939)')
streets.setRenderer(QgsSingleSymbolRenderer(QgsLineSymbol.createSimple({'color': '#bdbcb5', 'width': '0.15'})))
KEY = "'BUND','NANKING','FOOCHOW','CANTON','FUKIEN','KIANGSE','TIENTSIN','SZECHUEN','HONAN','DIXWELL'"
ls = QgsPalLayerSettings()
ls.fieldName = f"CASE WHEN upper(\"NAME\") IN ({KEY}) THEN CASE WHEN upper(\"NAME\")='BUND' THEN 'The Bund' ELSE title(\"NAME\") || ' Rd' END END"
ls.isExpression = True; ls.placement = QgsPalLayerSettings.Line
ls.setFormat(textfmt(6.2, QColor('#3d3d3a'), italic=True))
lns = ls.lineSettings(); lns.setMergeLines(True); ls.setLineSettings(lns)
streets.setLabeling(QgsVectorLayerSimpleLabeling(ls)); streets.setLabelsEnabled(True)

dist = gl('districts_1933', 'Districts')
dist.setRenderer(QgsSingleSymbolRenderer(QgsFillSymbol.createSimple({'color': '0,0,0,0', 'outline_color': '#3d3d3a', 'outline_width': '0.35'})))
dl = QgsPalLayerSettings(); dl.fieldName = 'District'; dl.placement = QgsPalLayerSettings.OverPoint
dl.setFormat(textfmt(8.5, INK, bold=True))
dist.setLabeling(QgsVectorLayerSimpleLabeling(dl)); dist.setLabelsEnabled(True)

def lots(year):
    l = gl(f'lots_{year}', f'Assessed value per mu, {year} (taels)')
    l.loadNamedStyle(os.path.join(STY, 'value_class.qml'))
    return l
YEARS = [1903, 1907, 1911, 1916, 1920, 1924, 1930, 1933]
L = {y: lots(y) for y in YEARS}
chg = gl('change_1920_1933', 'Annual change in value per mu, 1920–1933')
chg.loadNamedStyle(os.path.join(STY, 'change_class.qml'))
hatch = gl('change_1920_1933', 'Area changed 1920–1933 (hatched)')
hatch.setSubsetString('"same_area" = 0')
hl = QgsLinePatternFillSymbolLayer(); hl.setLineAngle(45); hl.setDistance(0.7); hl.setLineWidth(0.12); hl.setColor(QColor('#3d3d3a'))
hs = QgsFillSymbol(); hs.changeSymbolLayer(0, hl)
hatch.setRenderer(QgsSingleSymbolRenderer(hs))

frame = dist.extent(); frame.grow(250)

# ---------------------------------------------------------------- layouts
MM = QgsUnitTypes.LayoutMillimeters
def layout(name, layers, legend_layers):
    lay = QgsPrintLayout(prj); lay.initializeDefaults(); lay.setName(name)
    lay.pageCollection().page(0).setPageSize(QgsLayoutSize(190, 150, MM))
    m = QgsLayoutItemMap(lay); m.setRect(QRectF(0, 0, 10, 10))
    m.attemptMove(QgsLayoutPoint(5, 5, MM)); m.attemptResize(QgsLayoutSize(180, 104, MM))
    m.setLayers(layers); m.setKeepLayerSet(True); m.setExtent(frame); m.setFrameEnabled(True)
    m.setFrameStrokeColor(QColor('#9a9992')); m.setFrameStrokeWidth(QgsLayoutMeasurement(0.2, MM))
    lay.addLayoutItem(m)
    lg = QgsLayoutItemLegend(lay); lg.setLinkedMap(m); lg.setAutoUpdateModel(False)
    root = QgsLayerTree()
    for l in legend_layers:
        root.addLayer(l)
    lg.model().setRootGroup(root); lg.setTitle('')
    for st in (QgsLegendStyle.Group, QgsLegendStyle.Subgroup, QgsLegendStyle.SymbolLabel):
        lg.rstyle(st).setFont(QFont('Helvetica', 7))
    lg.setSplitLayer(True); lg.setColumnCount(4); lg.setEqualColumnWidth(False); lg.setSymbolHeight(2.6); lg.setSymbolWidth(4.5)
    lay.addLayoutItem(lg); lg.attemptMove(QgsLayoutPoint(5, 112, MM)); lg.adjustBoxSize()
    sb = QgsLayoutItemScaleBar(lay); sb.setStyle('Single Box'); sb.setLinkedMap(m)
    sb.setUnits(QgsUnitTypes.DistanceMeters); sb.setUnitLabel('m'); sb.setNumberOfSegments(2); sb.setNumberOfSegmentsLeft(0)
    sb.setUnitsPerSegment(500); sb.setHeight(1.5); sb.setTextFormat(textfmt(6.5, buffer=False))
    lay.addLayoutItem(sb); sb.attemptMove(QgsLayoutPoint(148, 97, MM))
    na = QgsLayoutItemPicture(lay); na.setPicturePath(':/images/north_arrows/layout_default_north_arrow.svg')
    lay.addLayoutItem(na); na.attemptResize(QgsLayoutSize(6, 9, MM)); na.attemptMove(QgsLayoutPoint(176, 8, MM))
    tag = QgsLayoutItemLabel(lay); tag.setText('DRAFT'); tag.setFont(QFont('Helvetica', 7)); tag.setFontColor(QColor('#b0b0aa'))
    lay.addLayoutItem(tag); tag.adjustSizeToText(); tag.attemptMove(QgsLayoutPoint(7, 7, MM))
    prj.layoutManager().addLayout(lay)
    ex = QgsLayoutExporter(lay)
    # PDF export crashes in headless Qt on macOS; SVG is the vector draft (export PDF from QGIS desktop for submission)
    ex.exportToSvg(os.path.join(D, f'{name}.svg'), QgsLayoutExporter.SvgExportSettings())
    im = QgsLayoutExporter.ImageExportSettings(); im.dpi = 300
    ex.exportToImage(os.path.join(D, f'{name}.png'), im)
    return lay

base_top = [dist, streets]
layout('Map2_value_1903_DRAFT', base_top + [L[1903], water], [L[1903]])
layout('Map3_value_1933_DRAFT', base_top + [L[1933], water], [L[1933]])
layout('Map4_change_1920-1933_DRAFT', base_top + [hatch, chg, water], [chg, hatch])
for i, y in enumerate(YEARS, 1):
    layout(f'S{i}_value_{y}_DRAFT', base_top + [L[y], water], [L[y]])
prj.write()
print('written', prj.fileName())
app.exitQgis()

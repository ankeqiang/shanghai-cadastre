"""Write QGIS categorized styles (.qml) for the V5 maps. usage: python -I 08_qml_styles.py <outdir>"""
import sys, os
from xml.sax.saxutils import escape
OUT = sys.argv[1]; os.makedirs(OUT, exist_ok=True)
def rgb(h): h = h.lstrip('#'); return ','.join(str(int(h[i:i + 2], 16)) for i in (0, 2, 4)) + ',255'
def qml(field, cats, nodata_label):
    cats = cats + [('', nodata_label, '#e4e3df')]
    c = '\n'.join(f'   <category render="true" value="{v}" label="{escape(l)}" symbol="{i}"/>' for i, (v, l, _) in enumerate(cats))
    s = '\n'.join(f'''   <symbol type="fill" name="{i}" alpha="1" clip_to_extent="1" force_rhr="0">
    <layer class="SimpleFill" pass="0" locked="0" enabled="1">
     <Option type="Map">
      <Option type="QString" name="color" value="{rgb(col)}"/>
      <Option type="QString" name="outline_color" value="255,255,255,255"/>
      <Option type="QString" name="outline_style" value="solid"/>
      <Option type="QString" name="outline_width" value="0.08"/>
      <Option type="QString" name="outline_width_unit" value="MM"/>
      <Option type="QString" name="style" value="solid"/>
      <Option type="QString" name="joinstyle" value="miter"/>
     </Option>
    </layer>
   </symbol>''' for i, (_, _, col) in enumerate(cats))
    return f'''<!DOCTYPE qgis PUBLIC 'http://mrcc.com/qgis.dtd' 'SYSTEM'>
<qgis version="3.20.2-Odense" styleCategories="Symbology">
 <renderer-v2 type="categorizedSymbol" attr="{field}" symbollevels="0" enableorderby="0" forceraster="0">
  <categories>
{c}
  </categories>
  <symbols>
{s}
  </symbols>
 </renderer-v2>
</qgis>
'''
# value classes: single-hue blue ramp, light -> dark (prints as monotonic grey)
BLUE = ['#cde2fb', '#9ec5f4', '#6da7ec', '#3987e5', '#256abf', '#184f95', '#0d366b']
VL = ['< 2,000', '2,000–4,999', '5,000–9,999', '10,000–19,999', '20,000–49,999', '50,000–99,999', '≥ 100,000']
open(os.path.join(OUT, 'value_class.qml'), 'w').write(qml('value_class', [(str(i + 1), VL[i], BLUE[i]) for i in range(7)], 'not matched / no value'))
# change classes: single-hue orange ramp (distinct hue so readers never confuse level and change)
ORANGE = ['#fde0c5', '#f9b98a', '#f28c4f', '#d95926', '#9c3a12']
CL = ['< 5 %', '5–9.9 %', '10–14.9 %', '15–19.9 %', '≥ 20 %']
open(os.path.join(OUT, 'change_class.qml'), 'w').write(qml('change_class', [(str(i + 1), CL[i], ORANGE[i]) for i in range(5)], 'not comparable (new, merged or renumbered)'))
print('ok')

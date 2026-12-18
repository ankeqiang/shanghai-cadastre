import pickle, docx, pandas as pd, sys
from docx.shared import Pt, RGBColor
from docx.enum.text import WD_COLOR_INDEX
T=pickle.load(open(sys.argv[4]+'T.pkl','rb'))
V6=docx.Document(sys.argv[1]); old=[[[c.text.strip() for c in r.cells] for r in tb.rows] for tb in V6.tables]
caps={'Table 1':'Table 1. Sources and survey selection: land assessments of the International Settlement, 1899–1933.',
'Table 2':'Table 2. Valuation regimes: assessed land in the International Settlement, 1903–1933 (taels).',
'Table 3':'Table 3. Repeat-valuation index: median annual change in assessed value per mu on lots of unchanged area, by interval and district (per cent).',
'Table 4':'Table 4. District panel: median assessed value per mu (taels), assessed area, shares of area and value, and burden index, International Settlement, 1903–1933.',
'Table 5':'Table 5. Concentration of registered ownership by area held, International Settlement, 1903–1933.'}
d=docx.Document(); st=d.styles['Normal']; st.font.name='Times New Roman'; st.font.size=Pt(10)
d.add_heading('V6 Tables 1–5, recomputed from Shanghai_cadastre_V5.xlsx (1930 Central corrected)',1)
d.add_paragraph('Only the 1930 rows (and the 1924–1930 and 1930–1933 intervals in Table 3) change. Highlighted cells differ from the tables in Shanghai_Cadastre_JHG_V6.docx (18 December 2026). All other cells reproduce V6 exactly.')
with pd.ExcelWriter(sys.argv[2]) as xw:
  for (k,rows),o in zip(T.items(),old):
    d.add_paragraph(caps[k]).runs[0].bold=True
    tb=d.add_table(rows=len(rows),cols=len(rows[0])); tb.style='Table Grid'
    for i,r in enumerate(rows):
        for j,v in enumerate(r):
            run=tb.cell(i,j).paragraphs[0].add_run(v)
            if i==0: run.bold=True
            elif o[i][j]!=v: run.font.highlight_color=WD_COLOR_INDEX.YELLOW
    if k=='Table 4': d.add_paragraph('Note: burden index = share of value ÷ share of area.')
    d.add_paragraph('')
    pd.DataFrame(rows[1:],columns=rows[0]).to_excel(xw,sheet_name=k,index=False)
d.add_heading('Text in V6 that depends on the 1930 figures',2)
for s in [
 '§2 (Sources, survey selection): "One survey is incomplete: in 1930 the Central District ledger gives a value for only 211 of its 856 lots, so that settlement-wide values for 1930 are not reported and Central District values for that year are indicative only." This sentence no longer applies: all 784 Central lots of 1930 are now valued. Suggested: delete it, or replace with a sentence noting that the 1930 Central ledger was re-transcribed in full.',
 '"36,763 lot records" (§2 twice, and the response to reviewers twice, General and R1.4) becomes 36,691 (1930 now has 5,798 lots instead of 5,870, because the 1930 Central ledger was re-transcribed: 784 lots instead of 856 rows).',
 '§3: "11.9 per cent between 1930 and 1933" becomes 11.2 per cent. The response (R3.2) has the same figure: "11.9 per cent in 1930–33" becomes 11.2.',
 '§3: "12.2 per cent between 1924 and 1930" and "15.7 per cent" are unchanged.',
 '§4 Central District: "7 per cent a year on revalued lots between 1930 and 1933, the second lowest of the four districts" remains correct (7.2).',
 '§4 Western District: "18,000 in 1930 ... 17 per cent a year between 1924 and 1930" unchanged.',
 'Burden: Central 1930 burden index is 4.13, so "three to four times the average burden" is slightly exceeded in 1930 (as in 1920, 4.03 and 1924, 4.01). Western share of value 1930 is 27.6 per cent, consistent with "rose from 17 to 29 per cent" between 1924 and 1933.',
 'Feetham check (§2 and R3.2): the database now gives 1930 totals of Tls 577.4 million for the settlement (Feetham: 597.2 million, database 3.3 per cent short) and Tls 214.8 million on 1,966 mu for Central (printed schedule: 234.7 million on 2,175.984 mow, database 8.5 per cent short in value and 9.7 per cent in area).',
 'Table 5, 1930 row: registered owners 649 (was 658). The text only cites 1903, 1911 and 1933 values, which are unchanged.']:
    d.add_paragraph(s, style='List Bullet')
d.save(sys.argv[3])

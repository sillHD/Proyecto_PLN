"""Exportaciones del resultado recibido, sin recalcular métricas."""
from io import BytesIO,StringIO
import csv
from xml.sax.saxutils import escape
from reports.csv_report import safe


def sections(s):
    yield 'Alcance', ['Campo','Valor'], [(k,s[k]) for k in ('analysis_id','snapshot_id','source','generated_at','cutoff','scope','target_id','coverage','narrative')]+list(s['filters'].items())+ [('Advertencia',w) for w in s['warnings']]
    for name,key,fields in [('Métricas','metrics',['inspected','nonconforming','rate','unit']),('Grupos','groups',['group','inspected','nonconforming','rate']),('Defectos','defects',['defect','count','unit']),('Serie','series',['date','inspected','nonconforming','rate']),('Trazabilidad','trace',['lot_id','supplier'])]:
        if key == 'trace' and any(
            'record_id' in r for r in s[key]
        ):
            fields = [
                'record_id',
                'lot_id',
                'source',
                'stage',
                'outcome',
                'updated_at',
                'version'
            ]

        yield name,fields,[[r.get(k) for k in fields] for r in s[key]]


def csv_quality(s):
    o=StringIO(); w=csv.writer(o)
    for name,cols,rows in sections(s):
        w.writerow([name]); w.writerow(cols)
        for row in rows: w.writerow([safe(v) for v in row])
    return o.getvalue().encode('utf-8-sig')


def excel_quality(s):
    from openpyxl import Workbook
    from openpyxl.styles import Font,PatternFill,Alignment
    wb=Workbook(); wb.remove(wb.active)
    for name,cols,rows in sections(s):
        ws=wb.create_sheet(name); ws.append(cols); ws.freeze_panes='A2'
        for row in rows: ws.append([safe(v) for v in row])
        for cell in ws[1]: cell.font=Font(bold=True,color='FFFFFF'); cell.fill=PatternFill('solid',fgColor='253B53')
        for col in ws.columns: ws.column_dimensions[col[0].column_letter].width=25 if name!='Alcance' or col[0].column==1 else 95
        if 'rate' in cols:
            for cells in ws.iter_rows(min_row=2): cells[cols.index('rate')].number_format='0.0%'
        if name=='Alcance':
            for row in ws.iter_rows(min_row=2):
                row[1].alignment=Alignment(wrap_text=True); ws.row_dimensions[row[0].row].height=48
    out=BytesIO(); wb.save(out); return out.getvalue()


def pdf_quality(s):
    from reportlab.platypus import SimpleDocTemplate,Paragraph,Spacer,Table,TableStyle
    from reportlab.lib.styles import getSampleStyleSheet
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import A4
    from reportlab.graphics.shapes import Drawing,Rect,String
    styles=getSampleStyleSheet(); out=BytesIO(); story=[Paragraph('Bodega IA | Análisis de calidad',styles['Title'])]
    def p(v): return Paragraph(escape(str(v if v is not None else 'Sin datos')),styles['BodyText'])
    for name,cols,rows in sections(s):
        story.append(Paragraph(name,styles['Heading2']))
        data=[[p(c) for c in cols]]+[[p(f'{v:.1%}' if c=='rate' and v is not None else v) for c,v in zip(cols,row)] for row in rows]
        widths=[115,365] if name=='Alcance' else [480/len(cols)]*len(cols)
        t=Table(data,colWidths=widths,repeatRows=1); t.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,0),colors.lightgrey),('VALIGN',(0,0),(-1,-1),'TOP'),('LINEBELOW',(0,0),(-1,-1),.25,colors.lightgrey)])); story.extend([t,Spacer(1,8)])
        if name=='Grupos':
            d=Drawing(480,30*len(rows)+10)
            for i,(g,n,k,r) in enumerate(rows):
                y=30*(len(rows)-i-1)+5; d.add(String(0,y+5,str(g),fontSize=9));
                if r is not None: d.add(Rect(130,y,300*r,14,fillColor=colors.HexColor('#487CBF'),strokeColor=None)); d.add(String(135+300*r,y+3,f'{r:.1%}',fontSize=9))
                else: d.add(String(130,y+3,'Sin datos',fontSize=9))
            story.append(d)
    SimpleDocTemplate(out,pagesize=A4,leftMargin=48,rightMargin=48,topMargin=36,bottomMargin=36).build(story); return out.getvalue()

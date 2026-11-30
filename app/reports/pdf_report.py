from io import BytesIO
from xml.sax.saxutils import escape
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.graphics.shapes import Drawing, Rect, String
from views.dashboard import display_value


def pdf_bytes(s):
    out=BytesIO(); styles=getSampleStyleSheet(); normal=styles['BodyText']
    def p(x): return Paragraph(escape(str(x)),normal)
    story=[Paragraph('Bodega IA | Indicadores operativos',styles['Title']),p(s['scope']),p(s['period']),p('Generado: '+s['generated_at']),p('Corte del dominio: sin datos'),p('Filtros: '+', '.join(f'{k}: {v}' for k,v in s['filters'].items())),Spacer(1,10)]
    rows=[['Indicador','Valor','Fórmula','Denom.']]+[[p(m['indicador']),p(display_value(m)),p(m['formula']),p(m['denominador'] if m['denominador'] is not None else 'Sin datos')] for m in s['metrics']]
    def table(rows,widths):
        t=Table(rows,colWidths=widths,repeatRows=1); t.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,0),colors.HexColor('#253B53')),('TEXTCOLOR',(0,0),(-1,0),colors.white),('VALIGN',(0,0),(-1,-1),'TOP'),('LINEBELOW',(0,0),(-1,-1),.25,colors.lightgrey)])); return t
    story.extend([table(rows,[120,75,205,50]),Spacer(1,12)])
    if s['rows']:
        d=Drawing(450,90)
        for i,r in enumerate(s['rows']):
            y=55-i*30; label={'conforming':'Conforme','held':'Retenida'}[r['quality_status']]; d.add(String(0,y+5,label,fontSize=10)); d.add(Rect(80,y,r['quantity']*7,15,fillColor=colors.HexColor('#487CBF'),strokeColor=None)); d.add(String(85+r['quantity']*7,y+4,str(r['quantity']),fontSize=10))
        story.extend([p('Distribución filtrada (piezas)'),d,table([['Lote','Referencia','Ubicación','Calidad','Cantidad']]+[[p(r['lot_id']),p(r['reference_id'] or 'Sin datos'),p(r['location'] or 'Sin datos'),p({'conforming':'Conforme','held':'Retenida'}[r['quality_status']]),p(str(r['quantity'])+' '+r['unit'])] for r in s['rows']],[80,85,85,100,100])])
    for w in s['warnings']: story.append(p(w))
    SimpleDocTemplate(out,pagesize=A4,rightMargin=65,leftMargin=65,topMargin=40,bottomMargin=40).build(story); return out.getvalue()

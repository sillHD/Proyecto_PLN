from io import BytesIO
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill
from reports.csv_report import safe


def excel_bytes(s):
    wb=Workbook(); meta=wb.active; meta.title='Alcance'
    meta.append(['Campo','Valor'])
    for k in ('scope','generated_at','cutoff','period'): meta.append([k,safe(s[k])])
    for k,v in s['filters'].items(): meta.append([k,safe(v)])
    for w in s['warnings']: meta.append(['Advertencia',safe(w)])
    ws=wb.create_sheet('Indicadores'); ws.append(['Indicador','Valor','Unidad','Fórmula','Denominador'])
    for m in s['metrics']:
        ws.append([safe(v) for v in m.values()])
        if m['unidad']=='tasa': ws.cell(ws.max_row,2).number_format='0.0%'
    inv=wb.create_sheet('Inventario'); inv.append(['lot_id','reference_id','location','quality_status','quantity','unit'])
    for r in s['rows']: inv.append([safe(v) for v in r.values()])
    for sheet,widths in [(meta,[24,95]),(ws,[32,16,15,65,18]),(inv,[20,20,20,24,15,15])]:
        sheet.freeze_panes='A2'
        for cell in sheet[1]: cell.font=Font(bold=True,color='FFFFFF'); cell.fill=PatternFill('solid',fgColor='253B53')
        for i,width in enumerate(widths,1): sheet.column_dimensions[chr(64+i)].width=width
    out=BytesIO(); wb.save(out); return out.getvalue()

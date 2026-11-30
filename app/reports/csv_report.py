import csv
import io


def safe(value):
    if isinstance(value,str) and (value.lstrip().startswith(('=','+','-','@')) or value.startswith(('\t','\r','\n'))): return "'"+value
    return value


def csv_bytes(s):
    out=io.StringIO(); w=csv.writer(out)
    def row(*values): w.writerow([safe(v) for v in values])
    for k in ('scope','generated_at','cutoff','period'): row(k,s[k] if s[k] is not None else 'Sin datos')
    for k,v in s['filters'].items(): row(k,v)
    for warning in s['warnings']: row('Advertencia',warning)
    row('Indicador','Valor','Unidad','Fórmula','Denominador')
    for m in s['metrics']: row(*m.values())
    row('lot_id','reference_id','location','quality_status','quantity','unit')
    for r in s['rows']: row(*r.values())
    return out.getvalue().encode('utf-8-sig')

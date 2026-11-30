from views.presentation import display_rows, horizontal_chart, fecha
"""Indicadores provisionales del fixture; no consulta la base de datos."""
from datetime import datetime
from zoneinfo import ZoneInfo
from fixtures import balances
from views.inventory import inventory_rows, filter_rows


def snapshot(held, lot='', quality='Todas', reference='', location='Todas'):
    b = balances(held)
    rows = filter_rows(inventory_rows(held), lot, reference, quality, location)
    # Los indicadores de lote completo no se calculan sobre un subconjunto.
    whole = quality == 'Todas' and len(rows) == 2
    n = b['physical_quantity'] if whole else None
    def metric(name, value, unit, formula, denominator=None):
        return dict(indicador=name, valor=value, unidad=unit, formula=formula, denominador=denominator)
    metrics = [metric('Existencias filtradas', sum(r['quantity'] for r in rows) if rows else None, 'piezas', 'Suma de saldos filtrados'),
               metric('Conformidad', b['conforming_quantity']/n if n else None, 'tasa', 'Conformes / físicas', n),
               metric('Retención', b['held_quantity']/n if n else None, 'tasa', 'Retenidas / físicas', n),
               metric('Disponibilidad libre', b['free_quantity']/n if n else None, 'tasa', 'Libres / físicas', n),
               metric('Asignación utilizable', b['assigned_quantity'] / 30 if whole else None, 'tasa', 'Utilizables / asignación original', 30 if whole else None),
               metric('Inventario sin ubicación', None, 'tasa', 'Sin ubicación / físicas con cobertura conocida'),
               metric('Tiempo de preparación', None, 'horas', 'Promedio de duración de preparación'),
               metric('Despachos a tiempo', None, 'tasa', 'Despachos a tiempo / despachos evaluables'),
               metric('Pedidos reprogramados', None, 'tasa', 'Pedidos reprogramados / pedidos evaluables')]
    return dict(scope='Lote sintético L-025; no es inventario completo', generated_at=datetime.now(ZoneInfo('America/Bogota')).isoformat(timespec='seconds'), cutoff=None, period='Estado simulado actual; sin periodo histórico', filters=dict(lote=lot or 'Todos', calidad=quality, referencia=reference or 'Todas', ubicacion=location), rows=rows, metrics=metrics, warnings=['Referencia y ubicación desconocidas; no equivalen a ausencia de ubicación.', 'Sin registros históricos ni fecha de corte del dominio.', 'Las tasas de lote completo solo se muestran cuando se incluyen ambos estados.'])


def display_value(m):
    if m['valor'] is None: return 'Sin datos'
    if m['unidad']=='tasa': return f"{m['valor']:.1%}"
    return f"{m['valor']} {m['unidad']}"


def mostrar_dashboard(conv):
    import streamlit as st
    import pandas as pd
    st.caption('Indicadores operativos · Datos sintéticos de la conversación activa')
    c1,c2=st.columns(2)
    lot=c1.text_input('Lote',key='dash_lot')
    quality=c2.selectbox('Calidad',['Todas','conforming','held'],format_func=lambda x:{'conforming':'Conforme','held':'Retenida'}.get(x,x),key='dash_quality')
    reference=c1.text_input('Referencia',key='dash_ref')
    location=c2.selectbox('Ubicación',['Todas','Sin datos'],key='dash_location')
    # Freeze the exact displayed result until filters or fixture state change.
    signature=(conv['held'],lot,quality,reference,location)
    if conv.get('report_signature')!=signature:
        conv['report_snapshot']=snapshot(*signature)
        conv['report_signature']=signature
    s=conv['report_snapshot']
    st.caption(s['scope']+' · '+s['period'])
    st.caption('Generado: '+fecha(s['generated_at'])+' · Corte del dominio: sin datos')
    for c,m in zip(st.columns(4),s['metrics'][:4]): c.metric(m['indicador'],display_value(m))
    if s['rows']:
        df=pd.DataFrame([{'Calidad':{'conforming':'Conforme','held':'Retenida'}[r['quality_status']],'Piezas':r['quantity']} for r in s['rows']])
        horizontal_chart(df.to_dict('records'),'Calidad','Piezas')
        st.dataframe(display_rows(s['rows']),hide_index=True)
    else: st.info('No hay coincidencias.')
    st.table([{'Indicador':m['indicador'],'Valor':display_value(m),'Fórmula':m['formula'],'Denominador':m['denominador'] if m['denominador'] is not None else 'Sin datos'} for m in s['metrics']])
    for w in s['warnings']: st.caption(w)
    from views.reports import downloads
    downloads(s)

"""Presentation only: never modify the frozen source records."""
from datetime import datetime
from zoneinfo import ZoneInfo

LABELS={'lot_id':'Lote','reference_id':'Referencia','location':'Ubicación','quality_status':'Calidad','quantity':'Cantidad','unit':'Unidad','group':'Grupo','inspected':'Inspeccionadas','nonconforming':'No conformes','rate':'Tasa','defect':'Defecto','count':'Cantidad','date':'Fecha','supplier':'Proveedor','start':'Inicio incluido','end_exclusive':'Fin excluido','stage':'Etapa','comparison':'Comparación','timezone':'Zona horaria','lote':'Lote','calidad':'Calidad','referencia':'Referencia','ubicacion':'Ubicación'}
ENUMS={'conforming':'Conforme','held':'Retenida','lote':'Lote','referencia':'Referencia','envio':'Envío','bodega':'Bodega','produccion':'Producción','recepcion_envio':'Recepción del envío','recepcion_materia_prima':'Recepción de materia prima','ninguna':'Ninguna','proveedor':'Proveedor','origen':'Origen de fabricación','materia_prima':'Materia prima','proceso':'Proceso','turno':'Turno','etapa':'Etapa'}

def label(value):
    return ENUMS.get(value,value)

def percentage(value):
    return 'Sin datos' if value is None else f'{value:.1%}'.replace('.',',').replace('%',' %')

def fecha(value):
    if not value: return 'Sin datos'
    try:
        dt=datetime.fromisoformat(value)
        if dt.tzinfo is None: return value
        return dt.astimezone(ZoneInfo('America/Bogota')).strftime('%d/%m/%Y %H:%M:%S (Colombia)')
    except (TypeError,ValueError): return str(value)

def display_rows(rows):
    return [{LABELS.get(k,k): percentage(v) if k=='rate' else 'Sin datos' if v is None else label(v) if isinstance(v,str) else v for k,v in row.items()} for row in rows]

def horizontal_chart(rows, category, value, *, title=None):
    import altair as alt
    import pandas as pd
    import streamlit as st
    if not rows: return
    chart=alt.Chart(pd.DataFrame(rows)).mark_bar().encode(y=alt.Y(category, type='nominal',sort=None,axis=alt.Axis(title=None,labelLimit=260)),x=alt.X(value,type='quantitative',scale=alt.Scale(zero=True),title=title or value),tooltip=[category,value]).properties(height=max(100,len(rows)*42))
    st.altair_chart(chart,use_container_width=True)

from datetime import date
from quality_fixtures import CASES,PERIOD,fetch_fixture
from reports.quality_report import csv_quality,excel_quality,pdf_quality


def mostrar_analisis(conv):
    import streamlit as st
    import pandas as pd
    st.caption('T18 · Resultados sintéticos precomputados · Solo lectura')
    scenario=st.selectbox('Escenario de prueba',list(CASES),key='qa_case')
    c=CASES[scenario]
    with st.form('qa_'+scenario):
        scope=st.selectbox('Ámbito',['lote','referencia','envio'],index=['lote','referencia','envio'].index(c['scope']))
        target=st.text_input('Identificador',c['target_id'])
        start=st.date_input('Inicio incluido',date.fromisoformat(PERIOD[0]))
        end=st.date_input('Fin excluido',date.fromisoformat(PERIOD[1]))
        stage=st.selectbox('Etapa',['bodega','produccion','recepcion_envio','recepcion_materia_prima'],index=['bodega','produccion','recepcion_envio','recepcion_materia_prima'].index(c['stage']))
        comparison=st.selectbox('Comparación',['ninguna','proveedor','origen','materia_prima','proceso','turno','etapa'],index=['ninguna','proveedor','origen','materia_prima','proceso','turno','etapa'].index(c['comparison']))
        st.caption('Producto significa referencia, no unidad individual. Proveedor, lote de materia prima y origen de fabricación son distintos.')
        submit=st.form_submit_button('Analizar')
    if submit:
        conv['quality_result']=fetch_fixture(scope,target.strip().upper(),start.isoformat(),end.isoformat(),stage,comparison) if start<end else None
        if conv['quality_result'] is None: st.warning('Sin resultado para estos filtros. No existe fixture compatible o el periodo no es válido.')
    s=conv.get('quality_result')
    if not s: return
    st.caption('Resultado congelado · '+s['source']); st.write('Objetivo:',s['target_id']); st.json(s['filters']); st.caption(s['analysis_id']+' · '+s['snapshot_id']); st.caption('Generado: '+s['generated_at']+' · Corte del dominio: sin datos')
    m=s['metrics'][0]
    for col,label,value in zip(st.columns(3),['Inspeccionadas','No conformes','Tasa observada'],[m['inspected'],m['nonconforming'],f"{m['rate']:.1%}" if m['rate'] is not None else 'Sin datos']): col.metric(label,value)
    st.caption('Tasa = unidades no conformes / inspeccionadas; no equivale a tasa de todo el lote.')
    st.subheader('Comparación por grupo'); st.dataframe(s['groups'],hide_index=True)
    g=pd.DataFrame([{'Grupo':r['group'],'Tasa (%)':100*r['rate']} for r in s['groups'] if r['rate'] is not None]);
    if not g.empty: st.bar_chart(g,x='Grupo',y='Tasa (%)',height=220)
    st.subheader('Defectos registrados'); st.dataframe(s['defects'],hide_index=True)
    if s['defects']: st.bar_chart(pd.DataFrame(s['defects']),x='defect',y='count',height=220)
    st.subheader('Evolución temporal')
    if len(s['series'])>=2: st.line_chart(pd.DataFrame([{'Fecha':r['date'],'Tasa (%)':100*r['rate']} for r in s['series'] if r['rate'] is not None]),x='Fecha',y='Tasa (%)',height=200); st.dataframe(s['series'],hide_index=True)
    else: st.info('Sin observaciones temporales suficientes.')
    st.subheader('Trazabilidad'); st.dataframe(s['trace'],hide_index=True); st.write(s['coverage'])
    st.subheader('Interpretación de prueba (no DeepSeek)'); st.write(s['narrative'])
    for w in s['warnings']: st.warning(w)
    for col,label,fn,ext,mime in zip(st.columns(3),['PDF','Excel','CSV'],[pdf_quality,excel_quality,csv_quality],['pdf','xlsx','csv'],['application/pdf','application/vnd.openxmlformats-officedocument.spreadsheetml.sheet','text/csv']):
        try: col.download_button(label,fn(s),file_name='analisis_calidad.'+ext,mime=mime,key='quality_'+ext)
        except Exception: col.error('No se pudo generar '+label)

"""Render T17 results without recomputing metrics. Reuses Daniela's exporters."""
import streamlit as st
from reports.quality_report import csv_quality,excel_quality,pdf_quality

def export_snapshot(raw, narrative):
    m=raw['metrics']
    return dict(analysis_id=raw['analysis_id'],snapshot_id=raw['snapshot_id'],source='backend T17 - datos sintéticos',
      generated_at=raw['generated_at'],cutoff=raw['generated_at'],scope=raw['scope']['target_type'],target_id=raw['target_id'],
      coverage=m.get('sampling_coverage'),narrative=narrative,filters=raw['filters'],
      warnings=[w['code']+': '+w['message'] for w in raw['warnings']],
      metrics=[dict(inspected=m['denominator'],nonconforming=m['numerator'],rate=m['defect_rate'],unit=m['unit'])],
      groups=[dict(group=g['dimension']+': '+g['key'],inspected=g['denominator'],nonconforming=g['numerator'],rate=g['rate']) for g in raw['groups']],
      defects=[dict(defect=d['code'],count=d['records'],unit='registros de defecto') for d in raw['defect_types']],
      series=[dict(date=d['period'],inspected=d['denominator'],nonconforming=d['numerator'],rate=d['rate']) for d in raw['series']],
      trace=[
          dict(
              lot_id=e.get('data', {}).get('lot_id'),
              supplier=e.get('data', {}).get('supplier_id'),
              record_id=e.get('record_id'),
              source=e.get('source'),
              stage=e.get('data', {}).get('stage'),
              outcome=e.get('data', {}).get('outcome'),
              updated_at=e.get('updated_at'),
              version=e.get('version')
          )
          for e in raw.get('evidence', [])
      ])

def mostrar_analisis_integrado(raw,narrative,request_id):
    st.subheader('Análisis de calidad · DB de demostración')
    st.caption('Análisis '+raw['analysis_id']+' · Corte '+raw['generated_at'])
    st.write('Ámbito:',raw['scope'],'Filtros:',raw['filters'])
    m=raw['metrics']
    st.write('Piezas inspeccionadas:',m['denominator'],'No conformes:',m['numerator'])
    st.write('Tasa:',f"{m['defect_rate']:.1%}" if m['defect_rate'] is not None else 'Sin tasa comparable')
    for w in raw['warnings']:st.warning(w['code']+': '+w['message'])
    st.dataframe(raw['groups'],hide_index=True)
    mixed=any(w['code']=='MIXED_REFERENCES' for w in raw['warnings'])
    if not mixed:
        for dimension,title in [('lot_id','Tasa por lote'),('supplier_id','Tasa observada por proveedor')]:
            rows=[dict(grupo=g['key']+' (n='+str(g['denominator'])+')',tasa=g['rate'])
                  for g in raw['groups'] if g['dimension']==dimension and g['rate'] is not None]
            if rows:
                st.caption(title+' · escala 0 a 1; asociación descriptiva, no causalidad')
                st.bar_chart(rows,x='grupo',y='tasa')
        if raw['series']:
            st.caption('Evolución mensual · etapa y período indicados')
            if len(raw['series']) == 1:
                st.scatter_chart(raw['series'], x='period', y='rate')
                st.caption('Solo existe un periodo; no es posible establecer una tendencia temporal.')
            else:
                st.line_chart(raw['series'], x='period', y='rate')
    if raw['defect_types']:
        st.caption('Registros de defectos: una pieza puede tener más de uno')
        st.bar_chart(raw['defect_types'],x='code',y='records')
    s=export_snapshot(raw,narrative)
    prefix=request_id+'-'+raw['analysis_id']
    for label,fn,ext,mime in [('CSV',csv_quality,'csv','text/csv'),('Excel',excel_quality,'xlsx','application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'),('PDF',pdf_quality,'pdf','application/pdf')]:
        st.download_button('Descargar análisis '+label,fn(s),file_name=raw['analysis_id']+'.'+ext,mime=mime,key=prefix+'-'+ext)

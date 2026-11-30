from views.presentation import display_rows, fecha
from reports.csv_report import csv_bytes
from reports.excel_report import excel_bytes
from reports.pdf_report import pdf_bytes


def downloads(s):
    import streamlit as st
    st.subheader('Exportar resultado mostrado')
    for c,(label,fn,ext,mime) in zip(st.columns(3),[('PDF',pdf_bytes,'pdf','application/pdf'),('Excel',excel_bytes,'xlsx','application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'),('CSV',csv_bytes,'csv','text/csv')]):
        try: c.download_button(label,fn(s),file_name='bodega_indicadores.'+ext,mime=mime,key='export_'+ext)
        except Exception: c.error('No se pudo generar '+label+'.')


def mostrar_reportes(conv):
    import streamlit as st
    from views.dashboard import display_value
    s=conv.get('report_snapshot')
    if s is None or conv.get('report_signature',(None,))[0]!=conv['held']:
        st.info('Abre Indicadores para generar un resultado actualizado antes de exportar.'); return
    st.caption('Mismo resultado congelado de Indicadores · '+fecha(s['generated_at']))
    st.write(s['scope'],s['period']); st.table(display_rows([s['filters']]))
    st.table([{'Indicador':m['indicador'],'Valor':display_value(m)} for m in s['metrics']])
    st.dataframe(display_rows(s['rows']),hide_index=True)
    for w in s['warnings']: st.caption(w)
    downloads(s)

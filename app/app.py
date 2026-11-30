from views.presentation import fecha
import streamlit as st
from uuid import uuid4
from config import CONFIG
from state import (inicializar_estado,nueva_conversacion,seleccionar_conversacion,
                   conversacion_actual,agregar_mensaje,listar_conversaciones,
                   fijar_conversacion,eliminar_conversacion,eliminar_historial,
                   RETENTION_DAYS,MAX_CONVERSATIONS)
from client import consultar_agente
from views.confirmation import mostrar_confirmacion
from views.inventory import mostrar_inventario
from views.orders import mostrar_pedidos
from views.logistics import mostrar_logistica
from views.dashboard import mostrar_dashboard
from views.reports import mostrar_reportes
from views.analytics import mostrar_analisis
from views.integrated_analysis import mostrar_analisis_integrado

st.set_page_config(page_title='Bodega IA',layout='wide',initial_sidebar_state='expanded')
inicializar_estado()

@st.dialog('Eliminar conversación')
def confirmar_eliminacion(sid):
    st.warning('Eliminar historial visual de esta conversación; no modifica la DB.')
    c1,c2=st.columns(2)
    if c1.button('Cancelar'):
        st.rerun()
    if c2.button('Eliminar',type='primary'):
        eliminar_conversacion(sid)
        st.rerun()

@st.dialog('Eliminar historial')
def confirmar_historial():
    st.warning('Se eliminarán todas las conversaciones visuales, incluso las fijadas.')
    checked=st.checkbox('Confirmo eliminar todo el historial.')
    if st.button('Eliminar todo',disabled=not checked):
        eliminar_historial()
        st.rerun()
    if st.button('Cancelar'):
        st.rerun()

with st.sidebar:
    st.title('Bodega IA')
    st.caption('Proyecto final de PLN')
    if st.button('＋ Nueva conversación',width='stretch'):
        nueva_conversacion()
        st.session_state['pagina']='Asistente inteligente'
        st.rerun()
    st.subheader('Conversaciones')
    for sid,conv in listar_conversaciones():
        c1,c2=st.columns([5,1])
        title=('📌 ' if conv['pinned'] else '')+conv['title']
        if c1.button(title,key='conv_'+sid,width='stretch',type='primary' if sid==st.session_state.session_id else 'secondary'):
            seleccionar_conversacion(sid)
            st.session_state['pagina']='Asistente inteligente'
            st.rerun()
        with c2:
            with st.popover('⋮'):
                if st.button('Desfijar' if conv['pinned'] else 'Fijar',key='pin_'+sid):
                    fijar_conversacion(sid)
                    st.rerun()
                if st.button('Eliminar',key='del_'+sid):
                    confirmar_eliminacion(sid)
    st.divider()
    pagina=st.radio('Menú principal',['Asistente inteligente','Inventario','Pedidos','Logística','Indicadores','Análisis de calidad','Reportes'],key='pagina')
    if CONFIG.app_mode=='fixture':
        st.info('Modo simulado · Datos de prueba')
    else:
        st.info('Modo integrado · Inventario persistente')
        st.text_input('Credencial de usuario',type='password',key='actor_token',on_change=eliminar_historial,help='Credencial asignada por el equipo. No introduzcas claves de OpenRouter.')
    with st.expander('Información del sistema'):
        st.write('Modo:',CONFIG.app_mode,'Contrato:',CONFIG.schema_version,'Timeout:',CONFIG.timeout)
    with st.expander('Información de sesión'):
        st.code(st.session_state.session_id)
        st.caption('No constituye autenticación.')
    with st.expander('Configuración del historial'):
        st.write(f'Retención provisional: {RETENTION_DAYS} días. Límite objetivo: {MAX_CONVERSATIONS}.')
        st.caption('Historial temporal; conversaciones fijadas y activa protegidas.')
        if st.button('Eliminar todo el historial'):
            confirmar_historial()
    st.caption('Universidad Nacional de Colombia · Sede Manizales · V0.9.4')


def mostrar_respuesta(data,conv):
    if isinstance(data,str):
        st.markdown(data)
        return
    status=data.get('status')
    (st.error if status=='error' else st.warning if status=='partial' else st.markdown)(data.get('answer',''))
    if data.get('error'):
        st.caption(data['error'].get('code',''))
    if data.get('evidence'):
        with st.expander('Evidencia y registros consultados'):
            for record in data['evidence']:
                st.write('Fuente:',record.get('source'),'Identificador:',record.get('record_id'))
                st.write('Actualización:',fecha(record.get('updated_at')),'Versión:',record.get('version'))
                if record.get('procedure_id'):
                    st.write('Procedimiento:',record['procedure_id'],'Versión:',record.get('procedure_version') or 'Sin datos')
                st.json(record.get('data',{}))
    if isinstance(data,dict):
        with st.expander('Respuesta JSON simulada' if CONFIG.app_mode=='fixture' else 'Respuesta JSON del servicio'):
            st.json(data)
        p=data.get('proposed_operation')
        if p and p['operation_id'] in conv['operations']:
            mostrar_confirmacion(p,conv,st.session_state.session_id)
    if CONFIG.app_mode=='integrated' and data.get('analysis'):
        mostrar_analisis_integrado(data['analysis'],data.get('answer',''),data.get('request_id',''))
    st.caption('Request ID: '+str(data.get('request_id','')))

st.title(pagina)
conv=conversacion_actual()
conv.setdefault('operations',{})
conv.setdefault('held',0)
if pagina=='Asistente inteligente':
    st.caption('Asistente para la gestión de una bodega metalmecánica')
    if CONFIG.app_mode=='fixture':
        with st.expander('Escenarios de prueba S01–S05'):
            st.write('S01: consulta. S02: aclaración. S03: propuesta de 5 piezas. S04: confirmar S03. S05 permiso / S05 conflicto / S05 vencida: rechazos. Usa una conversación nueva para cada escenario.')
    for msg in conv['messages']:
        with st.chat_message(msg['role']):
            if msg['role']=='assistant':
                mostrar_respuesta(msg['content'],conv)
            else:
                st.markdown(msg['content'])
    query=st.chat_input('Escribe tu consulta sobre la bodega...')
    if query and query.strip():
        query=query.strip()
        agregar_mensaje('user',query)
        with st.spinner('Procesando consulta...'):
            data=consultar_agente(query,st.session_state.session_id,held=conv['held'])
        p=data.get('proposed_operation')
        if p:
            for entry in conv['operations'].values():
                if entry['status']=='pending':
                    entry['status']='sustituida'
            scenario={'s05 permiso':'forbidden','s05 conflicto':'conflict','s05 vencida':'expired'}.get(query.lower(),'ok')
            conv['operations'][p['operation_id']]={'status':'pending','key':str(uuid4()),'scenario':scenario}
        agregar_mensaje('assistant',data)
        st.rerun()
elif pagina in ('Inventario','Pedidos','Logística','Indicadores','Reportes','Análisis de calidad'):
    if CONFIG.app_mode != 'fixture':
        st.warning('Vista integrada general pendiente de conexión de este módulo. Usa el chat para consultar datos reales. No se muestran fixtures en modo integrado.')
    else:
        {'Inventario':mostrar_inventario,'Pedidos':mostrar_pedidos,'Logística':mostrar_logistica,'Indicadores':mostrar_dashboard,'Reportes':mostrar_reportes,'Análisis de calidad':mostrar_analisis}[pagina](conv)
else:
    st.info(f'El módulo {pagina} está pendiente de implementación.')

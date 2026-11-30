from views.presentation import fecha
import streamlit as st
from datetime import datetime, timezone
from client import confirmar_operacion

LABELS={'physical_quantity':'Existencias físicas','conforming_quantity':'Conformes','held_quantity':'Retenidas','assigned_quantity':'Asignadas utilizables','free_quantity':'Libres','replacement_needed':'Reposición necesaria'}


def mostrar_confirmacion(proposal, conversation, session_id):
    oid=proposal['operation_id']
    entry=conversation['operations'][oid]
    st.subheader('Propuesta de bloqueo parcial')
    st.caption('Simulación de UI · No modifica la DB')
    st.write('Operación:',oid)
    st.write('Lote:',proposal['target']['lot_id'],'Pedido:',proposal['target']['order_id'])
    st.write('Cantidad:',proposal['quantity'],proposal['unit'])
    st.write('Motivo:',proposal['reason'])
    st.write('Versiones esperadas:',proposal['expected_versions'])
    st.write('Vigencia:',fecha(proposal['expires_at']))
    st.table([{'Indicador':label,'Antes':proposal['before'][key],'Después':proposal['after'][key]} for key,label in LABELS.items()])
    st.warning('Efecto previsto: reponer cinco piezas del pedido P-018.')
    if entry['status']!='pending':
        st.info('Estado: '+entry['status'])
        if entry.get('result'):
            result=entry['result']
            (st.success if result['status']=='ok' else st.error)(result['answer'])
            st.caption('Request ID: '+result['request_id'])
        return
    if datetime.fromisoformat(proposal['expires_at']) <= datetime.now(timezone.utc):
        st.error('Propuesta vencida. Solicita una nueva.')
        return
    if conversation.get('held',0):
        st.warning('Ya existe un bloqueo simulado aplicado. Esta propuesta no puede ejecutarse.')
        return
    with st.form('confirm_'+oid):
        checked=st.checkbox('He revisado los datos y autorizo esta propuesta.')
        c1,c2=st.columns(2)
        cancel=c1.form_submit_button('Cancelar propuesta')
        submit=c2.form_submit_button('Confirmar bloqueo',type='primary')
    if cancel:
        entry['status']='cancelada'
        st.rerun()
    if submit:
        if not checked:
            st.warning('Debes autorizar explícitamente la operación.')
            return
        entry['status']='procesando'
        result=confirmar_operacion(session_id,proposal,entry['key'],entry['scenario'])
        entry['result']=result
        entry['status']='confirmada (simulada)' if result['status']=='ok' else 'rechazada (simulada)'
        if result['status']=='ok':
            conversation['held']=5
        st.rerun()

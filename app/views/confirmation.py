from views.presentation import fecha
import streamlit as st
from datetime import datetime, timezone
from client import confirmar_operacion
from config import CONFIG
from contract_checks import comparison_rows, target_rows, validate_proposal

LABELS={'physical_quantity':'Existencias físicas','conforming_quantity':'Conformes','held_quantity':'Retenidas','assigned_quantity':'Asignadas utilizables','free_quantity':'Libres','replacement_needed':'Reposición necesaria'}


def mostrar_confirmacion(proposal, conversation, session_id):
    try:
        validate_proposal(proposal)
    except (ValueError, TypeError):
        st.error('Propuesta incompatible. No se puede confirmar.')
        return
    oid=proposal['operation_id']
    entry=conversation.get('operations',{}).get(oid)
    logistics=proposal['type']=='reprogram_dispatch'
    st.subheader('Propuesta de reprogramación' if logistics else 'Propuesta de bloqueo parcial')
    st.caption('Simulación de UI · No modifica la DB' if CONFIG.app_mode=='fixture' else 'Operación real · Se guardará solo después de confirmar')
    st.write('Operación:',oid)
    for name, value in target_rows(proposal):
        st.write(name+':',value)
    if not logistics:
        st.write('Cantidad:',proposal['quantity'],proposal['unit'])
    st.write('Motivo:',proposal['reason'])
    st.write('Versiones esperadas:',proposal['expected_versions'])
    st.write('Vigencia:',fecha(proposal['expires_at']))
    st.table(comparison_rows(proposal))
    replacement=proposal['after'].get('replacement_needed')
    if replacement is not None:
        st.warning(f'Efecto previsto: reposición de {replacement} {proposal["unit"]}.')
    else:
        st.caption('Reposición e impacto en pedidos: sin datos en la propuesta.')
    if entry is None:
        st.warning('Vista previa de solo lectura. Confirmación no habilitada.')
        return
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
    if CONFIG.app_mode=='fixture' and not logistics and conversation.get('held',0):
        st.warning('Ya existe un bloqueo simulado aplicado. Esta propuesta no puede ejecutarse.')
        return
    with st.form('confirm_'+oid):
        checked=st.checkbox('He revisado los datos y autorizo esta propuesta.')
        c1,c2=st.columns(2)
        cancel=c1.form_submit_button('Cancelar propuesta')
        submit=c2.form_submit_button('Confirmar reprogramación' if logistics else 'Confirmar bloqueo',type='primary')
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
        suffix=' (simulada)' if CONFIG.app_mode=='fixture' else ''
        entry['status']=('confirmada' if result['status']=='ok' else 'parcial' if result['status']=='partial' else 'rechazada')+suffix
        if result['status']=='ok' and CONFIG.app_mode=='fixture':
            conversation['held']=result['evidence'][0]['data']['held_quantity']
        st.rerun()

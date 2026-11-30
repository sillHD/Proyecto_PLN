"""Presentación del pedido asociado al fixture S01/S04."""
from fixtures import balances


def order_snapshot(held):
    b = balances(held)
    return dict(order_id='P-018', lot_id='L-025', original_quantity=b['assigned_quantity']+b['replacement_needed'], usable_quantity=b['assigned_quantity'], replacement_needed=b['replacement_needed'], affected=b['replacement_needed']>0, order_status=None, committed_at=None, unit=b['unit'])


def mostrar_pedidos(conv):
    import streamlit as st
    p = order_snapshot(conv['held'])
    st.caption('Datos sintéticos · Estado de la conversación seleccionada')
    query = st.text_input('Buscar pedido o lote', key='order_search').strip().casefold()
    if query and query not in p['order_id'].casefold() and query not in p['lot_id'].casefold():
        st.info('No hay pedidos que coincidan con la búsqueda.')
        return
    st.subheader(p['order_id'])
    if p['affected']:
        st.warning('Pedido afectado: requiere reposición de piezas.')
    else:
        st.info('Sin afectación por el bloqueo de demostración.')
    for c, label, key in zip(st.columns(3), ['Asignación original','Asignadas utilizables','Reposición necesaria'], ['original_quantity','usable_quantity','replacement_needed']):
        c.metric(label, f"{p[key]} piezas")
    st.progress(p['usable_quantity']/p['original_quantity'], text='Proporción de la asignación utilizable')
    st.dataframe([{'Pedido':p['order_id'],'Lote':p['lot_id'],'Asignación':p['original_quantity'],'Utilizables':p['usable_quantity'],'Por reponer':p['replacement_needed'],'Unidad':p['unit']}],hide_index=True)
    st.write('Estado operativo del pedido: sin datos')
    st.write('Fecha comprometida original: sin datos')
    st.caption('La afectación no reemplaza el estado logístico del pedido. No se dispone aún de líneas adicionales ni fechas en este fixture.')

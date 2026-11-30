"""Vista de inventario: consume el mismo fixture que el chat."""
from fixtures import balances
from views.presentation import horizontal_chart


def inventory_rows(held):
    b = balances(held)
    return [dict(lot_id='L-025', reference_id=None, location=None,
                 quality_status=status, quantity=b[key], unit=b['unit'])
            for status, key in [('conforming', 'conforming_quantity'),
                                ('held', 'held_quantity')]]


def filter_rows(rows, lot='', reference='', quality='Todas', location='Todas'):
    return [r for r in rows if lot.casefold() in r['lot_id'].casefold()
            and reference.casefold() in (r['reference_id'] or 'Sin datos').casefold()
            and (quality == 'Todas' or r['quality_status'] == quality)
            and (location == 'Todas' or (r['location'] or 'Sin datos') == location)]


def mostrar_inventario(conv):
    import streamlit as st
    b = balances(conv['held'])
    st.caption('Datos sintéticos · Estado de la conversación seleccionada · No es el inventario completo.')
    cols = st.columns(4)
    for c, label, key in zip(cols, ['Existencias físicas','Conformes','Retenidas','Libres'],
                             ['physical_quantity','conforming_quantity','held_quantity','free_quantity']):
        c.metric(label, f"{b[key]} piezas")
    st.subheader('Distribución del lote L-025')
    import pandas as pd
    chart = pd.DataFrame({'Estado':['Asignadas utilizables','Libres','Retenidas'],'Piezas':[b['assigned_quantity'],b['free_quantity'],b['held_quantity']]})
    horizontal_chart(chart.to_dict('records'),'Estado','Piezas')
    st.caption('Las tarjetas y el gráfico muestran el lote completo de demostración; los filtros siguientes afectan solo la tabla.')
    c1,c2 = st.columns(2)
    lot = c1.text_input('Lote', key='inv_lot')
    reference = c2.text_input('Referencia', key='inv_ref')
    quality = c1.selectbox('Calidad', ['Todas','conforming','held'], format_func=lambda x: {'conforming':'Conforme','held':'Retenida'}.get(x,x), key='inv_quality')
    location = c2.selectbox('Ubicación', ['Todas','Sin datos'], key='inv_location')
    rows = filter_rows(inventory_rows(conv['held']), lot, reference, quality, location)
    if not rows:
        st.info('No hay coincidencias para estos filtros.')
    else:
        st.dataframe([{'Lote':r['lot_id'],'Referencia':r['reference_id'] or 'Sin datos','Ubicación':r['location'] or 'Sin datos','Calidad':{'conforming':'Conforme','held':'Retenida'}[r['quality_status']], 'Cantidad':r['quantity'],'Unidad':r['unit']} for r in rows], hide_index=True)
    st.caption('El fixture S01 no proporciona referencia ni ubicación. No se interpretan los faltantes como cero.')

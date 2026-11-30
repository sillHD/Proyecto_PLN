"""Vista de solo lectura; no ejecuta Calendar ni mensajería."""
from views.orders import order_snapshot


def logistics_snapshot(held):
    p = order_snapshot(held)
    return {'order_id':p['order_id'], 'inventory':'Bloqueo simulado confirmado' if held else 'Sin bloqueo confirmado', 'replacement_needed':p['replacement_needed'], 'calendar':'No ejecutado', 'notification':'No enviada', 'original_date':None, 'new_date':None}


def mostrar_logistica(conv):
    import streamlit as st
    from zoneinfo import ZoneInfo
    s=logistics_snapshot(conv['held'])
    st.caption('Datos sintéticos · Seguimiento de solo lectura')
    st.subheader('Pedido '+s['order_id'])
    st.write('Actualización del inventario:',s['inventory'])
    st.metric('Reposición necesaria', f"{s['replacement_needed']} piezas")
    st.write('Fecha comprometida original: sin datos')
    st.write('Nueva fecha: sin datos')
    st.caption('Zona horaria de presentación: '+str(ZoneInfo('America/Bogota')))
    st.divider()
    st.write('Calendar:',s['calendar'])
    st.write('Notificación:',s['notification'])
    st.write('Destinatario y canal: sin datos')
    st.info('No se ha reprogramado ningún despacho ni enviado mensajes. La integración y el escenario S07 requieren el contrato compartido y los servicios de Ismael.')

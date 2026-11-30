"""Additional read-only views for n8n. Existing operations remain authoritative."""
import os
import secrets
import sqlite3
from contextlib import closing
from fastapi import Request
from .main import failure, open_readonly_database


def register_integration_reads(app):
    @app.post('/v1/tools/consultar_pedidos_afectados')
    @app.post('/v1/tools/buscar_lotes_disponibles')
    @app.post('/v1/tools/consultar_ubicaciones')
    async def read(request: Request):
        token=os.getenv('SERVICE_AUTH_TOKEN','')
        if not token: return failure('DEPENDENCY_UNAVAILABLE','Autenticación no configurada',503)
        if not secrets.compare_digest(request.headers.get('authorization',''),'Bearer '+token):
            return failure('UNAUTHENTICATED','Credencial interna inválida',401)
        name=request.url.path.rsplit('/',1)[-1]
        key={'consultar_pedidos_afectados':'lot_id','buscar_lotes_disponibles':'reference_id'}.get(name)
        try: payload=await request.json()
        except ValueError: return failure('VALIDATION_ERROR','JSON inválido',400)
        expected={'schema_version',key} if key else {'schema_version'}
        if not isinstance(payload,dict) or set(payload)!=expected or payload.get('schema_version')!='1.0':
            return failure('VALIDATION_ERROR','Campos incompatibles',400)
        if key and (not isinstance(payload[key],str) or not 1<=len(payload[key])<=80):
            return failure('VALIDATION_ERROR','Identificador inválido',400)
        try:
            with closing(open_readonly_database()) as c:
                if name=='consultar_pedidos_afectados':
                    rows=c.execute('''SELECT o.order_id,o.order_status,o.original_committed_at,o.scheduled_at,
                        a.allocation_id,a.committed_quantity,o.version,a.version AS allocation_version,
                        COALESCE(SUM(CASE WHEN p.quality_status='conforming' AND l.location_type='storage'
                        AND l.active=1 THEN p.quantity ELSE 0 END),0) AS usable_quantity
                        FROM allocations a JOIN order_lines ol ON ol.order_line_id=a.order_line_id
                        JOIN orders o ON o.order_id=ol.order_id LEFT JOIN stock_partitions p ON p.allocation_id=a.allocation_id
                        LEFT JOIN locations l ON l.location_id=p.location_id WHERE a.lot_id=?
                        GROUP BY a.allocation_id ORDER BY o.order_id LIMIT 50''',(payload[key],)).fetchall()
                elif name=='buscar_lotes_disponibles':
                    rows=c.execute('''SELECT s.lot_id,l.reference_id,l.version,l.updated_at,
                        SUM(s.quantity) AS available_quantity FROM stock_partitions s
                        JOIN lots l ON l.lot_id=s.lot_id JOIN locations loc ON loc.location_id=s.location_id
                        WHERE l.reference_id=? AND s.allocation_id IS NULL AND s.quality_status='conforming'
                        AND loc.location_type='storage' AND loc.active=1
                        GROUP BY s.lot_id ORDER BY s.lot_id LIMIT 50''',(payload[key],)).fetchall()
                else:
                    rows=c.execute("SELECT location_id,name,location_type,active FROM locations WHERE location_type='quarantine' AND active=1 ORDER BY location_id LIMIT 50").fetchall()
                data=[dict(r) for r in rows]
                if name=='consultar_pedidos_afectados':
                    for row in data:
                        row['shortfall_quantity']=max(row['committed_quantity']-row['usable_quantity'],0)
                ev=[dict(source=name,record_id=str(x.get('lot_id') or x.get('allocation_id') or x['location_id']),
                    updated_at=x.get('updated_at'),version=x.get('version'),data=x) for x in data]
                return dict(schema_version='1.0',status='ok',data=data,evidence=ev,error=None,
                            limit=50,possibly_truncated=len(data)==50)
        except (sqlite3.Error,RuntimeError,OSError):
            return failure('DEPENDENCY_UNAVAILABLE','No se pudo consultar la bodega',503)

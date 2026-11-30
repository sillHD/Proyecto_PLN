"""Confirmed dispatch scheduling; keeps original commitment and durable outbox.
No external HTTP request occurs inside a domain transaction.
"""
from contextlib import closing
from datetime import datetime, timedelta, timezone
import hashlib
import json
import os
import secrets
import sqlite3
from uuid import uuid4
from fastapi import Request
from .operations import (BusinessError, error_response, read_json, exact_fields, identifier,
                         positive_int, db_connection, stamp, now_utc, invalid)

def logistics_actor(request):
    token=os.getenv('SERVICE_AUTH_TOKEN','')
    if not token or not secrets.compare_digest(request.headers.get('authorization',''),'Bearer '+token):
        raise BusinessError('UNAUTHENTICATED','Credencial interna inválida',401)
    try:records=json.loads(os.getenv('ACTOR_TOKENS_JSON','{}'))
    except ValueError:records={}
    raw=request.headers.get('x-actor-token','')
    for key,data in records.items():
        if raw and secrets.compare_digest(raw,key):
            if data.get('role')!='logistics':raise BusinessError('FORBIDDEN','Requiere rol de logística',403)
            return data['actor_id']
    raise BusinessError('UNAUTHENTICATED','Identidad no verificada',401)

def instant(value):
    if not isinstance(value,str):invalid('Fecha debe ser ISO 8601 con zona')
    try:d=datetime.fromisoformat(value.replace('Z','+00:00'))
    except ValueError:invalid('Fecha inválida')
    if d.utcoffset() is None:invalid('Fecha sin zona horaria')
    return d.astimezone(timezone.utc)

def event_id(order):return 'bodega'+hashlib.sha256(order.encode()).hexdigest()[:32]

def register_logistics(app):
    @app.post('/v1/tools/preparar_reprogramacion')
    async def prepare(request:Request):
        try:
            actor=logistics_actor(request);d=await read_json(request)
            exact_fields(d,('schema_version','request_id','session_id','order_id','start_at','end_at','reason',
                            'expected_version','notify','recipient'))
            for key in ('request_id','session_id','order_id'):identifier(d[key],key)
            positive_int(d['expected_version'],'expected_version')
            start,end=instant(d['start_at']),instant(d['end_at'])
            if not now_utc()<start<end or (end-start)>timedelta(days=1):invalid('Programación futura y duración de hasta un día requeridas')
            if type(d['notify']) is not bool:invalid('notify debe ser booleano')
            if not isinstance(d['reason'],str) or not 3<=len(d['reason'].strip())<=500:invalid('Motivo requerido')
            if d['notify'] and (not isinstance(d['recipient'],str) or not d['recipient'] or len(d['recipient'])>80):invalid('Destinatario requerido')
            with closing(db_connection()) as c:
                row=c.execute('SELECT * FROM orders WHERE order_id=?',(d['order_id'],)).fetchone()
                if not row:raise BusinessError('NOT_FOUND','Pedido inexistente',404)
                if row['version']!=d['expected_version']:raise BusinessError('VERSION_CONFLICT','Pedido modificado; vuelve a consultar',409)
                if row['order_status'] in ('dispatched','cancelled'):invalid('Pedido no admite reprogramación')
                oid='dispatch-'+uuid4().hex;created=now_utc();expires=stamp(created+timedelta(minutes=10))
                c.execute('''INSERT INTO dispatch_proposals(operation_id,actor_id,session_id,order_id,expected_version,
                    start_at,end_at,reason,notify,recipient,created_at,expires_at) VALUES(?,?,?,?,?,?,?,?,?,?,?,?)''',
                    (oid,actor,d['session_id'],d['order_id'],row['version'],stamp(start),stamp(end),d['reason'].strip(),
                     int(d['notify']),d['recipient'] if d['notify'] else None,stamp(created),expires))
                p=dict(operation_id=oid,type='reprogram_dispatch',target=dict(order_id=d['order_id']),
                    reason=d['reason'].strip(),before=dict(scheduled_at=row['scheduled_at'],original_committed_at=row['original_committed_at']),
                    after=dict(scheduled_at=stamp(start),end_at=stamp(end),notification_channel='telegram' if d['notify'] else None,
                        notification_recipient=d['recipient'] if d['notify'] else None,
                        notification_text=f"Pedido {d['order_id']} reprogramado a {stamp(start)}. Motivo: {d['reason'].strip()}" if d['notify'] else None),
                    expected_versions=dict(order=row['version']),expires_at=expires)
                return dict(schema_version='1.0',status='ok',proposed_operation=p,evidence=[dict(source='orders',
                    record_id=row['order_id'],version=row['version'],updated_at=None,data=dict(row))],error=None)
        except BusinessError as e:return error_response(e)
        except (sqlite3.Error,OSError):return error_response(BusinessError('DEPENDENCY_UNAVAILABLE','No se preparó reprogramación',503))

    @app.post('/v1/logistics/{operation_id}/confirm')
    async def confirm(operation_id:str,request:Request):
        try:
            actor=logistics_actor(request);d=await read_json(request)
            exact_fields(d,('schema_version','request_id','session_id','operation_id','confirmed','idempotency_key'))
            for k in ('request_id','session_id','operation_id','idempotency_key'):identifier(d[k],k)
            if d['confirmed'] is not True or operation_id!=d['operation_id']:invalid('Confirmación explícita requerida')
            with closing(db_connection()) as c:
                c.execute('BEGIN IMMEDIATE')
                try:
                    p=c.execute('SELECT * FROM dispatch_proposals WHERE operation_id=?',(operation_id,)).fetchone()
                    if not p:raise BusinessError('NOT_FOUND','Propuesta inexistente',404)
                    if p['actor_id']!=actor or p['session_id']!=d['session_id']:raise BusinessError('FORBIDDEN','Propuesta de otro usuario o sesión',403)
                    if p['status']=='confirmed':
                        if p['confirmed_key']!=d['idempotency_key']:raise BusinessError('IDEMPOTENCY_CONFLICT','Operación confirmada con otra clave',409)
                        c.execute('COMMIT');return json.loads(p['result_json'])
                    if c.execute('SELECT 1 FROM dispatch_proposals WHERE confirmed_key=?',(d['idempotency_key'],)).fetchone():
                        raise BusinessError('IDEMPOTENCY_CONFLICT','Clave usada en otra operación',409)
                    if now_utc()>=instant(p['expires_at']):raise BusinessError('EXPIRED_OPERATION','Propuesta vencida',409)
                    row=c.execute('SELECT * FROM orders WHERE order_id=?',(p['order_id'],)).fetchone()
                    if row['version']!=p['expected_version']:raise BusinessError('VERSION_CONFLICT','Pedido cambió; preparar de nuevo',409)
                    if row['order_status'] in ('dispatched','cancelled'):invalid('Pedido no admite reprogramación')
                    # Prevent an older pending integration from overwriting a newer date.
                    pending=c.execute('''SELECT 1 FROM dispatch_outbox o JOIN dispatch_proposals p ON p.operation_id=o.operation_id
                        WHERE p.order_id=? AND o.status!='sent' LIMIT 1''',(p['order_id'],)).fetchone()
                    if pending:raise BusinessError('VERSION_CONFLICT','Resolver efectos externos pendientes antes de otra reprogramación',409)
                    before=dict(row);current=stamp(now_utc())
                    c.execute('UPDATE orders SET scheduled_at=?,version=version+1 WHERE order_id=?',(p['start_at'],p['order_id']))
                    after=dict(c.execute('SELECT * FROM orders WHERE order_id=?',(p['order_id'],)).fetchone())
                    aid='audit-dispatch-'+uuid4().hex
                    c.execute('INSERT INTO dispatch_audit VALUES(?,?,?,?,?,?)',(aid,operation_id,actor,json.dumps(before),json.dumps(after),current))
                    event=dict(id=event_id(p['order_id']),summary='Despacho '+p['order_id'],
                        description='Operación '+operation_id+'; motivo: '+p['reason'],
                        start=dict(dateTime=p['start_at'],timeZone='America/Bogota'),
                        end=dict(dateTime=p['end_at'],timeZone='America/Bogota'),
                        extendedProperties=dict(private=dict(bodega_operation_id=operation_id)))
                    c.execute('INSERT INTO dispatch_outbox VALUES(?,?,?,?,?,?)',(operation_id,'calendar','pending',json.dumps(event),None,current))
                    if p['notify']:
                        text=f"Pedido {p['order_id']} reprogramado a {p['start_at']}. Motivo: {p['reason']}"
                        c.execute('INSERT INTO dispatch_outbox VALUES(?,?,?,?,?,?)',
                            (operation_id,'telegram','pending',json.dumps(dict(chat_id=p['recipient'],text=text)),None,current))
                    result=dict(schema_version='1.0',status='ok',operation_id=operation_id,data=after,
                        audit_id=aid,evidence=[dict(source='orders',record_id=p['order_id'],updated_at=current,version=after['version'],data=after)],error=None)
                    c.execute("UPDATE dispatch_proposals SET status='confirmed',confirmed_key=?,result_json=? WHERE operation_id=?",
                              (d['idempotency_key'],json.dumps(result),operation_id))
                    c.execute('COMMIT');return result
                except Exception:c.execute('ROLLBACK');raise
        except BusinessError as e:return error_response(e)
        except (sqlite3.Error,OSError):return error_response(BusinessError('DEPENDENCY_UNAVAILABLE','No se confirmó la reprogramación',503))

    @app.post('/v1/logistics/{operation_id}/effects')
    async def effects(operation_id:str,request:Request):
        try:
            actor=logistics_actor(request);d=await read_json(request)
            action=d.get('action','list')
            if action not in ('list','claim','result'):invalid('Acción no admitida')
            with closing(db_connection()) as c:
                c.execute('BEGIN IMMEDIATE')
                try:
                    p=c.execute("SELECT * FROM dispatch_proposals WHERE operation_id=? AND status='confirmed'",(operation_id,)).fetchone()
                    if not p:raise BusinessError('NOT_FOUND','Operación confirmada no encontrada',404)
                    if p['actor_id']!=actor:raise BusinessError('FORBIDDEN','Operación de otro usuario',403)
                    if action!='list':
                        kind=d.get('kind')
                        if kind not in ('calendar','telegram'):invalid('Efecto no admitido')
                        row=c.execute('SELECT * FROM dispatch_outbox WHERE operation_id=? AND kind=?',(operation_id,kind)).fetchone()
                        if not row:raise BusinessError('NOT_FOUND','Efecto no encontrado',404)
                        if action=='claim':
                            if row['status'] not in ('pending','failed'):raise BusinessError('VERSION_CONFLICT','Efecto ya enviado o de resultado incierto',409)
                            if kind=='telegram' and c.execute("SELECT status FROM dispatch_outbox WHERE operation_id=? AND kind='calendar'",(operation_id,)).fetchone()[0]!='sent':
                                raise BusinessError('VERSION_CONFLICT','Calendar aún no confirmado; no enviar aviso',409)
                            state='in_flight';result=None
                        else:
                            if row['status']!='in_flight' or d.get('status') not in ('sent','failed','unknown'):invalid('Transición de efecto inválida')
                            state=d['status'];result=json.dumps(d.get('result',{}))
                        c.execute('UPDATE dispatch_outbox SET status=?,result_json=?,updated_at=? WHERE operation_id=? AND kind=?',
                                  (state,result,stamp(now_utc()),operation_id,kind))
                    rows=c.execute('SELECT * FROM dispatch_outbox WHERE operation_id=? ORDER BY kind',(operation_id,)).fetchall()
                    c.execute('COMMIT')
                    return dict(status='ok',data=[{**dict(r),'payload':json.loads(r['payload_json'])} for r in rows],evidence=[],error=None)
                except Exception:c.execute('ROLLBACK');raise
        except BusinessError as e:return error_response(e)
        except (sqlite3.Error,OSError):return error_response(BusinessError('DEPENDENCY_UNAVAILABLE','No se pudo consultar outbox',503))

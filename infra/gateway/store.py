"""Separate integration DB: durable session memory, execution leases and spend ledger.
Never opens or edits the inventory SQLite file.
"""
from contextlib import contextmanager
import json
from pathlib import Path
import sqlite3
import time
from uuid import uuid4
from .contracts import Fault

class Store:
    def __init__(self, path):
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        self.path = path
        with self.db() as c:
            c.executescript('''
            CREATE TABLE IF NOT EXISTS sessions(actor TEXT, session TEXT, history TEXT NOT NULL,
              PRIMARY KEY(actor,session));
            CREATE TABLE IF NOT EXISTS runs(run_id TEXT PRIMARY KEY, actor TEXT NOT NULL, session TEXT NOT NULL,
              request_id TEXT NOT NULL, body_hash TEXT NOT NULL, state TEXT NOT NULL,
              expires REAL NOT NULL, document TEXT NOT NULL, UNIQUE(actor,request_id));
            CREATE TABLE IF NOT EXISTS spend(id TEXT PRIMARY KEY, reserved REAL NOT NULL, cost REAL,
              input_tokens INTEGER, output_tokens INTEGER, provider TEXT, created REAL NOT NULL);
            CREATE TABLE IF NOT EXISTS issued(operation_id TEXT PRIMARY KEY, actor TEXT NOT NULL,
              session TEXT NOT NULL, kind TEXT NOT NULL, document TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS analyses(analysis_id TEXT PRIMARY KEY, actor TEXT NOT NULL,
              session TEXT NOT NULL, document TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS effects(operation_id TEXT PRIMARY KEY, actor TEXT NOT NULL,
              document TEXT NOT NULL);
            ''')
    @contextmanager
    def db(self):
        c = sqlite3.connect(self.path, timeout=10, isolation_level=None)
        c.row_factory = sqlite3.Row
        c.execute('PRAGMA busy_timeout=10000')
        try: yield c
        finally: c.close()
    @contextmanager
    def transaction(self):
        with self.db() as c:
            c.execute('BEGIN IMMEDIATE')
            try:
                yield c
                c.execute('COMMIT')
            except Exception:
                c.execute('ROLLBACK')
                raise
    def start(self, actor, req, body_hash, system):
        with self.transaction() as c:
            prior = c.execute('SELECT * FROM runs WHERE actor=? AND request_id=?',
                              (actor, req.request_id)).fetchone()
            if prior:
                if prior['body_hash'] != body_hash:
                    raise Fault('IDEMPOTENCY_CONFLICT', 'request_id reutilizado con otro contenido', 409)
                if prior['state'] == 'done': return dict(prior)
                raise Fault('VERSION_CONFLICT', 'Solicitud ya iniciada; espere o utilice una solicitud nueva', 409)
            busy = c.execute("SELECT 1 FROM runs WHERE actor=? AND session=? AND state!='done' AND expires>?",
                             (actor, req.session_id, time.time())).fetchone()
            if busy: raise Fault('VERSION_CONFLICT', 'Hay una consulta en curso en esta conversación', 409)
            row = c.execute('SELECT history FROM sessions WHERE actor=? AND session=?',
                            (actor, req.session_id)).fetchone()
            history = json.loads(row['history'])[-12:] if row else []
            run_id = 'run-' + uuid4().hex
            document = dict(messages=[dict(role='system',content=system)]+history+
                            [dict(role='user',content=req.message)], evidence=[], proposal=None,
                            step=0, tool_count=0, user_message=req.message)
            c.execute('INSERT INTO runs VALUES(?,?,?,?,?,?,?,?)',
                      (run_id,actor,req.session_id,req.request_id,body_hash,'model',time.time()+600,json.dumps(document)))
            return dict(run_id=run_id, actor=actor, session=req.session_id, request_id=req.request_id,
                        state='model', document=json.dumps(document))
    def claim(self, run_id, expected):
        with self.transaction() as c:
            r = c.execute('SELECT * FROM runs WHERE run_id=?',(run_id,)).fetchone()
            if not r: raise Fault('NOT_FOUND','Ejecución no encontrada',404)
            if r['state']=='done': return dict(r)
            if r['expires'] < time.time(): raise Fault('EXPIRED_OPERATION','La consulta expiró',409)
            if r['state'] != expected: raise Fault('VERSION_CONFLICT','Paso duplicado o fuera de orden',409)
            c.execute('UPDATE runs SET state=? WHERE run_id=?',(expected+'-busy',run_id))
            return dict(r)
    def save(self, run, doc, state):
        with self.transaction() as c:
            c.execute('UPDATE runs SET document=?,state=? WHERE run_id=?',
                      (json.dumps(doc,ensure_ascii=False),state,run['run_id']))
            if state=='done':
                result=doc['result']['response']
                if result['status']=='ok':
                    row=c.execute('SELECT history FROM sessions WHERE actor=? AND session=?',
                                  (run['actor'],run['session'])).fetchone()
                    history=json.loads(row['history']) if row else []
                    history += [dict(role='user',content=doc['user_message']),dict(role='assistant',content=result['answer'])]
                    c.execute('INSERT OR REPLACE INTO sessions VALUES(?,?,?)',
                              (run['actor'],run['session'],json.dumps(history[-12:],ensure_ascii=False)))
    def reserve(self, ceiling, budget):
        with self.transaction() as c:
            used=c.execute('SELECT COALESCE(SUM(COALESCE(cost,reserved)),0) FROM spend').fetchone()[0]
            if ceiling<=0 or used+ceiling>budget: raise Fault('BUDGET_EXCEEDED','Presupuesto de IA protegido; no se realizó la llamada',429)
            key='spend-'+uuid4().hex
            c.execute('INSERT INTO spend(id,reserved,created) VALUES(?,?,?)',(key,ceiling,time.time()))
            return key
    def settle(self, key, cost, usage, provider):
        with self.transaction() as c:
            # Unknown costs/timeouts retain the full reservation, never refund speculatively.
            c.execute('UPDATE spend SET cost=?,input_tokens=?,output_tokens=?,provider=? WHERE id=?',
                      (cost,usage.get('prompt_tokens'),usage.get('completion_tokens'),provider,key))
    def issue(self, run, proposal, kind='block_quantity'):
        with self.transaction() as c:
            c.execute('INSERT INTO issued VALUES(?,?,?,?,?)',
                      (proposal['operation_id'],run['actor'],run['session'],kind,json.dumps(proposal)))
    def issued(self, actor, session, operation_id):
        with self.db() as c:
            r=c.execute('SELECT * FROM issued WHERE operation_id=?',(operation_id,)).fetchone()
        if not r or r['actor']!=actor or r['session']!=session:
            raise Fault('FORBIDDEN','La propuesta no pertenece a este usuario y sesión',403)
        return dict(r)

    def save_analysis(self, actor, session, analysis):
        with self.transaction() as c:
            c.execute('INSERT INTO analyses VALUES(?,?,?,?)',
                      (analysis['analysis_id'],actor,session,json.dumps(analysis,ensure_ascii=False)))
    def get_analysis(self, actor, analysis_id):
        with self.db() as c:
            row=c.execute('SELECT document FROM analyses WHERE analysis_id=? AND actor=?',(analysis_id,actor)).fetchone()
        if not row:raise Fault('NOT_FOUND','Análisis no encontrado para este usuario',404)
        return json.loads(row['document'])

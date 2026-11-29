"""T04: bloqueo parcial confirmado con persistencia e idempotencia.

Integracion provisional: credenciales de servicio y actor se leen de variables
SERVICE_AUTH_TOKEN y ACTOR_TOKENS_JSON. La identidad no procede del prompt.
T20 debe aprobar el mecanismo de autenticacion definitivo antes de produccion.
"""
import hashlib
import json
import os
from pathlib import Path
import secrets
import sqlite3
from contextlib import closing
from datetime import datetime, timedelta, timezone
from urllib.parse import quote
from uuid import uuid4

from fastapi import Request
from fastapi.responses import JSONResponse

VERSION = "1.0"


class BusinessError(Exception):
    def __init__(self, code, message, http_status):
        super().__init__(message)
        self.code, self.message, self.http_status = code, message, http_status


def invalid(message):
    raise BusinessError("VALIDATION_ERROR", message, 400)


def error_response(exc):
    return JSONResponse(status_code=exc.http_status, content={
        "schema_version": VERSION, "status": "error", "data": None, "evidence": [],
        "error": {"code": exc.code, "message": exc.message,
                  "retryable": exc.http_status == 503, "details": {}},
    })


def now_utc():
    return datetime.now(timezone.utc)


def stamp(moment):
    return moment.astimezone(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")


def db_connection():
    url = os.getenv("DATABASE_URL", "")
    if not url.startswith("sqlite:///"):
        raise BusinessError("DEPENDENCY_UNAVAILABLE", "Base de datos no configurada", 503)
    path = Path(url[len("sqlite:///"):])
    if not path.is_absolute() or not path.is_file():
        raise BusinessError("DEPENDENCY_UNAVAILABLE", "Base de datos persistente no encontrada", 503)
    conn = sqlite3.connect(str(path), timeout=5, isolation_level=None)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    conn.execute("PRAGMA busy_timeout = 5000")
    return conn


def authenticate(request):
    """Exige doble credencial: servicio interno y actor registrado en servidor.

    Un campo role o user_id enviado en el JSON nunca concede privilegios.
    Este mecanismo de demostracion se sustituye por login/token acordado en T20.
    """
    service = os.getenv("SERVICE_AUTH_TOKEN", "")
    if not service:
        raise BusinessError("DEPENDENCY_UNAVAILABLE", "Autenticación interna no configurada", 503)
    if not secrets.compare_digest(request.headers.get("authorization", ""), f"Bearer {service}"):
        raise BusinessError("UNAUTHENTICATED", "Falta credencial interna válida", 401)

    token = request.headers.get("x-actor-token", "")
    try:
        records = json.loads(os.getenv("ACTOR_TOKENS_JSON", "{}"))
    except (ValueError, TypeError):
        raise BusinessError("DEPENDENCY_UNAVAILABLE", "Identidades de actores no configuradas", 503)
    if not isinstance(records, dict) or not records:
        raise BusinessError("DEPENDENCY_UNAVAILABLE", "Identidades de actores no configuradas", 503)
    matched = None
    for registered_token, data in records.items():
        if isinstance(registered_token, str) and isinstance(data, dict) and token and secrets.compare_digest(token, registered_token):
            matched = data
    if not matched or not isinstance(matched.get("actor_id"), str) or matched.get("role") not in {"quality", "logistics", "viewer"}:
        raise BusinessError("UNAUTHENTICATED", "Identidad del actor no verificada", 401)
    if matched["role"] != "quality":
        raise BusinessError("FORBIDDEN", "Solo el rol de calidad puede bloquear unidades", 403)
    return matched["actor_id"]


async def read_json(request):
    try:
        result = await request.json()
    except ValueError:
        invalid("Se requiere un objeto JSON válido")
    if not isinstance(result, dict):
        invalid("La solicitud debe ser un objeto JSON")
    return result


def exact_fields(payload, required):
    if set(payload) != set(required):
        invalid("Campos obligatorios ausentes o adicionales no admitidos")
    if payload.get("schema_version") != VERSION:
        invalid("Versión de contrato no admitida")


def identifier(value, label, min_len=1, max_len=80):
    if not isinstance(value, str) or not min_len <= len(value) <= max_len or not value.isascii() or not all(c.isalnum() or c in "-_" for c in value):
        invalid(f"{label} no es válido")
    return value


def positive_int(value, label):
    if type(value) is not int or value < 1:
        invalid(f"{label} debe ser un entero positivo")
    return value


def sha(payload):
    return hashlib.sha256(json.dumps(payload, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def guarded(operation, connection):
    """Validaciones vigentes al preparar y al confirmar."""
    lot = connection.execute("SELECT version FROM lots WHERE lot_id=?", (operation["lot_id"],)).fetchone()
    if not lot:
        raise BusinessError("NOT_FOUND", "Lote no encontrado", 404)
    source = connection.execute(
        """SELECT partition_id, lot_id, location_id, quality_status, allocation_id,
                  quantity, version FROM stock_partitions WHERE partition_id=?""",
        (operation["source_partition_id"],),
    ).fetchone()
    assignment = connection.execute(
        """SELECT a.lot_id, a.committed_quantity, o.order_status
           FROM allocations a JOIN order_lines ol ON a.order_line_id=ol.order_line_id
           JOIN orders o ON o.order_id=ol.order_id
           WHERE a.allocation_id=?""", (operation["allocation_id"],),
    ).fetchone()
    target = connection.execute(
        "SELECT location_type, active FROM locations WHERE location_id=?",
        (operation["target_location_id"],),
    ).fetchone()
    if not source or not assignment or not target:
        raise BusinessError("NOT_FOUND", "Partición, asignación o ubicación no encontrada", 404)
    loc = connection.execute("SELECT location_type, active FROM locations WHERE location_id=?", (source["location_id"],)).fetchone()
    if (source["lot_id"] != operation["lot_id"] or source["allocation_id"] != operation["allocation_id"]
        or assignment["lot_id"] != operation["lot_id"]):
        invalid("La asignación no corresponde a las piezas indicadas")
    if (source["quality_status"] != "conforming" or not loc or loc["location_type"] != "storage" or loc["active"] != 1
        or target["location_type"] != "quarantine" or target["active"] != 1):
        invalid("Las piezas deben estar conformes y en almacenamiento, con destino a cuarentena activa")
    if assignment["order_status"] in ("dispatched", "cancelled"):
        invalid("El pedido ya no admite este bloqueo")
    if source["quantity"] < operation["quantity"]:
        raise BusinessError("VERSION_CONFLICT", "La cantidad disponible cambió; prepare otra propuesta", 409)
    if lot["version"] != operation["expected_lot_version"] or source["version"] != operation["expected_partition_version"]:
        raise BusinessError("VERSION_CONFLICT", "El lote o la partición cambió; prepare otra propuesta", 409)
    return source


def register_routes(app, summarize_lot):
    @app.post("/v1/tools/preparar_bloqueo")
    async def prepare(request: Request):
        try:
            actor = authenticate(request)
            data = await read_json(request)
            required = ("schema_version", "request_id", "session_id", "lot_id", "allocation_id", "source_partition_id",
                        "target_location_id", "quantity", "reason", "expected_lot_version", "expected_partition_version")
            exact_fields(data, required)
            for field in ("request_id", "session_id", "lot_id", "allocation_id", "source_partition_id", "target_location_id"):
                identifier(data[field], field)
            quantity = positive_int(data["quantity"], "quantity")
            positive_int(data["expected_lot_version"], "expected_lot_version")
            positive_int(data["expected_partition_version"], "expected_partition_version")
            reason = data["reason"]
            if not isinstance(reason, str) or not (3 <= len(reason.strip()) <= 500):
                invalid("reason debe explicar el motivo del bloqueo")
            operation = {key: data[key] for key in ("lot_id", "allocation_id", "source_partition_id",
                            "target_location_id", "quantity", "expected_lot_version", "expected_partition_version")}
            instant = now_utc()
            operation_id = "op-" + uuid4().hex
            with closing(db_connection()) as conn:
                try:
                    conn.execute("BEGIN IMMEDIATE")
                    guarded(operation, conn)
                    before = summarize_lot(conn, data["lot_id"])
                    conn.execute(
                        """INSERT INTO operation_proposals(operation_id,operation_type,actor_id,session_id,lot_id,
                             allocation_id,source_partition_id,target_location_id,quantity,reason,expected_lot_version,
                             expected_partition_version,created_at,expires_at)
                             VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                        (operation_id, "block_quantity", actor, data["session_id"], data["lot_id"], data["allocation_id"],
                         data["source_partition_id"], data["target_location_id"], quantity, reason.strip(),
                         data["expected_lot_version"], data["expected_partition_version"], stamp(instant),
                         stamp(instant + timedelta(minutes=10))),
                    )
                    conn.execute("COMMIT")
                except Exception:
                    conn.execute("ROLLBACK")
                    raise
            return {"schema_version": VERSION, "status": "ok", "data": None,
                    "proposed_operation": {"operation_id": operation_id, "type": "block_quantity",
                        "target": {"lot_id": data["lot_id"], "allocation_id": data["allocation_id"],
                                   "source_partition_id": data["source_partition_id"],
                                   "target_location_id": data["target_location_id"]},
                        "quantity": quantity, "unit": before["data"]["unit"], "reason": reason.strip(),
                        "before": {"physical_quantity": before["data"]["physical_quantity"],
                                   "held_quantity": before["data"]["held_quantity"]},
                        "after": {"physical_quantity": before["data"]["physical_quantity"],
                                  "held_quantity": before["data"]["held_quantity"] + quantity},
                        "expected_versions": {"lot": data["expected_lot_version"],
                                              "partition": data["expected_partition_version"]},
                        "expires_at": stamp(instant + timedelta(minutes=10))},
                    "evidence": before["evidence"], "error": None}
        except BusinessError as e:
            return error_response(e)
        except (sqlite3.Error, OSError):
            return error_response(BusinessError("DEPENDENCY_UNAVAILABLE", "Fallo al preparar operación", 503))

    @app.post("/v1/operations/{operation_id}/confirm")
    async def confirm(operation_id: str, request: Request):
        try:
            actor = authenticate(request)
            identifier(operation_id, "operation_id")
            data = await read_json(request)
            exact_fields(data, ("schema_version", "request_id", "session_id", "operation_id", "confirmed", "idempotency_key"))
            for field in ("request_id", "session_id", "operation_id", "idempotency_key"):
                identifier(data[field], field)
            if data["operation_id"] != operation_id:
                invalid("operation_id no coincide con la ruta")
            if data["confirmed"] is not True:
                invalid("La ejecución requiere confirmed=true por acción explícita")
            fingerprint = sha({"operation_id": operation_id, "session_id": data["session_id"], "confirmed": True})
            with closing(db_connection()) as conn:
                try:
                    conn.execute("BEGIN IMMEDIATE")
                    prior = conn.execute("SELECT * FROM operation_idempotency WHERE idempotency_key=?",
                                         (data["idempotency_key"],)).fetchone()
                    if prior:
                        if (prior["request_fingerprint"] != fingerprint or prior["actor_id"] != actor):
                            raise BusinessError("IDEMPOTENCY_CONFLICT", "Clave de idempotencia reutilizada para otra operación", 409)
                        conn.execute("COMMIT")
                        return json.loads(prior["response_json"])
                    saved = conn.execute("SELECT * FROM operation_proposals WHERE operation_id=?", (operation_id,)).fetchone()
                    if not saved:
                        raise BusinessError("NOT_FOUND", "Operación no encontrada", 404)
                    if saved["actor_id"] != actor or saved["session_id"] != data["session_id"]:
                        raise BusinessError("FORBIDDEN", "La operación pertenece a otro actor o sesión", 403)
                    if saved["status"] != "pending":
                        raise BusinessError("VERSION_CONFLICT", "Esta operación ya se ejecutó", 409)
                    if now_utc() >= datetime.fromisoformat(saved["expires_at"].replace("Z", "+00:00")):
                        raise BusinessError("EXPIRED_OPERATION", "La propuesta expiró; prepare otra", 409)
                    source = guarded(saved, conn)
                    before = summarize_lot(conn, saved["lot_id"])
                    if not before:
                        raise BusinessError("NOT_FOUND", "Lote no encontrado", 404)
                    current = stamp(now_utc())
                    quantity = saved["quantity"]
                    if source["quantity"] == quantity:
                        conn.execute("DELETE FROM stock_partitions WHERE partition_id=?", (saved["source_partition_id"],))
                    else:
                        conn.execute("""UPDATE stock_partitions SET quantity=quantity-?, version=version+1, updated_at=?
                                     WHERE partition_id=?""", (quantity, current, saved["source_partition_id"]))
                    existing = conn.execute("""SELECT partition_id FROM stock_partitions
                        WHERE lot_id=? AND location_id=? AND quality_status='held' AND allocation_id=?""",
                        (saved["lot_id"], saved["target_location_id"], saved["allocation_id"]),
                    ).fetchone()
                    if existing:
                        target_id = existing["partition_id"]
                        conn.execute("""UPDATE stock_partitions SET quantity=quantity+?, version=version+1, updated_at=?
                                     WHERE partition_id=?""", (quantity, current, target_id))
                    else:
                        target_id = "stk-held-" + uuid4().hex
                        conn.execute("""INSERT INTO stock_partitions
                            (partition_id,lot_id,location_id,quality_status,allocation_id,quantity,updated_at)
                            VALUES (?,?,?,'held',?,?,?)""",
                            (target_id, saved["lot_id"], saved["target_location_id"], saved["allocation_id"], quantity, current),
                        )
                    conn.execute("UPDATE lots SET version=version+1, updated_at=? WHERE lot_id=?", (current, saved["lot_id"]))
                    after = summarize_lot(conn, saved["lot_id"])
                    if after["data"]["physical_quantity"] != before["data"]["physical_quantity"]:
                        raise BusinessError("VERSION_CONFLICT", "No se conservó la cantidad física; escritura revertida", 409)
                    movement_id = "mov-" + uuid4().hex
                    audit_id = "aud-" + uuid4().hex
                    conn.execute("""INSERT INTO inventory_movements(movement_id,operation_id,lot_id,allocation_id,
                        source_partition_id,target_partition_id,from_location_id,to_location_id,from_quality,to_quality,
                        quantity,actor_id,reason,created_at) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                        (movement_id, operation_id, saved["lot_id"], saved["allocation_id"], saved["source_partition_id"],
                         target_id, source["location_id"], saved["target_location_id"], "conforming", "held", quantity,
                         actor, saved["reason"], current),
                    )
                    conn.execute("""INSERT INTO audit_events(audit_id,operation_id,actor_id,action,before_json,
                        after_json,created_at) VALUES (?,?,?,?,?,?,?)""",
                        (audit_id, operation_id, actor, "block_quantity",
                         json.dumps(before["data"], sort_keys=True), json.dumps(after["data"], sort_keys=True), current),
                    )
                    response = {"schema_version": VERSION, "status": "ok", "operation_id": operation_id,
                        "data": {"lot_id": saved["lot_id"], "blocked_quantity": quantity,
                                 "physical_quantity": after["data"]["physical_quantity"],
                                 "held_quantity": after["data"]["held_quantity"],
                                 "assigned_usable_quantity": after["data"]["assigned_usable_quantity"],
                                 "available_quantity": after["data"]["available_quantity"],
                                 "order_impacts": after["data"]["order_impacts"]},
                        "movement_id": movement_id, "audit_id": audit_id, "evidence": after["evidence"], "error": None}
                    conn.execute("UPDATE operation_proposals SET status='confirmed', confirmed_at=?, result_json=? WHERE operation_id=?",
                                 (current, json.dumps(response), operation_id))
                    conn.execute("""INSERT INTO operation_idempotency(idempotency_key,operation_id,actor_id,
                                 request_fingerprint,response_json,created_at) VALUES (?,?,?,?,?,?)""",
                                 (data["idempotency_key"], operation_id, actor, fingerprint, json.dumps(response), current))
                    conn.execute("COMMIT")
                    return response
                except Exception:
                    conn.execute("ROLLBACK")
                    raise
        except BusinessError as e:
            return error_response(e)
        except (sqlite3.Error, OSError):
            return error_response(BusinessError("DEPENDENCY_UNAVAILABLE", "No se pudo confirmar la operación", 503))

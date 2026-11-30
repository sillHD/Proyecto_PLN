"""Primer servicio HTTP de lectura de la bodega (T04, contrato provisional v1).

Una consulta no modifica inventario. La identidad de usuario y las operaciones
confirmadas se implementaran separadamente y se acordaran en T20.
"""

from contextlib import closing
import os
from pathlib import Path
import secrets
import sqlite3
from urllib.parse import quote

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse


app = FastAPI(title="Bodega - dominio", version="0.1.0")
SCHEMA_VERSION = "1.0"
ALLOWED_TOOLS = frozenset({"consultar_lote"})


def failure(code: str, message: str, status_code: int, *, retryable: bool = False):
    return JSONResponse(
        status_code=status_code,
        content={
            "schema_version": SCHEMA_VERSION,
            "status": "error",
            "data": None,
            "evidence": [],
            "error": {"code": code, "message": message, "retryable": retryable, "details": {}},
        },
    )


def open_readonly_database():
    """La DB es obligatoria y se abre en modo lectura: no se crea al consultar."""
    value = os.getenv("DATABASE_URL", "")
    if not value.startswith("sqlite:///"):
        raise RuntimeError("DATABASE_URL debe ser una URL sqlite:/// de ruta absoluta")
    location = Path(value[len("sqlite:///"):])
    if not location.is_absolute() or not location.is_file():
        raise RuntimeError("No existe la base persistente indicada por DATABASE_URL")
    uri = "file:" + quote(str(location.resolve()), safe="/") + "?mode=ro"
    connection = sqlite3.connect(uri, uri=True)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    return connection


def summarize_lot(connection: sqlite3.Connection, lot_id: str):
    lot = connection.execute(
        """SELECT l.lot_id, l.reference_id, l.updated_at, l.version,
                  r.name AS reference_name, r.unit
             FROM lots AS l JOIN product_references AS r
               ON r.reference_id = l.reference_id
            WHERE l.lot_id = ?""",
        (lot_id,),
    ).fetchone()
    if lot is None:
        return None

    partitions = connection.execute(
        """SELECT s.partition_id, s.lot_id, s.quality_status, s.allocation_id,
                  s.quantity, s.location_id, s.updated_at, s.version,
                  loc.location_type, loc.active
             FROM stock_partitions AS s
             JOIN locations AS loc ON loc.location_id = s.location_id
            WHERE s.lot_id = ? ORDER BY s.partition_id""",
        (lot_id,),
    ).fetchall()
    allocations = connection.execute(
        """SELECT a.allocation_id, a.committed_quantity, ol.order_id,
                  a.version
             FROM allocations AS a
             JOIN order_lines AS ol ON ol.order_line_id = a.order_line_id
            WHERE a.lot_id = ? ORDER BY ol.order_id, a.allocation_id""",
        (lot_id,),
    ).fetchall()

    physical = sum(p["quantity"] for p in partitions)
    conforming = sum(p["quantity"] for p in partitions if p["quality_status"] == "conforming")
    held = sum(p["quantity"] for p in partitions if p["quality_status"] == "held")

    def usable(p):
        return p["quality_status"] == "conforming" and p["location_type"] == "storage" and p["active"] == 1

    assigned_usable = sum(p["quantity"] for p in partitions if p["allocation_id"] is not None and usable(p))
    free_usable = sum(p["quantity"] for p in partitions if p["allocation_id"] is None and usable(p))
    without_location = sum(p["quantity"] for p in partitions if p["location_type"] == "unassigned")
    impacts = []
    for a in allocations:
        assigned_here = sum(
            p["quantity"] for p in partitions
            if p["allocation_id"] == a["allocation_id"] and usable(p)
        )
        impacts.append({
            "order_id": a["order_id"],
            "allocation_id": a["allocation_id"],
            "committed_quantity": a["committed_quantity"],
            "usable_quantity": assigned_here,
            "shortfall_quantity": max(a["committed_quantity"] - assigned_here, 0),
        })

    evidence = [{
        "source": "lots",
        "record_id": lot["lot_id"],
        "updated_at": lot["updated_at"],
        "version": lot["version"],
        "data": {"reference_id": lot["reference_id"]},
    }]
    for p in partitions[:20]:
        evidence.append({
            "source": "stock_partitions",
            "record_id": p["partition_id"],
            "updated_at": p["updated_at"],
            "version": p["version"],
            "data": {
                "quantity": p["quantity"],
                "quality_status": p["quality_status"],
                "allocation_id": p["allocation_id"],
                "location_id": p["location_id"],
            },
        })

    return {
        "schema_version": SCHEMA_VERSION,
        "status": "ok",
        "tool": "consultar_lote",
        "data": {
            "lot_id": lot["lot_id"],
            "reference_id": lot["reference_id"],
            "reference_name": lot["reference_name"],
            "unit": lot["unit"],
            "physical_quantity": physical,
            "conforming_quantity": conforming,
            "held_quantity": held,
            "assigned_usable_quantity": assigned_usable,
            "available_quantity": free_usable,
            "unlocated_quantity": without_location,
            "order_impacts": impacts,
            "version": lot["version"],
            "updated_at": lot["updated_at"],
        },
        "evidence": evidence,
        "evidence_truncated": len(partitions) > 20,
    }


@app.get("/health")
def health():
    """Indica que el proceso responde, sin leer ni modificar la DB."""
    return {"status": "ok", "service": "bodega-backend", "schema_version": SCHEMA_VERSION}


from backend.operations import register_routes
register_routes(app, summarize_lot)

from backend.procedures import register_procedure_routes
register_procedure_routes(app)

from backend.quality_analysis import register_quality_routes
register_quality_routes(app)

from backend.logistics import register_logistics
register_logistics(app)

from backend.integration_reads import register_integration_reads
register_integration_reads(app)


@app.post("/v1/tools/{tool_name}")
async def tools(tool_name: str, request: Request):
    if tool_name not in ALLOWED_TOOLS:
        return failure("NOT_FOUND", "Herramienta no disponible", 404)

    expected = os.getenv("SERVICE_AUTH_TOKEN")
    if not expected:
        return failure("DEPENDENCY_UNAVAILABLE", "Autenticación interna no configurada", 503, retryable=True)
    supplied = request.headers.get("authorization", "")
    if not secrets.compare_digest(supplied, f"Bearer {expected}"):
        return failure("UNAUTHENTICATED", "Falta una credencial interna válida", 401)

    try:
        payload = await request.json()
    except ValueError:
        return failure("VALIDATION_ERROR", "Se requiere un objeto JSON válido", 400)
    if not isinstance(payload, dict) or set(payload) != {"schema_version", "lot_id"}:
        return failure("VALIDATION_ERROR", "Se requieren solo schema_version y lot_id", 400)
    if payload.get("schema_version") != SCHEMA_VERSION:
        return failure("VALIDATION_ERROR", "Versión de contrato no admitida", 400)
    lot_id = payload.get("lot_id")
    if not isinstance(lot_id, str) or not 1 <= len(lot_id) <= 80 or not lot_id.isascii() or not all(c.isalnum() or c in "-_" for c in lot_id):
        return failure("VALIDATION_ERROR", "lot_id debe ser un identificador válido", 400)

    try:
        with closing(open_readonly_database()) as connection:
            result = summarize_lot(connection, lot_id)
    except (RuntimeError, sqlite3.Error, OSError):
        return failure("DEPENDENCY_UNAVAILABLE", "No se pudo consultar el inventario", 503, retryable=True)
    if result is None:
        return failure("NOT_FOUND", "No se encontró el lote solicitado", 404)
    return result

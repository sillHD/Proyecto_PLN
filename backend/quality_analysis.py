"""T17: analitica descriptiva de calidad con calculos deterministas.

La consulta no modifica inventario, inspecciones, pedidos ni envios. Una pieza
se cuenta una sola vez por etapa: la ultima inspeccion de esa etapa, dentro
 del intervalo solicitado, define su estado. Tasas = piezas no conformes /
 piezas inspeccionadas, nunca promedio sin ponderar de tasas por lote.

No se atribuye causalidad a proveedores, procesos, maquinas ni turnos.
El cálculo puro no modifica tablas; la ruta HTTP guarda un snapshot inmutable
para que gráficos, narrativa y exportaciones recuperen el mismo análisis.
"""

from collections import Counter, defaultdict
from contextlib import closing
from datetime import datetime, timezone
from hashlib import sha256
from pathlib import Path
from urllib.parse import quote
import json
import os
import secrets
import sqlite3

from fastapi import Request
from fastapi.responses import JSONResponse

SCHEMA_VERSION = "1.0"
TARGETS = frozenset({"lot", "reference", "supplier", "fabrication", "shipment"})
STAGES = frozenset({"incoming", "in_process", "pre_dispatch", "post_dispatch"})


def _instant(value):
    if not isinstance(value, str) or not value or ("Z" not in value and "+" not in value and value.count("-") <= 2):
        raise ValueError("La fecha debe estar en ISO 8601 con zona horaria")
    try:
        result = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError as exc:
        raise ValueError("Fecha ISO 8601 no válida") from exc
    if result.tzinfo is None or result.utcoffset() is None:
        raise ValueError("La fecha debe incluir zona horaria")
    return result.astimezone(timezone.utc)


def _warning(code, message):
    return {"code": code, "message": message}


def _rate(numerator, denominator):
    return numerator / denominator if denominator else None


def _rows(connection, query, params=()):
    return [dict(row) for row in connection.execute(query, params).fetchall()]


def _valid_target(connection, target_type, target_id):
    tables = {
        "lot": ("lots", "lot_id"),
        "reference": ("product_references", "reference_id"),
        "supplier": ("quality_suppliers", "supplier_id"),
        "fabrication": ("fabrication_runs", "fabrication_run_id"),
        "shipment": ("quality_shipments", "shipment_id"),
    }
    table, pk = tables[target_type]  # solo lista cerrada, jamás SQL proporcionado por cliente
    return connection.execute(f"SELECT 1 FROM {table} WHERE {pk}=?", (target_id,)).fetchone() is not None


def _selected_lots(connection, target_type, target_id):
    if target_type == "lot":
        return [target_id]
    if target_type == "reference":
        return [r[0] for r in connection.execute("SELECT lot_id FROM lots WHERE reference_id=? ORDER BY lot_id", (target_id,))]
    if target_type == "supplier":
        return [r[0] for r in connection.execute("""
           SELECT DISTINCT g.lot_id FROM lot_genealogy g
           JOIN raw_material_batches m ON m.material_batch_id=g.material_batch_id
           WHERE m.supplier_id=? ORDER BY g.lot_id""", (target_id,))]
    if target_type == "fabrication":
        return [r[0] for r in connection.execute(
            "SELECT DISTINCT lot_id FROM lot_genealogy WHERE fabrication_run_id=? ORDER BY lot_id", (target_id,))]
    return [r[0] for r in connection.execute(
        "SELECT DISTINCT lot_id FROM quality_shipment_lines WHERE shipment_id=? ORDER BY lot_id", (target_id,))]


def calculate_quality(connection, *, target_type, target_id, stage="pre_dispatch", start_at=None, end_at=None):
    """Agrega un corte de inspecciones; retorna None si el ID objetivo no existe."""
    if target_type not in TARGETS or stage not in STAGES:
        raise ValueError("Ámbito o etapa de inspección no admitida")
    if not isinstance(target_id, str) or not (1 <= len(target_id) <= 80) or not all(c.isascii() and (c.isalnum() or c in "-_") for c in target_id):
        raise ValueError("target_id debe ser un identificador válido")
    start = _instant(start_at) if start_at is not None else None
    end = _instant(end_at) if end_at is not None else None
    if start is not None and end is not None and start >= end:
        raise ValueError("El inicio del intervalo debe ser anterior al fin")
    if not _valid_target(connection, target_type, target_id):
        return None

    lots = _selected_lots(connection, target_type, target_id)
    if not lots:
        return _empty_result(target_type, target_id, stage, start_at, end_at, [])
    markers = ",".join("?" for _ in lots)
    lot_meta = _rows(connection,
        f"SELECT lot_id, reference_id FROM lots WHERE lot_id IN ({markers}) ORDER BY lot_id", lots)
    samples = _rows(connection, f"""
        SELECT i.inspection_id, q.sample_id, q.lot_id, i.inspection_stage,
               i.inspected_at, i.outcome, i.shipment_line_id
          FROM inspection_events i JOIN quality_samples q ON q.sample_id=i.sample_id
         WHERE q.lot_id IN ({markers}) AND i.inspection_stage=?
         ORDER BY i.inspected_at, i.inspection_id""", (*lots, stage))
    if target_type == "shipment" and stage == "post_dispatch":
        shipments = _rows(connection,
            "SELECT shipment_line_id FROM quality_shipment_lines WHERE shipment_id=?", (target_id,))
        accepted_lines = {s["shipment_line_id"] for s in shipments}
        samples = [s for s in samples if s["shipment_line_id"] in accepted_lines]

    relevant = [row for row in samples if (start is None or _instant(row["inspected_at"]) >= start)
                and (end is None or _instant(row["inspected_at"]) < end)]
    last_by_unit = {}
    for row in relevant:
        previous = last_by_unit.get(row["sample_id"])
        if previous is None or (_instant(row["inspected_at"]), row["inspection_id"]) > (_instant(previous["inspected_at"]), previous["inspection_id"]):
            last_by_unit[row["sample_id"]] = row
    chosen = sorted(last_by_unit.values(), key=lambda r: (r["lot_id"], r["sample_id"]))

    genealogy = _rows(connection, f"""
        SELECT g.lot_id, g.material_batch_id, g.fabrication_run_id,
               m.supplier_id, f.process_code, f.shift_code
          FROM lot_genealogy g
          JOIN raw_material_batches m ON m.material_batch_id=g.material_batch_id
          JOIN fabrication_runs f ON f.fabrication_run_id=g.fabrication_run_id
         WHERE g.lot_id IN ({markers})
         ORDER BY g.lot_id,g.material_batch_id,g.fabrication_run_id""", lots)
    suppliers_by_lot = defaultdict(set)
    shifts_by_lot = defaultdict(set)
    for g in genealogy:
        if g["supplier_id"] is not None:
            suppliers_by_lot[g["lot_id"]].add(g["supplier_id"])
        shifts_by_lot[g["lot_id"]].add((g["process_code"], g["shift_code"]))

    # En una consulta por proveedor, un lote con varios proveedores NO es
    # atribuible al proveedor buscado. Se excluye del numerador/denominador
    # y se advierte; la trazabilidad del lote permanece visible.
    if target_type == "supplier":
        attributable_lots = {lot for lot in lots if suppliers_by_lot[lot] == {target_id}}
        relevant = [row for row in relevant if row["lot_id"] in attributable_lots]
        chosen = [row for row in chosen if row["lot_id"] in attributable_lots]

    ids = [row["inspection_id"] for row in chosen]
    defect_rows = _rows(connection, f"""
        SELECT inspection_id, defect_code FROM inspection_defects
        WHERE inspection_id IN ({','.join('?' for _ in ids)}) ORDER BY inspection_id,defect_code""", ids) if ids else []
    n = len(chosen)
    defects = sum(r["outcome"] == "nonconforming" for r in chosen)
    reps = len(relevant) - n
    refs = {m["reference_id"] for m in lot_meta}
    missing = sorted(l for l in lots if not suppliers_by_lot[l])
    multiple = sorted(l for l in lots if len(suppliers_by_lot[l]) > 1)
    warnings = [_warning("DESCRIPTIVE_ONLY", "Las asociaciones observadas no demuestran causalidad ni defecto físico por IA."),
                _warning("COVERAGE_UNKNOWN", "No existe denominador fiable de producción inspeccionable; la cobertura de muestreo es desconocida.")]
    if not n:
        warnings.append(_warning("ZERO_DENOMINATOR", "No hay piezas inspeccionadas en el período y etapa seleccionados."))
    elif n < 10:
        warnings.append(_warning("SMALL_SAMPLE", "Muestra pequeña; interpretar comparaciones con cautela."))
    if reps:
        warnings.append(_warning("REINSPECTION_DEDUP", f"Se excluyeron {reps} reinspecciones del conteo de piezas."))
    if missing:
        warnings.append(_warning("UNKNOWN_ORIGIN", f"Sin proveedor identificado en: {', '.join(missing)}."))
    if multiple:
        warnings.append(_warning("MULTIPLE_ORIGINS", f"No atribuir defectos a un proveedor único en: {', '.join(multiple)}."))
        if target_type == "supplier":
            warnings.append(_warning("AMBIGUOUS_ORIGIN_EXCLUDED", "Los lotes multiorigen quedan excluidos de la tasa de este proveedor."))
    if len(refs) > 1:
        warnings.append(_warning("MIXED_REFERENCES", "Se mezclan referencias distintas: no se presenta una tasa global comparable."))
    if len({s for v in shifts_by_lot.values() for s in v}) > 1:
        warnings.append(_warning("PROCESS_SHIFT_CONFOUNDING", "Cambian proceso o turno entre lotes; no atribuir diferencias al proveedor."))
    if target_type == "shipment" and stage != "post_dispatch":
        warnings.append(_warning("SHIPMENT_COHORT", "Estas inspecciones son del lote antes del envío; no se atribuyen necesariamente a las unidades despachadas."))

    by_lot = defaultdict(list)
    by_month = defaultdict(list)
    by_supplier = defaultdict(list)
    for sample in chosen:
        by_lot[sample["lot_id"]].append(sample)
        by_month[_instant(sample["inspected_at"]).strftime("%Y-%m")].append(sample)
        origin = suppliers_by_lot[sample["lot_id"]]
        if len(origin) == 1:
            by_supplier[next(iter(origin))].append(sample)
    groups = []
    for lot in sorted(lots):
        members = by_lot[lot]
        count_bad = sum(r["outcome"] == "nonconforming" for r in members)
        groups.append({"dimension": "lot_id", "key": lot,
                       "numerator": count_bad, "denominator": len(members),
                       "rate": _rate(count_bad, len(members)), "unit": "piece"})
    for supplier_id in sorted(by_supplier):
        members = by_supplier[supplier_id]
        count_bad = sum(r["outcome"] == "nonconforming" for r in members)
        groups.append({"dimension": "supplier_id", "key": supplier_id,
                       "numerator": count_bad, "denominator": len(members),
                       "rate": _rate(count_bad, len(members)), "unit": "piece"})
    series = [{"period": month, "numerator": sum(r["outcome"] == "nonconforming" for r in members),
               "denominator": len(members), "rate": _rate(sum(r["outcome"] == "nonconforming" for r in members), len(members))}
              for month, members in sorted(by_month.items())]
    # Huella basada en datos realmente usados; no incorpora reloj ni detalles del cliente.
    material = {"scope": [target_type, target_id], "stage": stage,
                "start_at": start_at, "end_at": end_at,
                "lot_meta": lot_meta, "genealogy": genealogy, "relevant_inspections": relevant,
                "defects": defect_rows}
    digest = sha256(json.dumps(material, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")).hexdigest()
    evidence = [{"source": "inspection_events", "record_id": r["inspection_id"],
                 "updated_at": r["inspected_at"], "version": 1,
                 "data": {"lot_id": r["lot_id"], "stage": stage, "outcome": r["outcome"]}}
                for r in chosen[:50]]
    result = {
        "schema_version": SCHEMA_VERSION,
        "analysis_id": "ANL-" + digest[:16],
        "snapshot_id": "sha256:" + digest,
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "scope": {"target_type": target_type, "target_id": target_id},
        "target_id": target_id,
        "filters": {"stage": stage, "start_at": start_at, "end_at": end_at},
        "metrics": {"inspected_units": n, "nonconforming_units": defects,
                    "numerator": defects, "denominator": n,
                    "defect_rate": _rate(defects, n) if len(refs) <= 1 else None,
                    "defect_records": len(defect_rows),
                    "reinspection_events_excluded": reps,
                    "sampling_coverage": None, "unit": "piece"},
        "groups": groups,
        "series": series,
        "defect_types": [{"code": k, "records": v} for k, v in sorted(Counter(r["defect_code"] for r in defect_rows).items())],
        "missing": {"unknown_origin_lot_ids": missing, "multiple_origin_lot_ids": multiple},
        "warnings": warnings,
        "evidence": evidence,
        "evidence_truncated": len(chosen) > 50,
        "snapshot_persisted": False,
        "demo_only": True,
    }
    return result


def _empty_result(target_type, target_id, stage, start_at, end_at, lots):
    # Target válido sin lotes vinculados: ninguna división entre cero.
    digest = sha256(json.dumps([target_type, target_id, stage, start_at, end_at, lots]).encode()).hexdigest()
    return {
        "schema_version": SCHEMA_VERSION, "analysis_id": "ANL-" + digest[:16],
        "snapshot_id": "sha256:" + digest,
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "scope": {"target_type": target_type, "target_id": target_id}, "target_id": target_id,
        "filters": {"stage": stage, "start_at": start_at, "end_at": end_at},
        "metrics": {"inspected_units": 0, "nonconforming_units": 0, "numerator": 0,
                    "denominator": 0, "defect_rate": None, "defect_records": 0,
                    "reinspection_events_excluded": 0, "sampling_coverage": None, "unit": "piece"},
        "groups": [], "series": [], "defect_types": [],
        "missing": {"unknown_origin_lot_ids": [], "multiple_origin_lot_ids": []},
        "warnings": [_warning("ZERO_DENOMINATOR", "No hay piezas inspeccionadas; tasa no calculable."),
                     _warning("DESCRIPTIVE_ONLY", "No inferir causalidad.")],
        "evidence": [], "evidence_truncated": False, "snapshot_persisted": False, "demo_only": True,
    }



def _open_analysis_database():
    """Abre una base persistente existente sin crearla, con lectura y guardado del snapshot.

    Se escribe solo en analysis_snapshots, nunca en inventario, inspecciones o pedidos.
    """
    value = os.getenv("DATABASE_URL", "")
    if not value.startswith("sqlite:///"):
        raise RuntimeError("DATABASE_URL debe ser una URL sqlite:/// de ruta absoluta")
    location = Path(value[len("sqlite:///"):])
    if not location.is_absolute() or not location.is_file():
        raise RuntimeError("No existe la base persistente indicada por DATABASE_URL")
    uri = "file:" + quote(str(location.resolve()), safe="/") + "?mode=rw"
    connection = sqlite3.connect(uri, uri=True, timeout=5)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    return connection


def _persist_snapshot(connection, result):
    """Guarda un análisis sólo una vez; recupera el original en llamadas repetidas."""
    # calculate_quality sigue siendo puro y sus pruebas deben permanecer iguales.
    snapshot = {**result, "snapshot_persisted": True}
    row = connection.execute(
        "SELECT snapshot_id, payload_json FROM analysis_snapshots WHERE analysis_id=?",
        (snapshot["analysis_id"],),
    ).fetchone()
    if row is not None:
        if row["snapshot_id"] != snapshot["snapshot_id"]:
            raise RuntimeError("Conflicto de identificadores de análisis; no sobrescribir")
        return json.loads(row["payload_json"])
    connection.execute(
        "INSERT INTO analysis_snapshots(analysis_id,snapshot_id,generated_at,payload_json) VALUES (?,?,?,?)",
        (snapshot["analysis_id"], snapshot["snapshot_id"], snapshot["generated_at"],
         json.dumps(snapshot, ensure_ascii=False, sort_keys=True, separators=(",", ":"))),
    )
    return snapshot


def _authorized(request, failure):
    """Restringe ambas rutas al servicio interno, sin aceptar roles del payload."""
    token = os.getenv("SERVICE_AUTH_TOKEN")
    if not token:
        return failure("DEPENDENCY_UNAVAILABLE", "Autenticación interna no configurada", 503, retryable=True)
    if not secrets.compare_digest(request.headers.get("authorization", ""), f"Bearer {token}"):
        return failure("UNAUTHENTICATED", "Falta una credencial interna válida", 401)
    return None


def register_quality_routes(app):
    """Expone cálculo y recuperación del snapshot; inventario siempre inalterado."""
    @app.post("/v1/tools/analisis_calidad")
    async def analisis_calidad(request: Request):
        from backend.main import failure
        rejected = _authorized(request, failure)
        if rejected is not None:
            return rejected
        try:
            body = await request.json()
        except ValueError:
            return failure("VALIDATION_ERROR", "Se requiere JSON válido", 400)
        keys = {"schema_version", "target_type", "target_id", "stage", "start_at", "end_at"}
        if not isinstance(body, dict) or set(body).difference(keys) or not {"schema_version", "target_type", "target_id"}.issubset(body):
            return failure("VALIDATION_ERROR", "Campos de análisis no admitidos o incompletos", 400)
        if body.get("schema_version") != SCHEMA_VERSION:
            return failure("VALIDATION_ERROR", "Versión de contrato no admitida", 400)
        try:
            with closing(_open_analysis_database()) as conn:
                # Una lectura y su snapshot corresponden al mismo estado de DB.
                conn.execute("BEGIN IMMEDIATE")
                try:
                    data = calculate_quality(conn, target_type=body["target_type"],
                                             target_id=body["target_id"],
                                             stage=body.get("stage", "pre_dispatch"),
                                             start_at=body.get("start_at"), end_at=body.get("end_at"))
                    if data is None:
                        conn.rollback()
                        return failure("NOT_FOUND", "No se encontró el ámbito solicitado", 404)
                    stored = _persist_snapshot(conn, data)
                    conn.commit()
                except Exception:
                    conn.rollback()
                    raise
        except (ValueError, TypeError) as exc:
            return failure("VALIDATION_ERROR", str(exc), 400)
        except (sqlite3.Error, RuntimeError, OSError):
            return failure("DEPENDENCY_UNAVAILABLE", "No se pudo guardar el análisis de calidad", 503, retryable=True)
        return {"schema_version": SCHEMA_VERSION, "status": "ok", "tool": "analisis_calidad",
                "data": stored, "evidence": stored["evidence"]}

    @app.get("/v1/analyses/{analysis_id}")
    async def recuperar_analisis(analysis_id: str, request: Request):
        from backend.main import failure
        rejected = _authorized(request, failure)
        if rejected is not None:
            return rejected
        if not (len(analysis_id) == 20 and analysis_id.startswith("ANL-") and
                all(ch in "0123456789abcdef" for ch in analysis_id[4:])):
            return failure("VALIDATION_ERROR", "Identificador de análisis no válido", 400)
        try:
            with closing(_open_analysis_database()) as conn:
                row = conn.execute("SELECT payload_json FROM analysis_snapshots WHERE analysis_id=?",
                                   (analysis_id,)).fetchone()
        except (sqlite3.Error, RuntimeError, OSError):
            return failure("DEPENDENCY_UNAVAILABLE", "No se pudo recuperar el análisis", 503, retryable=True)
        if row is None:
            return failure("NOT_FOUND", "No se encontró el análisis solicitado", 404)
        data = json.loads(row["payload_json"])
        return {"schema_version": SCHEMA_VERSION, "status": "ok", "tool": "recuperar_analisis",
                "data": data, "evidence": data["evidence"]}

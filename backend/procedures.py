"""T05: consulta HTTP de procedimientos de demostración versionados.

Solo lectura: nunca modifica inventario, no crea base de datos y no invoca IA.
Esta herramienta comparte el servicio HTTP del backend existente.
"""

from datetime import date, datetime, timezone
import json
import os
from pathlib import Path
import re
import secrets

from fastapi import Request
from fastapi.responses import JSONResponse


VERSION = "1.0"
CATALOG = Path(__file__).resolve().parents[1] / "procedures" / "catalog_v1.json"
_ID = re.compile(r"[A-Z0-9][A-Z0-9-]{0,79}\Z")
_REQUIRED = {
    "procedure_id", "procedure_version", "effective_from", "valid_until", "updated_at",
    "title", "applies_when", "requirements", "steps", "authorized_roles", "escalate_when",
}


def _fail(code, message, status_code, *, retryable=False, details=None):
    return JSONResponse(
        status_code=status_code,
        content={"schema_version": VERSION, "status": "error", "data": None, "evidence": [],
                 "error": {"code": code, "message": message, "retryable": retryable,
                           "details": details if details is not None else {}}},
    )


def _catalog():
    """Valida el catálogo de lectura. Fallos nunca devuelven datos inventados."""
    document = json.loads(CATALOG.read_text(encoding="utf-8"))
    if not isinstance(document, dict) or document.get("schema_version") != VERSION or document.get("demo_only") is not True:
        raise ValueError("Catálogo o versión no válidos")
    entries = document.get("procedures")
    if not isinstance(entries, list) or not entries:
        raise ValueError("Catálogo vacío")
    keys = set()
    for p in entries:
        if not isinstance(p, dict) or not _REQUIRED.issubset(p):
            raise ValueError("Campos obligatorios ausentes")
        if not all(isinstance(p[k], str) and p[k] for k in
                   ("procedure_id", "procedure_version", "effective_from", "updated_at", "title", "applies_when")):
            raise ValueError("Campos de identificación inválidos")
        if not _ID.fullmatch(p["procedure_id"]):
            raise ValueError("ID de procedimiento inválido")
        date.fromisoformat(p["effective_from"])
        if p["valid_until"] is not None:
            if not isinstance(p["valid_until"], str) or date.fromisoformat(p["valid_until"]) <= date.fromisoformat(p["effective_from"]):
                raise ValueError("Vigencia inválida")
        datetime.fromisoformat(p["updated_at"].replace("Z", "+00:00"))
        for field in ("requirements", "steps", "authorized_roles", "escalate_when"):
            if not isinstance(p[field], list) or not p[field] or any(not isinstance(v, str) or not v.strip() for v in p[field]):
                raise ValueError("Lista de procedimiento inválida")
        if not set(p["authorized_roles"]).issubset({"quality", "logistics", "viewer"}):
            raise ValueError("Rol de procedimiento inválido")
        key = (p["procedure_id"], p["procedure_version"])
        if key in keys:
            raise ValueError("Versión de procedimiento duplicada")
        keys.add(key)
    return document


def register_procedure_routes(app):
    @app.post("/v1/tools/consultar_procedimiento")
    async def consultar_procedimiento(request: Request):
        expected = os.getenv("SERVICE_AUTH_TOKEN", "")
        if not expected:
            return _fail("DEPENDENCY_UNAVAILABLE", "Autenticación interna no configurada", 503, retryable=True)
        if not secrets.compare_digest(request.headers.get("authorization", ""), f"Bearer {expected}"):
            return _fail("UNAUTHENTICATED", "Falta credencial interna válida", 401)
        try:
            data = await request.json()
        except ValueError:
            return _fail("VALIDATION_ERROR", "Se requiere JSON válido", 400)
        if not isinstance(data, dict) or set(data) not in ({"schema_version", "procedure_id"}, {"schema_version", "procedure_id", "on_date"}):
            return _fail("VALIDATION_ERROR", "Se requieren schema_version y procedure_id; on_date es opcional", 400)
        procedure_id = data.get("procedure_id")
        if data.get("schema_version") != VERSION or not isinstance(procedure_id, str) or not _ID.fullmatch(procedure_id):
            return _fail("VALIDATION_ERROR", "Versión o procedure_id inválido", 400)
        on_date = data.get("on_date", datetime.now(timezone.utc).date().isoformat())
        if not isinstance(on_date, str) or not re.fullmatch(r"\d{4}-\d{2}-\d{2}", on_date):
            return _fail("VALIDATION_ERROR", "on_date debe ser AAAA-MM-DD", 400)
        try:
            target_date = date.fromisoformat(on_date)
        except ValueError:
            return _fail("VALIDATION_ERROR", "on_date no es una fecha válida", 400)
        try:
            catalog = _catalog()
        except (OSError, UnicodeError, ValueError, TypeError):
            return _fail("DEPENDENCY_UNAVAILABLE", "El catálogo de procedimientos no está disponible o es inválido", 503, retryable=True)
        matches = [p for p in catalog["procedures"] if
                   p["procedure_id"] == procedure_id
                   and date.fromisoformat(p["effective_from"]) <= target_date
                   and (p["valid_until"] is None or target_date < date.fromisoformat(p["valid_until"]))]
        if not matches:
            return _fail("NOT_FOUND", "No existe un procedimiento vigente para la consulta; escalar a calidad u operaciones", 404,
                         details={"escalate": True})
        if len(matches) != 1:
            return _fail("DEPENDENCY_UNAVAILABLE", "Hay versiones vigentes incompatibles; requiere revisión", 503)
        p = matches[0]
        return {
            "schema_version": VERSION, "status": "ok", "tool": "consultar_procedimiento",
            "data": {**p, "demo_only": True, "notice": catalog["notice"]},
            "evidence": [{"source": "procedures", "record_id": p["procedure_id"],
                          "procedure_id": p["procedure_id"], "procedure_version": p["procedure_version"],
                          "updated_at": p["updated_at"], "version": 1,
                          "data": {"effective_from": p["effective_from"], "valid_until": p["valid_until"], "demo_only": True}}],
            "error": None,
        }

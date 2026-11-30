"""Migraciones SQLite seguras y repetibles para la bodega.

- Nunca ejecuta seed ni elimina datos.
- Lleva historial SHA-256 de cada migracion y prohibe editar una ya aplicada.
- Ejecuta cada migracion y su registro dentro de la MISMA transaccion.
- Rechaza bases preexistentes sin historial para evitar dobles aplicaciones.
- CLI respalda una base existente antes de cualquier nueva migracion.

Ejemplos, desde la raiz del proyecto:
  python -m backend.migrate --database /ruta/absoluta/bodega.sqlite3 --create
  python -m backend.migrate --database /ruta/absoluta/bodega.sqlite3
"""

import argparse
from contextlib import closing
from datetime import datetime, timezone
import hashlib
from pathlib import Path
import sqlite3
from uuid import uuid4

ROOT = Path(__file__).resolve().parents[1]
MIGRATIONS_DIR = ROOT / "db" / "migrations"


class MigrationError(RuntimeError):
    """Problema de migracion: no se debe reemplazar ni reiniciar la DB."""


def migration_files(directory=MIGRATIONS_DIR):
    directory = Path(directory)
    files = sorted(directory.glob("[0-9][0-9][0-9]_*.sql"))
    if not files:
        raise MigrationError("No se encontraron archivos SQL de migracion")
    numbers = [int(p.name[:3]) for p in files]
    if numbers != list(range(1, len(numbers) + 1)):
        raise MigrationError("Las migraciones deben estar numeradas 001, 002, ... sin saltos ni duplicados")
    return files


def _history_exists(connection):
    return connection.execute(
        "SELECT 1 FROM sqlite_master WHERE type='table' AND name='schema_migrations'"
    ).fetchone() is not None


def pending_migrations(connection, directory=MIGRATIONS_DIR):
    """Solo inspecciona; no altera la base. Valida historiales existentes."""
    files = migration_files(directory)
    known = {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in files}
    if not _history_exists(connection):
        other_tables = connection.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'"
        ).fetchall()
        if other_tables:
            raise MigrationError(
                "La base ya contiene tablas pero no historial de migraciones. "
                "No se modifica ni se reinicia: requiere adopcion manual verificada."
            )
        return files
    rows = connection.execute("SELECT filename, sha256 FROM schema_migrations").fetchall()
    applied = dict(rows)
    if len(applied) != len(rows):
        raise MigrationError("El historial de migraciones es inconsistente")
    for name, saved_hash in applied.items():
        if name not in known or known[name] != saved_hash:
            raise MigrationError(f"Migracion aplicada alterada o ausente: {name}. No editar migraciones existentes.")
    encountered_pending = False
    for path in files:
        if path.name not in applied:
            encountered_pending = True
        elif encountered_pending:
            raise MigrationError("El historial de migraciones tiene saltos")
    return [path for path in files if path.name not in applied]


def _sql_statements(path):
    """Separa sentencias completas, respetando cuerpos CREATE TRIGGER ... END;."""
    sql = path.read_text(encoding="utf-8")
    wrapper = {"PRAGMA FOREIGN_KEYS = ON;": 0, "BEGIN TRANSACTION;": 0, "COMMIT;": 0}
    buffer = ""
    for line in sql.splitlines(keepends=True):
        key = line.strip().upper()
        if key in wrapper:
            wrapper[key] += 1
            continue
        buffer += line
        if sqlite3.complete_statement(buffer):
            if buffer.strip():
                yield buffer
            buffer = ""
    if buffer.strip() and not buffer.lstrip().startswith("--"):
        raise MigrationError(f"SQL incompleto en {path.name}")
    if wrapper != {"PRAGMA FOREIGN_KEYS = ON;": 1, "BEGIN TRANSACTION;": 1, "COMMIT;": 1}:
        raise MigrationError(f"Formato de transaccion no reconocido en {path.name}")


def apply_migrations(connection, directory=MIGRATIONS_DIR):
    """Aplica migraciones pendientes sobre una conexion YA abierta, sin cerrar la conexion."""
    if connection.in_transaction:
        raise MigrationError("Finalice la transaccion activa antes de ejecutar migraciones")
    connection.execute("PRAGMA foreign_keys = ON")
    if connection.execute("PRAGMA foreign_keys").fetchone()[0] != 1:
        raise MigrationError("No fue posible activar las claves foraneas")
    pending_migrations(connection, directory)
    if not _history_exists(connection):
        connection.execute("""CREATE TABLE schema_migrations (
            filename TEXT PRIMARY KEY,
            sha256 TEXT NOT NULL,
            applied_at TEXT NOT NULL
        )""")
    applied_now = []
    for file in migration_files(directory):
        connection.execute("BEGIN IMMEDIATE")
        try:
            # Leer otra vez dentro del bloqueo para cubrir dos migradores simultaneos.
            pending = pending_migrations(connection, directory)
            if file not in pending:
                connection.execute("COMMIT")
                continue
            # Rechazar una migracion invalidada ANTES de ejecutar cualquier SQL.
            statements = list(_sql_statements(file))
            for statement in statements:
                connection.execute(statement)
            connection.execute(
                "INSERT INTO schema_migrations(filename, sha256, applied_at) VALUES (?,?,?)",
                (file.name, hashlib.sha256(file.read_bytes()).hexdigest(),
                 datetime.now(timezone.utc).isoformat()),
            )
            connection.execute("COMMIT")
            applied_now.append(file.name)
        except Exception:
            connection.execute("ROLLBACK")
            raise
    return applied_now


def upgrade_database(path, *, create=False, directory=MIGRATIONS_DIR):
    """Actualiza una DB; una base existente siempre se respalda antes de cambios."""
    path = Path(path).expanduser().resolve()
    existed = path.exists()
    if not existed and not create:
        raise MigrationError("La base no existe. Para crearla expresamente, utilice --create")
    if existed and not path.is_file():
        raise MigrationError("La ruta no corresponde a un archivo de base de datos")
    if not existed:
        if not path.parent.exists():
            raise MigrationError("La carpeta de destino no existe")
    backup_path = None
    with closing(sqlite3.connect(path)) as connection:
        pending = pending_migrations(connection, directory)
        if existed and pending:
            backup_path = path.with_name(
                f"{path.name}.backup-{datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')}-{uuid4().hex[:8]}"
            )
            # backup() copia un snapshot consistente, incluso si hay WAL.
            with closing(sqlite3.connect(backup_path)) as backup:
                connection.backup(backup)
        applied = apply_migrations(connection, directory)
    return applied, backup_path


def main():
    parser = argparse.ArgumentParser(description="Migraciones SQLite sin borrar datos")
    parser.add_argument("--database", required=True, help="Ruta del archivo SQLite")
    parser.add_argument("--create", action="store_true", help="Permitir crear DB nueva de forma explicita")
    args = parser.parse_args()
    try:
        applied, backup = upgrade_database(args.database, create=args.create)
    except (MigrationError, sqlite3.Error, OSError) as exc:
        parser.exit(1, f"Migracion detenida sin reinicio de datos: {exc}\n")
    print("Migraciones aplicadas:", ", ".join(applied) if applied else "ninguna; esquema actualizado")
    if backup:
        print("Respaldo previo:", backup)


if __name__ == "__main__":
    main()

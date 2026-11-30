# T02 — Primera migración y pruebas de integridad

**Estado:** implementación inicial local; T02 sigue abierta hasta completar invariantes, migraciones repetibles y verificaciones de integración.

## Archivos

- `db/migrations/001_initial.sql`: prototipo de migración SQLite con referencias, lotes, ubicaciones, pedidos, líneas, asignaciones y particiones físicas.
- `tests/domain/test_t02_schema.py`: pruebas unitarias con base SQLite temporal, sin IA ni servicios externos.

## Ejecutar desde la raíz del repositorio

```bash
python -m unittest discover -s tests/domain -p "test_t02_schema.py" -v
```

## Evidencia de ejecución local del paquete

```text
test_cantidades_invalidas_rechazadas ... ok
test_referencia_lote_no_coincidente_rechazada ... ok
test_s03_inicial ... ok
test_s04_particiones_despues_bloqueo ... ok

Ran 4 tests

OK
```

Las pruebas se ejecutaron con `sqlite3` y `unittest` en una base de datos en memoria. Tras añadir los archivos a `main`, el responsable debe ejecutar el comando sobre una copia actualizada del repositorio y registrar allí el resultado real, o aportar una captura de terminal.

## Resultado del escenario S03/S04

- L-025: 40 piezas físicas inicialmente, 30 asignadas a P-018 y 10 libres.
- Prueba de particionado después de bloqueo hipotético de 5 piezas asignadas: 40 físicas, 5 retenidas, 35 conformes, 25 asignadas utilizables, 10 libres y déficit de pedido de 5.
- Rechazo por CHECK de cantidades negativas.
- Rechazo por FK compuesta de una asignación a lote con referencia incompatible.

## Límites y trabajo pendiente

- **No implementa** la preparación/confirmación segura, permisos, auditoría ni idempotencia: T04.
- **No son fixtures T03** ni se cargan automáticamente en una DB persistente.
- **No cubre aún todas las invariantes CA-06**: no se comprueban de forma general los excesos de asignaciones sobre saldos, operaciones concurrentes, traslados ni despachos. Requiere completar tests y enforcement en T02/T04.
- SQLite es una propuesta del PLAN para el MVP; formalizar la decisión en T20.
- No se afirma integración con n8n o Streamlit, ni ejecución en la máquina del integrante.

## Pruebas desde GitHub

El archivo `.github/workflows/t02-tests.yml` configura una ejecución en GitHub Actions, con Python 3.13 instalado en el ejecutor remoto, y `unittest` integrado. Tras publicar los archivos en `main`, abrir la pestaña **Actions**, buscar **T02 - Pruebas de inventario** y revisar el resultado. También se puede usar **Run workflow** para volver a probarlo manualmente.

**Importante:** la ejecución local descrita arriba no equivale a una ejecución en GitHub Actions. Cuando se ejecute en GitHub, guardar el enlace de la ejecución o una captura y anotar resultado en esta evidencia. El flujo se crea como apoyo a T02, sin definir la versión global de Python del proyecto (decisión compartida T20).


## Primera ejecución verificada en GitHub Actions

- Tarea: T02
- Rama: main
- Workflow: T02 - Pruebas de inventario
- Trabajo: pruebas-t02
- Comando: python -m unittest discover -s tests/domain -p "test_t02_schema.py" -v
- Resultado: Ran 4 tests in 0.009s - OK
- Estado: exitoso
- Evidencia: (https://github.com/sillHD/Proyecto_PLN/actions/runs/46309202142/job/141491487495)

### Alcance de esta verificación

Se aprobaron cuatro pruebas del esquema inicial:
1. Rechazo de cantidades inválidas.
2. Rechazo de referencias incompatibles.
3. Representación inicial del lote L-025.
4. Representación del bloqueo parcial de cinco piezas.

T02 continúa en desarrollo. Quedan pendientes otras
restricciones de integridad, migraciones y pruebas.

## Segunda ejecución verificada en GitHub Actions

- Tarea: T02
- Pruebas ejecutadas: 9
- Resultado: Ran 9 tests in 0.010s - OK
- Estado: exitoso
- Evidencia: [https://github.com/sillHD/Proyecto_PLN/actions/runs/46314118552/job/141506947247]
- Pendiente: completar las invariantes restantes e integración.

## Tercera ejecución.
- Exitosa: https://github.com/sillHD/Proyecto_PLN/actions/runs/46316438772/job/141514283250


## Verificación acumulada T02, T03 y T04 — 62 pruebas

**Fecha:** 29 de noviembre de 2026
**Rama:** main
**Resultado:** exitoso

### Prueba ejecutada

Comando:

`python -m unittest discover -s tests/domain -p 'test_t0*.py' -v`

Resultado:

`Ran 62 tests in 0.812s — OK`

### Funcionalidades verificadas

- Esquema y restricciones de inventario.
- Migraciones versionadas y conservación de datos.
- Datos ficticios reproducibles.
- Consultas HTTP del inventario.
- Preparación y confirmación de bloqueos.
- Control de permisos, auditoría e idempotencia.

### Evidencia

[Ver ejecución de GitHub Actions](https://github.com/sillHD/Proyecto_PLN/actions/runs/46329490807/job/141555764135)

### Estado y limitaciones

Las 62 pruebas automáticas finalizaron correctamente.
Persisten avisos de conexiones SQLite sin cerrar.
La integración real con n8n y Streamlit sigue pendiente.
Esta verificación no equivale al cierre de T04 ni de T20.


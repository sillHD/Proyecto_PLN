# Bodega IA — interfaz Streamlit

Responsable: Daniela. Base revisada: `1f81ac0fc229da540fc5fb918983b1d309fbf614` (V0.9.1). Paquete documental V0.9.2; no modifica código de aplicación.

## Ejecución desde la raíz del repositorio

Python 3.11.18 fue utilizado en Codespaces. La versión común sigue pendiente de T20 (el CI del dominio usa 3.13). Dependencias directas en `app/requirements.txt`; no constituyen un lock transitivo.

```bash
python3.11 -m venv .venv
source .venv/bin/activate
python -m pip install -r app/requirements.txt
python -m pip check
APP_MODE=fixture python -m pytest tests/ui/ -v
APP_MODE=fixture python -m streamlit run app/app.py --server.address 0.0.0.0 --server.port 8501 --browser.gatherUsageStats false
```

Si ya existe `.venv`, activarlo sin recrearlo. En Codespaces abrir PORTS → 8501 → Open in Browser, puerto privado. Si falta Python 3.11, instalarlo con el mecanismo acordado; en el entorno probado se usó `uv python install 3.11` y `uv venv --python 3.11 --seed .venv`.

## Arquitectura

`app.py` coordina vistas; `state.py` conserva conversaciones en memoria de Streamlit; `client.py` centraliza solicitudes y transporte; `fixtures.py` y `quality_fixtures.py` proporcionan datos sintéticos; `views/` presenta resultados; `reports/` genera archivos del resultado congelado. No hay acceso directo a SQLite ni llamadas a IA en fixture.

Variables: `APP_MODE`, `N8N_CHAT_URL`, `N8N_CONFIRM_URL`, `N8N_TIMEOUT`. `.env.example` es plantilla, no se carga automáticamente. El modo integrated está bloqueado hasta T20; no se debe activar con credenciales improvisadas. Rutas objetivo: `/webhook/bodega/v1/chat` y `/webhook/bodega/v1/confirm`.

## Evidencia y límites

Ver [manual](../evidencias/daniela/MANUAL_EJECUCION.md), [matriz](../evidencias/daniela/MATRIZ_ACEPTACION.md) y fichas propuestas en `skills/`. El historial visual no es memoria del agente ni auditoría. El bloqueo de prueba se limita a la conversación. Los resultados analíticos son precomputados; no representan el backend ni DeepSeek. El CI nuevo está pendiente de su primera ejecución. No cerrar T06/T07/T13/T18/T20 sin integración.

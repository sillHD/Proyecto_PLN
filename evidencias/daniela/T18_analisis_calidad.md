# Evidencia T18 — análisis de calidad

Base publicada: 2be0dd5 (V0.8); presentación posterior: 1f81ac0. Archivos: `app/quality_fixtures.py`, `app/views/analytics.py`, `app/reports/quality_report.py`, `tests/ui/test_analytics.py`. Comando de batería completa: `APP_MODE=fixture python -m pytest tests/ui/ -v`. V0.8: 25/25 en 0,45 s, antes y después de sincronizar. V0.9.1: 32/33 antes de corrección; falta ejecución final.

| Escenario | Inspeccionadas | No conformes | Tasa |
|---|---:|---:|---:|
| S08 REF-BR-01 | 200 | 16 | 8 % |
| S09 L-025 | 4 | 1 | 25 % |
| S09 E-018 recepción | 10 | 2 | 20 % |
| Inspección previa E-018 | 0 | 0 | Sin datos |

S08: PR-01 4/100, PR-02 12/100; defectos registrados 9 fisuras, 4 rebabas, 2 corrosión, 1 dimensional. Serie: 6/100 y 10/100. PDF adjunto de dos páginas: analysis_id `analysis-2fb6b19f-4dd4-46ee-940e-d14e5847d853`, snapshot_id `fixture-S08`, periodo [2026-11-01, 2026-11-30), etapa bodega, comparación proveedor. Corte del dominio desconocido. La consulta L-999 mostró aviso sin resultado.

No inferir causalidad ni generalizar muestras pequeñas; no atribuir daño al transporte sin inspección previa. Conteo de defectos no equivale necesariamente a unidades no conformes. La narrativa es sintética, no DeepSeek. Los fixtures son precomputados, no validan deduplicación real ni T17. CA-15–18 parciales; pendiente productor, narrativa real y verificación de todos los gráficos exportados.

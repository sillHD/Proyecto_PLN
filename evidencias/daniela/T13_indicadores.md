# Evidencia T13 — indicadores y exportaciones

Base publicada: dd5e704 (V0.7); presentación posterior: 1f81ac0. Archivos: `app/views/dashboard.py`, `reports.py`, `app/reports/`, `tests/ui/test_reports.py`. Comando: `APP_MODE=fixture python -m pytest tests/ui/test_reports.py -v` (subconjunto de la ejecución completa registrada de 25/25 en V0.8; las seis pruebas pasaron).

| Indicador | Antes | Después previsto en fixture |
|---|---:|---:|
| Existencias | 40 | 40 |
| Conformidad (conformes/físicas) | 100 % | 87,5 % |
| Retención (retenidas/físicas) | 0 % | 12,5 % |
| Disponibilidad libre (libres/físicas) | 25 % | 25 % |
| Asignación utilizable (utilizables/30) | 100 % | 83,3 % |

Descargas PDF/Excel/CSV informadas por usuaria. PDF adjunto del 29/11/2026 20:40:22 Colombia muestra estado inicial, filtros, fórmulas, denominadores y advertencias. La fecha de generación no es fecha de corte del dominio. Excel/CSV conservan valores numéricos y faltantes según sus formatos. Los cuatro indicadores históricos o de ubicación carecen de datos suficientes: no deben tratarse como cero. Tasas de lote completo solo con ambos estados incluidos.

CA-11 parcial: falta validar agregados contra productor real, cobertura histórica y filtro/archivo en integración. El PDF incluye gráfico de calidad; las exportaciones tabulares no son una segunda fuente de verdad. No sumar unidades incompatibles.

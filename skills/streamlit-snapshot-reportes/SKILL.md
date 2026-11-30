---
name: streamlit-snapshot-reportes
description: Presentar métricas, gráficos y exportaciones coherentes a partir de un único resultado analítico congelado.
---
# Ficha reutilizable: visualización y exportación

**Entrada:** resultado validado del productor con métricas, denominadores, unidades, grupos, series, filtros, fecha de corte, advertencias y analysis_id/snapshot_id cuando aplique. **Salida:** vista y archivos coherentes sin consultar nuevamente al exportar.

1. Congelar el resultado tras consulta explícita; distinguir filtros editados del resultado aplicado.
2. Traducir etiquetas y formatear tasas 0..1 como porcentajes sin alterar datos originales. Mostrar «Sin datos» si null; no graficar null como cero.
3. Mostrar tamaño de grupo y denominador; no mezclar unidades, etapas ni inferir causas. Exponer cobertura, faltantes y límites.
4. Usar los mismos datos para tablas, gráficos y PDF/CSV/Excel. Incluir filtros, identificadores, fecha y alcance. Sanitizar textos que puedan interpretarse como fórmulas en hojas de cálculo.
5. Verificar valores antes/después de filtros, denominador cero, resultados vacíos y consistencia entre formatos. No invocar IA para aritmética o generación de archivos.

**Ejemplo:** S08, 16/200 = 8 %, grupos 4/100 y 12/100. No atribuir causalidad. Pruebas: test_reports.py, test_analytics.py y test_presentation.py. Los fixtures no reemplazan el productor T17.

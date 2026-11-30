# Decisiones Técnicas Tomadas (Partes 1 a 6)

1. **Cargas CSV:** `ventas_1.csv` tuvo un error en la fila 7 (`cantidad = 'dos'`), se omitió y se corrigió en `ventas_2.csv`. Se usa `MERGE` por `id_venta` para evitar duplicados.
2. **Pedidos JSON:** Se usa `LATERAL FLATTEN` para expandir ítems, `TRY_CAST` para cantidades en texto (pedido 102), `COALESCE` con `RAW.CLIENTES` para ciudades vacías (pedido 103) y cuarentena en `STAGING.PEDIDOS_SIN_ITEMS` para pedidos vacíos (pedido 104).
3. **Automatización:** `TASK_PEDIDOS_DETALLE` actualiza cantidades corregidas (como el pedido 102 en `pedidos_3.json`) sin duplicar ni sumar.
4. **Rendimiento:** `ANALYTICS.VENTAS_HISTORICO` (5 millones de filas) usa `CLUSTER BY (fecha)` para escanear menos micro-particiones sin subir el tamaño del warehouse.
5. **Seguridad:** `R_ANALISIS` solo tiene acceso de lectura a `STAGING` (filtrado a Bogotá y con correo enmascarado) y `ANALYTICS`. `R_GERENCIA` solo lee `ANALYTICS`.
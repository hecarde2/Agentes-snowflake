# Glosario Técnico — Café Andino

- **Capa RAW:** Tablas con datos crudos tal como llegan de los archivos (`RAW.VENTAS`, `RAW.CLIENTES`, `RAW.PEDIDOS`).
- **Capa STAGING:** Tablas limpias y normalizadas (`STAGING.CLIENTES`, `STAGING.PEDIDOS_DETALLE`, `STAGING.PEDIDOS_SIN_ITEMS`).
- **Capa ANALYTICS:** Tablas listas para reportes gerenciales (`ANALYTICS.RESUMEN_DIARIO`, `ANALYTICS.VENTAS_HISTORICO`).
- **Warehouses:** `WH_CARGA` (para procesos ETL) y `WH_CONSULTA` (para analistas y gerencia).
- **Stream y Task:** `STR_PEDIDOS` detecta filas nuevas y `TASK_PEDIDOS_DETALLE` las procesa cada 5 minutos.
- **Masking Policy (`MASK_CORREO_CLIENTES`):** Oculta el correo como `*****@dominio` para `R_ANALISIS`.
- **Row Access Policy (`RAP_CIUDAD_BOGOTA`):** Filtra para que `R_ANALISIS` solo vea registros de Bogotá.
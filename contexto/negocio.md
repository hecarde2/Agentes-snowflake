# Contexto de Negocio — Café Andino

## Descripción general
**Café Andino** es una cadena colombiana de cafeterías que opera **tres tiendas físicas** y **una tienda online**.

## Canales y ubicaciones
- **Tiendas físicas:** Bogotá, Medellín y Cali (reportan ventas diarias en `ventas_1.csv`, `ventas_2.csv`, `ventas_3.csv`).
- **Tienda online:** Envía pedidos en JSON (`pedidos_1.json`, `pedidos_2.json`, `pedidos_3.json`).
- **Área comercial:** Mantiene el maestro de clientes en `clientes.csv` (`id_cliente`, `nombre`, `correo`, `ciudad`, `nivel`).

## Catálogo de productos y precios
| Producto | Precio unitario (COP) |
| :--- | :---: |
| Café americano | $6.500 |
| Croissant | $8.000 |
| Capuchino | $9.000 |

## Reglas de la gerencia
1. Datos organizados en capas `RAW`, `STAGING` y `ANALYTICS` sin duplicados.
2. Resumen diario (`ANALYTICS.RESUMEN_DIARIO`) actualizado de forma incremental.
3. Warehouses en tamaño `XSMALL` (`WH_CARGA` y `WH_CONSULTA`) con auto-suspensión de 60 segundos.
4. Control de acceso por roles (`R_INGENIERIA`, `R_ANALISIS`, `R_GERENCIA`), correos enmascarados y filtro de ciudad para analistas.
5. Ningún agente ejecuta cambios sin aprobación humana.
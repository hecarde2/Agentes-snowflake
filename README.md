# Café Andino — Asistentes de datos

Aplicación en español con tres agentes especializados en datos y Snowflake. La interfaz está construida con Streamlit y el backend usa Gemini; Snowflake es una conexión opcional para consultas en vivo. Las consultas a Snowflake son de solo lectura y los cambios siempre se presentan como propuestas para aprobación humana.

## Qué puede hacer cada agente

| Agente | Úsalo para | Ejemplos |
| --- | --- | --- |
| **Coordinador** | Solo problemas que requieren coordinar SQL/rendimiento con calidad/seguridad. Integra los análisis y prioriza un plan. | Una consulta lenta junto con una duda sobre acceso por ciudad. |
| **Ingeniería SQL y Rendimiento** | Consultas, esquemas, rendimiento, diseño técnico de cargas y automatización, con criterios de calidad ya definidos. No audita datos ni seguridad. | Proponer cómo reducir el escaneo de una consulta o diseñar una carga idempotente. |
| **Auditoría de Calidad y Seguridad** | Calidad e integridad de datos, privacidad, roles, mínimo privilegio, enmascaramiento y filtros de acceso. No optimiza SQL ni diseña cargas. | Revisar un dato inválido o analizar si un rol tiene más acceso del necesario. |

La aplicación incluye una guía de capacidades, límites y ejemplos para los tres agentes. El Coordinador solo responde solicitudes mixtas; si la pregunta corresponde solo a Ingeniería o solo a Auditoría, debe indicarlo y pedirte cambiar al perfil adecuado sin responder la consulta. Los mensajes anteriores de la conversación se comparten con el agente seleccionado para mantener el contexto.

Puedes cambiar el perfil desde las tarjetas de la página o desde **Cambiar perfil** dentro del chat, incluso con el panel abierto.

## Requisitos

- Python 3.10 o posterior.
- Una clave de Gemini para conversar.
- Credenciales de Snowflake solo si se necesitan consultas en vivo.

## Instalación y configuración

1. Crea y activa un entorno virtual:

   ```bash
   python -m venv .venv
   source .venv/bin/activate
   ```

   En Windows PowerShell:

   ```powershell
   py -m venv .venv
   .venv\Scripts\Activate.ps1
   ```

2. Instala las dependencias:

   ```bash
   python -m pip install -r requirements.txt
   ```

3. Si todavía no tienes `.env`, crea uno desde `.env.example` y completa al menos `GEMINI_API_KEY`. El comando no sobrescribe un archivo existente. Conserva `.env` en tu máquina: está excluido de Git.

   ```bash
   if [ ! -f .env ]; then cp .env.example .env; fi
   ```

   En Windows PowerShell:

   ```powershell
   if (-not (Test-Path .env)) { Copy-Item .env.example .env }
   ```

4. Para habilitar consultas en vivo, completa también la cuenta, el usuario y la contraseña de Snowflake. Usa un rol de mínimo privilegio que tenga acceso de lectura a los objetos necesarios; el ejemplo usa `R_ANALISIS`. Confirma en tu entorno que ese rol y sus grants existen.

   Variables disponibles:

   | Variable | Uso | Valor de ejemplo |
   | --- | --- | --- |
   | `GEMINI_API_KEY` | Clave de Gemini; requerida para conversar. | — |
   | `GEMINI_MODEL` | Modelo principal configurable. | `gemini-3.5-flash-lite` |
   | `GEMINI_FALLBACK_MODELS` | Modelos alternativos separados por comas. | `gemini-3.6-flash,gemini-3.8-flash` |
   | `GEMINI_MAX_RETRIES` | Reintentos para errores temporales. | `3` |
   | `GEMINI_TEMPERATURE` | Temperatura de generación. | `0.2` |
   | `SNOWFLAKE_ACCOUNT` | Identificador de la cuenta. | — |
   | `SNOWFLAKE_USER` / `SNOWFLAKE_PASSWORD` | Usuario y contraseña. | — |
   | `SNOWFLAKE_WAREHOUSE` | Warehouse de lectura. | `WH_CONSULTA` |
   | `SNOWFLAKE_DATABASE` | Base de datos por defecto. | `CAFE_ANDINO` |
   | `SNOWFLAKE_ROLE` | Rol de mínimo privilegio. | `R_ANALISIS` |

   No compartas claves ni contraseñas en el chat, el README o el repositorio. Si se expuso una credencial por error, rótala en el proveedor correspondiente.

## Ejecutar la aplicación

Desde la raíz del proyecto:

```bash
streamlit run frontend/app_ui.py
```

La interfaz muestra el estado de conexión solo después de pulsar **Comprobar conexiones**. La prueba consulta los metadatos del modelo Gemini (no consume cuota de generación) y ejecuta `SELECT 1` en Snowflake cuando sus credenciales están configuradas. Ambas verificaciones tienen un tiempo límite para que una conexión caída no deje la pantalla cargando indefinidamente. No se conecta automáticamente al abrir la página. El chat requiere Gemini; sin Snowflake, los agentes pueden responder con el contexto local, pero no verificar datos en vivo.

### Cuota de Gemini

Si el chat devuelve `429 RESOURCE_EXHAUSTED`, Google agotó una cuota del proyecto o modelo. La aplicación detiene los reintentos y no cambia de modelo automáticamente: los límites varían, y probar alternativas puede consumir otras cuotas sin garantía de disponibilidad. Espera al restablecimiento indicado por Google o revisa los límites, el plan y la facturación en [AI Studio](https://ai.google.dev/gemini-api/docs/rate-limits).

El modelo predeterminado es `gemini-3.5-flash-lite`, orientado a tareas de alto volumen. Los límites reales varían por proyecto, modelo y nivel de uso; comprueba el panel de límites antes de elegir otro. Google restringe `gemini-2.5-flash-lite` a proyectos que ya lo usaban activamente y recomienda modelos más recientes para proyectos nuevos.

## Seguridad y alcance

- La herramienta de Snowflake solo admite consultas de lectura (`SELECT`, `WITH`, `SHOW`, `DESCRIBE`, `DESC` y `EXPLAIN`); bloquea sentencias múltiples y operaciones de escritura, definición, permisos y administración.
- El rol de Snowflake configurado es una segunda barrera de seguridad. No uses `SYSADMIN` ni credenciales con permisos de escritura para el chat.
- Los agentes no aplican cambios en Snowflake ni editan archivos. Las propuestas de cambios requieren revisión y aprobación humana.
- El chat no implementa autenticación de usuarios. No publiques la aplicación en una red compartida o Internet sin incorporar autenticación y controles de acceso adecuados.
- Los resultados de consultas pueden incluir datos de Snowflake. Limita el rol, las columnas consultables y la información compartida según las políticas de tu organización.

## Pruebas

Ejecuta las pruebas unitarias desde la raíz:

```bash
python -m unittest discover -s tests -v
```

Las pruebas no necesitan conectarse a Gemini ni a Snowflake.

## Estructura del proyecto

```text
backend/app.py                     Integración con Gemini, agentes y consulta de solo lectura
frontend/app_ui.py                 Interfaz Streamlit, chat, guía y diagnóstico de conexiones
instrucciones/reglas_globales.md   Reglas compartidas de seguridad y respuesta
instrucciones/agente_*.md          Instrucciones específicas de cada agente
contexto/                          Contexto de negocio, decisiones y glosario
.env.example                       Plantilla de configuración sin credenciales reales
```

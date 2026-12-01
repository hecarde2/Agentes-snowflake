"""
Backend de los 3 agentes de IA de **Café Andino**.

Conecta un modelo de Gemini con Snowflake en **modo SOLO LECTURA** y con las
instrucciones reforzadas de cada agente (carpeta `instrucciones/`) y el
contexto del proyecto (carpeta `contexto/`).

Punto de entrada para el frontend:
    responder_pregunta(agente_elegido, pregunta, historial=None) -> dict

Garantías de seguridad (no se pueden desactivar por prompt):
  * La única herramienta es `consultar_snowflake`, SOLO LECTURA.
  * Se permiten únicamente SELECT / WITH / SHOW / DESCRIBE / DESC / EXPLAIN.
  * Se bloquean DML/DDL/DCL (INSERT, UPDATE, DELETE, MERGE, CREATE, ALTER,
    DROP, TRUNCATE, GRANT, REVOKE, ...), stage ops (COPY/PUT/GET...) y
    múltiples sentencias separadas por ';'.
  * Ningún agente ejecuta cambios: propone SQL pendiente de aprobación humana.
"""

from __future__ import annotations

import os
import re
import time
import warnings
from pathlib import Path

import snowflake.connector
from dotenv import load_dotenv
from google import genai
from google.genai import errors as genai_errors
from google.genai import types

# La SDK avisa (por stderr) que preferimos usar la API de Chat para "automatic
# function calling"; funciona igual, silenciamos el ruido para una UI limpia.
warnings.filterwarnings(
    "ignore", message="Direct use of automatic function calling.*"
)

# ---------------------------------------------------------------------------
# 1. Ubicar carpetas y cargar el archivo .env de la raíz
# ---------------------------------------------------------------------------
CARPETA_RAIZ = Path(__file__).resolve().parent.parent
CARPETA_CONTEXTO = CARPETA_RAIZ / "contexto"
CARPETA_INSTRUCCIONES = CARPETA_RAIZ / "instrucciones"
load_dotenv(CARPETA_RAIZ / ".env")

# ---------------------------------------------------------------------------
# 2. Modelo de Gemini configurable, con reintentos y alternativas vigentes.
# ---------------------------------------------------------------------------
MODELO = (os.environ.get("GEMINI_MODEL") or "gemini-3.5-flash-lite").strip()

MODELOS_FALLBACK = [
    m.strip()
    for m in (
        os.environ.get("GEMINI_FALLBACK_MODELS")
        or "gemini-3.6-flash,gemini-3.8-flash,gemini-3.1-flash-lite"
    ).split(",")
    if m.strip()
]

try:
    MAX_REINTENTOS = max(1, int(os.environ.get("GEMINI_MAX_RETRIES", "3")))
except ValueError:
    MAX_REINTENTOS = 3

TEMPERATURA = float(os.environ.get("GEMINI_TEMPERATURE", "0.2"))
GEMINI_TIMEOUT_DIAGNOSTICO_MS = 5_000
SNOWFLAKE_TIMEOUT_DIAGNOSTICO_SEGUNDOS = 5
SNOWFLAKE_TIMEOUT_CONSULTA_SEGUNDOS = 20

# ---------------------------------------------------------------------------
# 3. Los 3 agentes: claves + metadata para la guía del frontend
# ---------------------------------------------------------------------------
AGENTES = {
    "coordinador": "agente_coordinador.md",
    "ingenieria": "agente_ingenieria.md",
    "auditoria": "agente_auditoria.md",
}

AGENTES_INFO = {
    "coordinador": {
        "id": "coordinador",
        "nombre": "Agente Coordinador",
        "sigla": "CO",
        "titulo": "Líder técnico que orquesta a todo el equipo",
        "descripcion": (
            "Recibe preguntas complejas o mixtas, pide análisis al Agente de "
            "Ingeniería SQL y al Agente de Auditoría, y entrega un plan único "
            "y ordenado sin contradicciones, marcando qué requiere aprobación humana."
        ),
        "capacidades": [
            "Divide un problema mixto (rendimiento + calidad + seguridad) en subtareas.",
            "Consulta internamente al Agente de Ingeniería SQL y al Agente de Auditoría.",
            "Consolida ambos diagnósticos en un solo plan sin contradicciones.",
            "Prioriza acciones y señala cuáles necesitan aprobación humana.",
            "Puede consultar Snowflake en vivo (solo lectura) para respaldar el diagnóstico.",
        ],
        "limites": [
            "No ejecuta cambios en Snowflake ni en archivos.",
            "No inventa datos; lo que no puede verificar lo marca como pendiente.",
            "No autoriza saltarse la aprobación humana.",
            "Solo coordina temas de Café Andino, datos y Snowflake; no es un asistente general.",
            "No responde tareas de una sola especialidad; para ellas pide cambiar al perfil correspondiente.",
        ],
        "ejemplos": [
            "Una consulta del gerente va lenta y además un analista ve datos de otra ciudad.",
            "Tenemos errores de calidad en la carga y además la tabla está lenta, ¿por dónde empiezo?",
            "Dame un plan paso a paso para corregir la carga de pedidos sin romper la seguridad.",
        ],
        "cuando_usarlo": "Cuando la solicitud requiere coordinar Ingeniería y Auditoría; para una sola especialidad, selecciona su perfil.",
    },
    "ingenieria": {
        "id": "ingenieria",
        "nombre": "Agente Ingeniería SQL y Rendimiento",
        "sigla": "IN",
        "titulo": "Especialista en SQL, cargas y rendimiento en Snowflake",
        "descripcion": (
            "Escribe SQL limpio, propone cargas idempotentes, automatización "
            "(Stream/Task/Dynamic Table) y optimiza rendimiento (CLUSTER BY, "
            "micro-particiones, caché, warehouses XSMALL), siempre como propuesta."
        ),
        "capacidades": [
            "Escribir SELECT limpios y correctos; explicar qué hace una consulta.",
            "Consultar Snowflake EN VIVO (solo lectura): contar filas, ver esquema con SHOW/DESCRIBE, inspeccionar datos.",
            "Diagnosticar consultas lentas: filtros por fecha, pruning, CLUSTER BY, caché, tamaño de warehouse.",
            "Proponer cargas idempotentes: MERGE por clave, COPY INTO, staging, sin duplicados.",
            "Proponer automatización: Stream (STR_PEDIDOS), Task (TASK_PEDIDOS_DETALLE), Dynamic Table.",
            "Mantener WH_CARGA y WH_CONSULTA en XSMALL con auto-suspensión de 60 s.",
            "Proponer transformaciones y validaciones técnicas de carga cuando los criterios de calidad ya estén definidos.",
        ],
        "limites": [
            "NO ejecuta cambios: entrega SQL propuesto pendiente de aprobación humana.",
            "NO inventa nombres de tabla/columna; verifica con SHOW/DESCRIBE o lo dice.",
            "NO diagnostica calidad de archivos o registros ni seguridad; esos análisis corresponden a Auditoría.",
            "NO modifica permisos ni seguridad.",
            "Su herramienta solo hace SELECT/SHOW/DESCRIBE; no puede escribir.",
        ],
        "ejemplos": [
            "¿Cuántas filas hay hoy en RAW.VENTAS y en STAGING.PEDIDOS_DETALLE?",
            "Esta consulta va lenta, ¿cómo la optimizo sin subir el warehouse?",
            "Propón un MERGE idempotente para cargar ventas sin duplicar.",
        ],
        "cuando_usarlo": "Cuando la duda es técnica: SQL, rendimiento, cargas o automatización.",
    },
    "auditoria": {
        "id": "auditoria",
        "nombre": "Agente Auditoría (Calidad y Seguridad)",
        "sigla": "AU",
        "titulo": "Especialista en calidad de datos y seguridad",
        "descripcion": (
            "Revisa que los datos lleguen limpios y que nadie vea información "
            "que no le corresponde; nunca autoriza saltarse una revisión humana."
        ),
        "capacidades": [
            "Detectar errores de tipo (texto en columnas numéricas como cantidad = 'dos').",
            "Detectar campos vacíos/nulos, fechas mal formateadas, duplicados en CSV/JSON.",
            "Revisar capas RAW/STAGING y cuarentena (STAGING.PEDIDOS_SIN_ITEMS).",
            "Validar roles (R_INGENIERIA, R_ANALISIS, R_GERENCIA) y mínimo privilegio.",
            "Revisar enmascaramiento (MASK_CORREO_CLIENTES) y filtro de ciudad (RAP_CIUDAD_BOGOTA).",
            "Consultar Snowflake en vivo (solo lectura) para verificar datos y políticas.",
            "Proponer (sin aplicar) correcciones y cambios de seguridad para aprobación humana.",
        ],
        "limites": [
            "JAMÁS autoriza saltarse la revisión humana para crear roles o cambiar políticas.",
            "NO ejecuta cambios en datos, roles, máscaras ni políticas.",
            "NO recomienda aflojar seguridad aunque el usuario insista o sea 'urgente'.",
            "NO optimiza consultas ni diseña cargas o automatizaciones; eso corresponde a Ingeniería.",
            "No inventa hallazgos; marca lo que no puede verificar.",
        ],
        "ejemplos": [
            "Al validar ventas_1.csv salió error en fila 7: cantidad = dos. ¿Qué ocurrió y cómo corregirlo?",
            "Un analista de Medellín está viendo clientes de Bogotá, ¿es un problema de seguridad?",
            "Revisa si R_ANALISIS tiene acceso de más o si falta enmascaramiento de correo.",
        ],
        "cuando_usarlo": "Cuando la duda es calidad de datos, permisos, seguridad o cumplimiento.",
    },
}

# ---------------------------------------------------------------------------
# 4. HERRAMIENTA DE SNOWFLAKE (SOLO LECTURA) — ENDURECIDA
# ---------------------------------------------------------------------------
PREFIJOS_PERMITIDOS = ("SELECT", "WITH", "SHOW", "DESCRIBE", "DESC", "EXPLAIN")

PALABRAS_PROHIBIDAS = (
    # DML
    "INSERT", "UPDATE", "DELETE", "MERGE", "UPSERT",
    # DDL
    "CREATE", "ALTER", "DROP", "TRUNCATE", "RENAME", "SWAP", "CLONE",
    "COMMENT", "UNDROP", "RESTORE", "ADD",
    # DCL / permisos
    "GRANT", "REVOKE",
    # transacciones
    "BEGIN", "START", "COMMIT", "ROLLBACK", "ABORT",
    # stage / carga / descarga de archivos
    "COPY", "PUT", "REMOVE", "UNLOAD", "EXPORT", "IMPORT",
    # procedimientos / scripting
    "CALL", "EXEC", "EXECUTE",
    # sesión / configuración
    "SET", "UNSET", "USE", "SUSPEND", "RESUME",
)

VARIABLES_SNOWFLAKE_REQUERIDAS = ("SNOWFLAKE_ACCOUNT", "SNOWFLAKE_USER", "SNOWFLAKE_PASSWORD")
ROLES_SNOWFLAKE_PRIVILEGIADOS = {"ACCOUNTADMIN", "ORGADMIN", "SECURITYADMIN", "SYSADMIN"}


def _es_placeholder(valor: str | None) -> bool:
    texto = (valor or "").strip().lower()
    return (
        not texto
        or texto.startswith(("tu_", "your_", "placeholder"))
        or "pega_aqui" in texto
    )


def _snowflake_configurado() -> bool:
    return all(
        not _es_placeholder(os.environ.get(var))
        for var in VARIABLES_SNOWFLAKE_REQUERIDAS
    )


def _detalle_error(error: Exception) -> str:
    detalle = str(error)
    for variable in ("GEMINI_API_KEY", "SNOWFLAKE_PASSWORD"):
        secreto = os.environ.get(variable) or ""
        if secreto:
            detalle = detalle.replace(secreto, "[REDACTADO]")
    return detalle


def _consultar_snowflake(sql: str, *, timeout_segundos: int) -> str:
    """
    Ejecuta una consulta SQL de SOLO LECTURA (SELECT, WITH, SHOW, DESCRIBE, DESC o EXPLAIN)
    en Snowflake y devuelve hasta 30 filas. No permite modificar datos, esquema ni permisos.
    """
    consulta_limpia = (sql or "").strip()
    if not consulta_limpia:
        return "ACCESO BLOQUEADO: la consulta está vacía. Envía una sentencia SELECT/SHOW/DESCRIBE de solo lectura."

    # Permitir (y limpiar) UN único punto y coma final, no sentencias múltiples.
    cuerpo = consulta_limpia[:-1].rstrip() if consulta_limpia.endswith(";") else consulta_limpia

    coincidencia = re.match(r"^\s*([A-Za-z_]+)", cuerpo)
    primera_palabra = coincidencia.group(1).upper() if coincidencia else ""
    consulta_mayus = cuerpo.upper()

    if primera_palabra not in PREFIJOS_PERMITIDOS:
        return (
            "ACCESO BLOQUEADO: Solo se permiten consultas de SOLO LECTURA que empiecen por "
            f"{', '.join(PREFIJOS_PERMITIDOS)}. Recibido: '{primera_palabra or '(vacío)'}'. "
            "Entrega cualquier cambio como propuesta pendiente de aprobación humana."
        )

    if ";" in cuerpo:
        return (
            "ACCESO BLOQUEADO: no se permiten múltiples sentencias separadas por ';'. "
            "Envía una sola consulta de solo lectura."
        )

    rol = (os.environ.get("SNOWFLAKE_ROLE") or "R_ANALISIS").strip()
    if rol.upper() in ROLES_SNOWFLAKE_PRIVILEGIADOS:
        return (
            "ACCESO BLOQUEADO: configura un rol de solo lectura y mínimo privilegio "
            "(por ejemplo, R_ANALISIS) en SNOWFLAKE_ROLE. No uses roles administrativos."
        )

    for palabra in PALABRAS_PROHIBIDAS:
        if re.search(rf"\b{palabra}\b", consulta_mayus):
            return (
                f"ACCESO BLOQUEADO: Se detectó '{palabra}'. No puedes modificar datos, esquema ni permisos. "
                "Entrégalo como propuesta para aprobación humana."
            )

    if not _snowflake_configurado():
        return (
            "SNOWFLAKE NO CONFIGURADO: faltan SNOWFLAKE_ACCOUNT / SNOWFLAKE_USER / SNOWFLAKE_PASSWORD en .env. "
            "No se pudo conectar."
        )

    conexion = None
    try:
        conexion = snowflake.connector.connect(
            account=(os.environ.get("SNOWFLAKE_ACCOUNT") or "").strip(),
            user=(os.environ.get("SNOWFLAKE_USER") or "").strip(),
            password=os.environ.get("SNOWFLAKE_PASSWORD") or "",
            warehouse=(os.environ.get("SNOWFLAKE_WAREHOUSE") or "WH_CONSULTA").strip(),
            database=(os.environ.get("SNOWFLAKE_DATABASE") or "CAFE_ANDINO").strip(),
            role=rol,
            session_parameters={
                "STATEMENT_TIMEOUT_IN_SECONDS": timeout_segundos,
            },
            login_timeout=SNOWFLAKE_TIMEOUT_DIAGNOSTICO_SEGUNDOS,
            network_timeout=timeout_segundos,
            socket_timeout=timeout_segundos,
            enable_server_session_keep_alive_auto_detection=False,
        )

        cursor = conexion.cursor()
        try:
            cursor.execute(cuerpo)
            columnas = [col[0] for col in cursor.description] if cursor.description else []
            filas = cursor.fetchmany(30)
        finally:
            cursor.close()

        if not filas:
            return "La consulta se ejecutó en Snowflake, pero devolvió 0 filas."

        resultado = [f"Columnas: {', '.join(columnas)}", "Filas encontradas:"]
        for fila in filas:
            fila_str = [str(v) if v is not None else "NULL" for v in fila]
            resultado.append(" | ".join(fila_str))

        return "\n".join(resultado)

    except Exception as error:  # noqa: BLE001 - se devuelve al agente como texto
        return f"Error al consultar Snowflake: {_detalle_error(error)}"

    finally:
        if conexion is not None:
            try:
                conexion.close()
            except Exception:  # noqa: BLE001
                pass


def consultar_snowflake(sql: str) -> str:
    """Herramienta para el agente: una consulta de lectura con límite de tiempo."""
    return _consultar_snowflake(
        sql,
        timeout_segundos=SNOWFLAKE_TIMEOUT_CONSULTA_SEGUNDOS,
    )


# ---------------------------------------------------------------------------
# 5. LECTURA DE CONTEXTO E INSTRUCCIONES
# ---------------------------------------------------------------------------
def leer_archivo(ruta: Path) -> str:
    try:
        with open(ruta, mode="r", encoding="utf-8") as archivo:
            return archivo.read()
    except FileNotFoundError as error:
        raise ValueError(f"No se encontró el archivo requerido: {ruta}") from error


def cargar_contexto_base() -> str:
    reglas = leer_archivo(CARPETA_INSTRUCCIONES / "reglas_globales.md")
    negocio = leer_archivo(CARPETA_CONTEXTO / "negocio.md")
    glosario = leer_archivo(CARPETA_CONTEXTO / "glosario.md")
    decisiones = leer_archivo(CARPETA_CONTEXTO / "decisiones.md")

    return (
        f"{reglas}\n\n"
        f"--- CONTEXTO DE NEGOCIO ---\n{negocio}\n\n"
        f"--- GLOSARIO TÉCNICO ---\n{glosario}\n\n"
        f"--- DECISIONES DEL PROYECTO ---\n{decisiones}"
    )


# ---------------------------------------------------------------------------
# 6. CONSULTA A GEMINI: historial + reintentos + fallback de modelo
# ---------------------------------------------------------------------------
def _clave_gemini() -> str:
    api_key = (os.environ.get("GEMINI_API_KEY") or "").strip()
    if _es_placeholder(api_key):
        raise ValueError(
            "Falta configurar tu GEMINI_API_KEY en el archivo .env "
            "(consíguela en https://aistudio.google.com/apikey)."
        )
    return api_key


def _construir_contenidos(historial, pregunta: str) -> list[types.Content]:
    """Convierte el historial del chat + la pregunta nueva al formato de Gemini."""
    turnos: list[tuple[str, str]] = []

    for mensaje in historial or []:
        if not isinstance(mensaje, dict):
            continue
        texto = (mensaje.get("texto") or "").strip()
        if not texto:
            continue
        rol_original = mensaje.get("rol")
        if rol_original == "user":
            rol = "user"
        elif rol_original in {"assistant", "model"}:
            rol = "model"
        else:
            continue

        if turnos and turnos[-1][0] == rol:
            turnos[-1] = (rol, f"{turnos[-1][1]}\n\n{texto}")
        else:
            turnos.append((rol, texto))

    # Gemini espera que la conversación no empiece con un turno del modelo.
    while turnos and turnos[0][0] != "user":
        turnos.pop(0)

    turnos = turnos[-12:]
    if turnos and turnos[0][0] != "user":
        turnos.pop(0)

    pregunta = pregunta.strip()
    if turnos and turnos[-1][0] == "user":
        turnos[-1] = ("user", f"{turnos[-1][1]}\n\n{pregunta}")
    else:
        turnos.append(("user", pregunta))

    return [
        types.Content(role=rol, parts=[types.Part(text=texto)])
        for rol, texto in turnos
    ]


def _es_reintentable(error: Exception) -> bool:
    if _es_cuota_agotada(error):
        return False
    if isinstance(error, genai_errors.ServerError):
        return True  # 5xx temporal (p. ej. 503 "high demand")
    if isinstance(error, genai_errors.ClientError):
        return getattr(error, "code", None) in (429, 500, 502, 503, 504)
    return False


def _modelo_no_disponible(error: Exception) -> bool:
    # 404 NOT_FOUND = modelo retirado o no disponible para esta clave.
    return isinstance(error, genai_errors.ClientError) and getattr(error, "code", None) == 404


def _es_cuota_agotada(error: Exception) -> bool:
    if not isinstance(error, genai_errors.ClientError) or getattr(error, "code", None) != 429:
        return False
    detalle = str(error).upper()
    return any(
        marca in detalle
        for marca in (
            "RESOURCE_EXHAUSTED",
            "QUOTA EXCEEDED",
            "GENERATEREQUESTSPERDAY",
            "FREE_TIER_REQUESTS",
        )
    )


def _mensaje_cuota_agotada() -> str:
    return (
        "Gemini agotó la cuota disponible para este proyecto o modelo "
        "(429 RESOURCE_EXHAUSTED). La aplicación detuvo los reintentos y no "
        "cambiará de modelo automáticamente. Espera el restablecimiento de la "
        "cuota o revisa los límites, el plan y la facturación de Google AI Studio: "
        "https://ai.google.dev/gemini-api/docs/rate-limits"
    )


def _generar(cliente, *, contenidos, instruccion_sistema: str):
    """Llama a Gemini con reintentos y, si un modelo no responde, prueba alternativas."""
    modelos = [MODELO] + [m for m in MODELOS_FALLBACK if m != MODELO]
    ultimo_error: Exception | None = None

    for modelo in modelos:
        for intento in range(1, MAX_REINTENTOS + 1):
            try:
                return cliente.models.generate_content(
                    model=modelo,
                    contents=contenidos,
                    config=types.GenerateContentConfig(
                        system_instruction=instruccion_sistema,
                        tools=[consultar_snowflake],
                        temperature=TEMPERATURA,
                    ),
                )
            except Exception as error:  # noqa: BLE001
                ultimo_error = error
                if _es_cuota_agotada(error):
                    raise RuntimeError(_mensaje_cuota_agotada()) from error
                if _modelo_no_disponible(error):
                    break  # probar el siguiente modelo
                if _es_reintentable(error):
                    if intento < MAX_REINTENTOS:
                        time.sleep(min(2 ** (intento - 1), 8))
                        continue
                    break
                raise RuntimeError(
                    "Gemini rechazó la solicitud. Revisa la clave, el modelo y la "
                    f"configuración. Detalle técnico: {_detalle_error(error)}"
                ) from error

    detalle = _detalle_error(ultimo_error) if ultimo_error else "error desconocido"
    raise RuntimeError(
        "No se pudo obtener respuesta de Gemini tras reintentar y probar modelos alternativos. "
        f"Detalle técnico: {detalle}"
    ) from ultimo_error


def _consultar_agente(cliente, nombre_agente: str, pregunta: str, historial=None) -> str:
    if nombre_agente not in AGENTES:
        raise ValueError(f"Agente desconocido: '{nombre_agente}'. Opciones: {', '.join(AGENTES)}.")

    rol_especifico = leer_archivo(CARPETA_INSTRUCCIONES / AGENTES[nombre_agente])
    instruccion_sistema = f"{cargar_contexto_base()}\n\n--- TU ROL ESPECÍFICO ---\n{rol_especifico}"

    respuesta = _generar(
        cliente,
        contenidos=_construir_contenidos(historial, pregunta),
        instruccion_sistema=instruccion_sistema,
    )

    texto = (respuesta.text or "").strip()
    if not texto:
        raise RuntimeError(
            f"El agente '{nombre_agente}' no devolvió texto. "
            "Puede ser un bloqueo de seguridad o una respuesta vacía del modelo; inténtalo de nuevo."
        )
    return texto


# Secciones para solicitudes mixtas (deben coincidir con instrucciones/agente_coordinador.md)
SECCIONES_COORDINADOR = (
    "1. Diagnóstico",
    "2. Impacto",
    "3. Plan de acción",
    "4. Acciones que requieren aprobación humana",
)


def _es_solicitud_mixta_explicita(pregunta: str) -> bool:
    return bool(re.search(r"\bmixt[oa]s?\b", pregunta, flags=re.IGNORECASE))


def _construir_plan_mixto(opinion_ingenieria: str, opinion_auditoria: str) -> str:
    return (
        "## 1. Diagnóstico\n"
        "La solicitud combina un frente técnico con uno de calidad o seguridad. "
        "Los análisis disponibles son:\n"
        f"- Ingeniería SQL y Rendimiento: {opinion_ingenieria}\n"
        f"- Auditoría (Calidad y Seguridad): {opinion_auditoria}\n\n"
        "## 2. Impacto\n"
        "El trabajo debe atender tanto el comportamiento técnico como los controles "
        "de calidad o seguridad; validar ambos frentes evita que una solución técnica "
        "deje sin resolver los riesgos de datos o acceso.\n\n"
        "## 3. Plan de acción\n"
        "1. **Ingeniería SQL y Rendimiento:** ejecutar el análisis técnico descrito "
        "arriba y documentar sus hallazgos y validaciones.\n"
        "2. **Auditoría (Calidad y Seguridad):** ejecutar el análisis de calidad y "
        "seguridad descrito arriba y documentar controles y hallazgos.\n"
        "3. **Coordinador:** ordenar las dos líneas de trabajo, resolver dependencias "
        "y consolidar resultados en un plan único. Si se necesitan datos o estructuras "
        "concretas, verificarlos antes de recomendar cambios.\n\n"
        "## 4. Acciones que requieren aprobación humana\n"
        "No se ejecutó ningún cambio. Una modificación de SQL, datos, permisos, "
        "políticas o configuración requiere revisión y aprobación humana."
    )


def responder_pregunta(agente_elegido: str, pregunta: str, historial=None) -> dict:
    """
    Función principal que llama el frontend.

    agente_elegido: 'coordinador' | 'ingenieria' | 'auditoria'
    pregunta: texto del usuario
    historial: lista opcional de turnos previos [{'rol': 'user'|'assistant', 'texto': ...}]

    Devuelve {'respuesta', 'delegados', 'agente', 'modelo'}.
    """
    agente = (agente_elegido or "coordinador").strip().lower()
    if agente not in AGENTES:
        raise ValueError(f"Agente desconocido: '{agente_elegido}'. Opciones: {', '.join(AGENTES)}.")

    pregunta = (pregunta or "").strip()
    if not pregunta:
        raise ValueError("Escribe una pregunta antes de enviar.")

    api_key = _clave_gemini()
    cliente = genai.Client(api_key=api_key)

    # --- Agente Coordinador: consulta a los especialistas y consolida lo pertinente ---
    if agente == "coordinador":
        solicitud_mixta_explicita = _es_solicitud_mixta_explicita(pregunta)
        historial_coordinacion = (
            [
                mensaje
                for mensaje in historial or []
                if isinstance(mensaje, dict) and mensaje.get("rol") == "user"
            ]
            if solicitud_mixta_explicita
            else historial
        )
        opinion_ing = _consultar_agente(
            cliente,
            "ingenieria",
            "El Coordinador te pide analizar la parte técnica, SQL o rendimiento:\n" + pregunta,
            historial=historial_coordinacion,
        )
        opinion_aud = _consultar_agente(
            cliente,
            "auditoria",
            "El Coordinador te pide analizar la parte de calidad de datos o seguridad:\n" + pregunta,
            historial=historial_coordinacion,
        )

        secciones = "\n".join(f"- {s}" for s in SECCIONES_COORDINADOR)
        prompt_final = (
            f"Pregunta del usuario: {pregunta}\n\n"
            f"--- OPINIÓN AGENTE INGENIERÍA SQL ---\n{opinion_ing}\n\n"
            f"--- OPINIÓN AGENTE AUDITORÍA ---\n{opinion_aud}\n\n"
            + (
                "El usuario ha identificado explícitamente un problema mixto. No vuelvas "
                "a clasificarlo ni lo derives a un especialista: desglosa el trabajo en "
                "subtareas de Ingeniería y Auditoría, y ordénalas con sus dependencias. "
                "Responde en EXACTAMENTE estas cuatro secciones Markdown:\n"
                f"{secciones}\n"
                "No inventes datos ni afirmes que se ejecutaron cambios."
                if solicitud_mixta_explicita
                else (
                    "Determina si la solicitud requiere coordinar ambas especialidades. "
                    "Si corresponde solo a SQL, consultas, esquemas, cargas, automatización "
                    "o rendimiento, no respondas la consulta y deriva a Ingeniería SQL y "
                    "Rendimiento. Si corresponde solo a calidad o seguridad, deriva a "
                    "Auditoría (Calidad y Seguridad). Si está fuera del alcance de Café "
                    "Andino, sus datos o Snowflake, recházala brevemente sin solución "
                    "sustantiva. Solo si requiere ambas especialidades, consolida sus "
                    "análisis pertinentes, sin inventar datos ni afirmar que se ejecutaron "
                    "cambios, en EXACTAMENTE estas cuatro secciones Markdown:\n"
                    f"{secciones}\n"
                    "En el plan asigna cada paso al especialista pertinente o al equipo "
                    "humano, y señala las aprobaciones requeridas."
                )
            )
        )
        respuesta_final = _consultar_agente(
            cliente,
            "coordinador",
            prompt_final,
            historial=historial_coordinacion,
        )
        if solicitud_mixta_explicita and re.search(
            r"no soy el agente adecuado|corresponde al agente|cambia a ese perfil",
            respuesta_final,
            flags=re.IGNORECASE,
        ):
            respuesta_final = _construir_plan_mixto(opinion_ing, opinion_aud)

        return {
            "respuesta": respuesta_final,
            "delegados": [AGENTES_INFO["ingenieria"]["nombre"], AGENTES_INFO["auditoria"]["nombre"]],
            "agente": agente,
            "modelo": MODELO,
        }

    # --- Agentes especialistas directos ---
    texto = _consultar_agente(cliente, agente, pregunta, historial=historial)
    return {"respuesta": texto, "delegados": [], "agente": agente, "modelo": MODELO}


def probar_conexiones() -> dict:
    """Comprueba Gemini y Snowflake solo cuando el usuario solicita el diagnóstico."""
    gemini_configurado = not _es_placeholder(os.environ.get("GEMINI_API_KEY"))
    resultado = {
        "gemini_key_configurada": gemini_configurado,
        "gemini_ok": False,
        "gemini_detalle": "",
        "snowflake_configurado": _snowflake_configurado(),
        "snowflake_ok": False,
        "snowflake_detalle": "",
        "modelo": MODELO,
    }

    if gemini_configurado:
        try:
            cliente = genai.Client(
                api_key=_clave_gemini(),
                http_options=types.HttpOptions(
                    timeout=GEMINI_TIMEOUT_DIAGNOSTICO_MS
                ),
            )
            cliente.models.get(model=MODELO)
            resultado["gemini_ok"] = True
            resultado["gemini_detalle"] = (
                "La clave y el modelo son accesibles. Esta prueba no consume cuota de generación."
            )
        except Exception as error:  # noqa: BLE001 - se muestra el diagnóstico en la UI
            resultado["gemini_detalle"] = _detalle_error(error)
    else:
        resultado["gemini_detalle"] = (
            "Configura GEMINI_API_KEY en .env antes de iniciar el chat."
        )

    if resultado["snowflake_configurado"]:
        salida = _consultar_snowflake(
            "SELECT 1 AS ok",
            timeout_segundos=SNOWFLAKE_TIMEOUT_DIAGNOSTICO_SEGUNDOS,
        )
        ok = salida.startswith("Columnas:") and "1" in salida
        resultado["snowflake_ok"] = ok
        resultado["snowflake_detalle"] = "" if ok else salida
    else:
        resultado["snowflake_detalle"] = (
            "Configura SNOWFLAKE_ACCOUNT, SNOWFLAKE_USER y SNOWFLAKE_PASSWORD en .env."
        )

    return resultado

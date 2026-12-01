import sys
from pathlib import Path

import streamlit as st

CARPETA_RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(CARPETA_RAIZ))

from backend.app import AGENTES_INFO, probar_conexiones, responder_pregunta

ETIQUETAS_AGENTES = {
    "coordinador": "COORDINACIÓN",
    "ingenieria": "INGENIERÍA SQL",
    "auditoria": "CALIDAD Y SEGURIDAD",
}

st.set_page_config(
    page_title="Café Andino | Asistente de datos",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown(
    """
    <style>
    :root {
        --ink: #382d23;
        --ink-soft: #5f5042;
        --muted: #7d6e5e;
        --line: #ded0bc;
        --surface: #f8f1e6;
        --canvas: #eee3d3;
        --brand: #795637;
        --brand-soft: #efe1cc;
    }
    .stApp {
        background:
            radial-gradient(ellipse at 82% 0%, #e4d5c0 0, transparent 34%),
            var(--canvas);
        color: var(--ink);
    }
    [data-testid="stHeader"] { background: transparent; }
    [data-testid="stSidebar"] {
        background: #30241b;
        border-right: 1px solid #49382a;
    }
    [data-testid="stSidebar"] * { color: #f6efe5; }
    [data-testid="stSidebar"] [data-testid="stWidgetLabel"] p {
        color: #d6c6b3;
    }
    [data-testid="stSidebar"] button {
        background: #795637;
        border: 1px solid #795637;
        color: #fbf3e7;
    }
    h1, h2, h3, h4 {
        color: var(--ink);
    }
    [data-testid="stCaptionContainer"] {
        color: var(--muted);
    }
    .block-container {
        max-width: 1440px;
        padding-top: 2rem;
        padding-bottom: 4rem;
    }
    .brand-lockup {
        align-items: center;
        display: flex;
        gap: 0.8rem;
        margin: 0.25rem 0 1.8rem;
    }
    .brand-monogram {
        align-items: center;
        background: #ecdfca;
        border: 1px solid #dcc9aa;
        border-radius: 12px;
        color: #694b2d;
        display: inline-flex;
        flex: 0 0 42px;
        font-size: 0.85rem;
        font-weight: 800;
        height: 42px;
        justify-content: center;
        letter-spacing: 0.04em;
    }
    .brand-copy { line-height: 1.3; }
    .brand-name {
        color: var(--ink);
        font-size: 0.92rem;
        font-weight: 750;
        letter-spacing: 0.04em;
    }
    .brand-subtitle {
        color: var(--muted);
        font-size: 0.75rem;
        margin-top: 0.15rem;
    }
    [data-testid="stSidebar"] .brand-name { color: #f6efe5; }
    [data-testid="stSidebar"] .brand-subtitle { color: #d1c0ac; }
    .eyebrow {
        color: #755331;
        font-size: 0.72rem;
        font-weight: 750;
        letter-spacing: 0.13em;
        margin-bottom: 0.35rem;
        text-transform: uppercase;
    }
    .hero-panel {
        align-items: center;
        background: linear-gradient(110deg, #433328 0%, #70543a 100%);
        border: 1px solid #72583f;
        border-radius: 18px;
        color: #fbf5eb;
        display: flex;
        justify-content: space-between;
        margin: 0.75rem 0 2rem;
        padding: 1.2rem 1.4rem;
    }
    .hero-copy {
        color: #f0e4d3;
        font-size: 0.94rem;
        line-height: 1.6;
        margin: 0;
        max-width: 760px;
    }
    .hero-label {
        border: 1px solid rgba(251, 245, 235, 0.4);
        border-radius: 999px;
        color: #fbf5eb;
        flex: 0 0 auto;
        font-size: 0.7rem;
        font-weight: 700;
        letter-spacing: 0.08em;
        margin-left: 1.5rem;
        padding: 0.55rem 0.8rem;
        text-transform: uppercase;
    }
    .agent-monogram {
        align-items: center;
        background: var(--brand-soft);
        border: 1px solid #e1cfb5;
        border-radius: 10px;
        color: #674a2d;
        display: flex;
        font-size: 0.76rem;
        font-weight: 800;
        height: 38px;
        justify-content: center;
        letter-spacing: 0.05em;
        width: 42px;
    }
    .agent-card-meta {
        color: #795637;
        font-size: 0.67rem;
        font-weight: 750;
        letter-spacing: 0.1em;
        text-transform: uppercase;
    }
    .selected-label {
        background: var(--brand-soft);
        border-radius: 999px;
        color: #674a2d;
        display: inline-block;
        font-size: 0.69rem;
        font-weight: 700;
        margin: 0.3rem 0 0.65rem;
        padding: 0.3rem 0.6rem;
    }
    div[data-testid="stVerticalBlockBorderWrapper"] {
        background: var(--surface);
        border-color: var(--line);
        border-radius: 15px;
        box-shadow: 0 5px 18px rgba(56, 45, 35, 0.06);
    }
    div[data-testid="stExpander"] details {
        background: var(--surface);
        border: 1px solid var(--line);
        border-radius: 12px;
    }
    div[data-testid="stChatMessage"] {
        background: #faf4e9;
        border: 1px solid var(--line);
        border-radius: 14px;
        box-shadow: 0 3px 12px rgba(56, 45, 35, 0.06);
        margin: 0.6rem 0.4rem 0.9rem;
        overflow-wrap: anywhere;
        padding: 1rem 1.15rem;
    }
    div[data-testid="stChatMessage"]:has(.chat-role-user) {
        background: #765538;
        border-color: #67482d;
        margin-left: 16%;
    }
    div[data-testid="stChatMessage"]:has(.chat-role-user) [data-testid="stMarkdownContainer"],
    div[data-testid="stChatMessage"]:has(.chat-role-user) [data-testid="stMarkdownContainer"] p,
    div[data-testid="stChatMessage"]:has(.chat-role-user) [data-testid="stMarkdownContainer"] li,
    div[data-testid="stChatMessage"]:has(.chat-role-user) [data-testid="stMarkdownContainer"] h1,
    div[data-testid="stChatMessage"]:has(.chat-role-user) [data-testid="stMarkdownContainer"] h2,
    div[data-testid="stChatMessage"]:has(.chat-role-user) [data-testid="stMarkdownContainer"] h3,
    div[data-testid="stChatMessage"]:has(.chat-role-user) [data-testid="stMarkdownContainer"] strong,
    div[data-testid="stChatMessage"]:has(.chat-role-user) [data-testid="stMarkdownContainer"] em,
    div[data-testid="stChatMessage"]:has(.chat-role-user) [data-testid="stMarkdownContainer"] a,
    div[data-testid="stChatMessage"]:has(.chat-role-user) [data-testid="stCaptionContainer"] {
        color: #fff7e9 !important;
    }
    div[data-testid="stChatMessage"]:has(.chat-role-user) pre {
        background: #60432b;
        color: #fff7e9;
    }
    div[data-testid="stChatMessage"]:has(.chat-role-agent) {
        background: #faf4e9;
        border-color: #ded0bc;
        border-left: 4px solid #795637;
        margin-right: 8%;
    }
    div[data-testid="stChatMessage"]:has(.chat-role-agent) [data-testid="stMarkdownContainer"],
    div[data-testid="stChatMessage"]:has(.chat-role-agent) [data-testid="stMarkdownContainer"] p,
    div[data-testid="stChatMessage"]:has(.chat-role-agent) [data-testid="stMarkdownContainer"] li,
    div[data-testid="stChatMessage"]:has(.chat-role-agent) [data-testid="stMarkdownContainer"] h1,
    div[data-testid="stChatMessage"]:has(.chat-role-agent) [data-testid="stMarkdownContainer"] h2,
    div[data-testid="stChatMessage"]:has(.chat-role-agent) [data-testid="stMarkdownContainer"] h3,
    div[data-testid="stChatMessage"]:has(.chat-role-agent) [data-testid="stMarkdownContainer"] h4,
    div[data-testid="stChatMessage"]:has(.chat-role-agent) [data-testid="stMarkdownContainer"] h5,
    div[data-testid="stChatMessage"]:has(.chat-role-agent) [data-testid="stMarkdownContainer"] h6,
    div[data-testid="stChatMessage"]:has(.chat-role-agent) [data-testid="stMarkdownContainer"] blockquote,
    div[data-testid="stChatMessage"]:has(.chat-role-agent) [data-testid="stMarkdownContainer"] td,
    div[data-testid="stChatMessage"]:has(.chat-role-agent) [data-testid="stMarkdownContainer"] th,
    div[data-testid="stChatMessage"]:has(.chat-role-agent) [data-testid="stMarkdownContainer"] strong,
    div[data-testid="stChatMessage"]:has(.chat-role-agent) [data-testid="stMarkdownContainer"] em,
    div[data-testid="stChatMessage"]:has(.chat-role-agent) [data-testid="stMarkdownContainer"] a,
    div[data-testid="stChatMessage"]:has(.chat-role-agent) [data-testid="stCaptionContainer"] {
        color: #382d23 !important;
    }
    div[data-testid="stChatMessage"]:has(.chat-role-agent) pre {
        background: #382d23;
        color: #faf4e9;
    }
    div[data-testid="stChatMessage"]:has(.chat-role-agent) :not(pre) > code {
        background: #eee1cd;
        border-radius: 4px;
        color: #553b24;
        padding: 0.1rem 0.25rem;
    }
    .chat-role {
        font-size: 0.72rem;
        font-weight: 750;
        letter-spacing: 0.06em;
        margin-bottom: 0.45rem;
        text-transform: uppercase;
    }
    .chat-role-user { color: #f5dfc1; }
    .chat-role-agent { color: #795637; }
    div[data-testid="stVerticalBlockBorderWrapper"]:has([data-testid="stChatMessage"]) {
        background: #e7dccb;
        border-color: #d3c3ad;
        max-height: 560px;
        overflow-y: auto;
        scrollbar-color: #876847 #e7dccb;
        scrollbar-width: thin;
    }
    div[data-testid="stVerticalBlockBorderWrapper"]:has([data-testid="stChatMessage"])::-webkit-scrollbar {
        width: 10px;
    }
    div[data-testid="stVerticalBlockBorderWrapper"]:has([data-testid="stChatMessage"])::-webkit-scrollbar-track {
        background: #e7dccb;
        border-radius: 8px;
    }
    div[data-testid="stVerticalBlockBorderWrapper"]:has([data-testid="stChatMessage"])::-webkit-scrollbar-thumb {
        background: #876847;
        border: 2px solid #e7dccb;
        border-radius: 8px;
    }
    div[data-testid="stChatInput"] {
        background: #faf4e9;
        border-color: #bca88f;
        border-radius: 14px;
    }
    [data-testid="stChatInput"] textarea {
        background: #faf4e9 !important;
        color: #382d23 !important;
    }
    [data-testid="stChatInput"] textarea::placeholder {
        color: #766857 !important;
    }
    div[data-testid="stButton"] > button {
        background: #795637 !important;
        border-color: #795637 !important;
        color: #fbf3e7 !important;
        border-radius: 9px;
        font-weight: 650;
        min-height: 2.65rem;
        transition: border-color 120ms ease, background 120ms ease;
    }
    div[data-testid="stButton"] > button:hover {
        background: #60432b !important;
        border-color: #60432b !important;
        color: #fffaf2 !important;
    }
    div[data-testid="stButton"] > button:disabled {
        background: #795637 !important;
        border-color: #795637 !important;
        color: #fbf3e7 !important;
        opacity: 0.78;
    }
    [data-testid="stChatInput"] button {
        background: #795637 !important;
        border-color: #795637 !important;
        color: #fbf3e7 !important;
    }
    [data-testid="stChatInput"] button:hover {
        background: #60432b !important;
        border-color: #60432b !important;
        color: #fffaf2 !important;
    }
    .st-key-chat-launcher {
        bottom: 24px !important;
        position: fixed !important;
        right: 24px !important;
        width: 68px;
        z-index: 10000;
    }
    .st-key-chat-open button {
        align-items: center;
        aspect-ratio: 1;
        background: linear-gradient(145deg, #8c583a, #2c1a12) !important;
        border: 1px solid rgba(250, 246, 240, 0.4) !important;
        border-radius: 50% !important;
        box-shadow: 0 12px 30px rgba(44, 26, 18, 0.28);
        color: transparent !important;
        display: flex;
        font-size: 0 !important;
        justify-content: center;
        min-height: 64px !important;
        padding: 0 !important;
        transition: box-shadow 180ms ease, transform 180ms ease;
        width: 64px;
    }
    .st-key-chat-open button::before {
        background:
            linear-gradient(118deg, transparent 47%, #f7f3ee 49%, #f7f3ee 52%, transparent 54%);
        border: 1.6px solid #f7f3ee;
        border-radius: 52% 48% 55% 45%;
        content: "";
        height: 29px;
        transform: rotate(38deg);
        width: 21px;
    }
    .st-key-chat-open button:hover {
        box-shadow:
            0 15px 34px rgba(44, 26, 18, 0.32),
            0 0 0 5px rgba(200, 125, 75, 0.16);
        transform: translateY(-3px) scale(1.03);
    }
    .st-key-chat-open button:focus-visible,
    .st-key-chat-close button:focus-visible {
        outline: 3px solid #c87d4b !important;
        outline-offset: 3px;
    }
    .st-key-chat-widget {
        animation: chat-panel-enter 420ms cubic-bezier(0.16, 1, 0.3, 1);
        background: rgba(250, 246, 240, 0.96);
        border: 1px solid rgba(140, 88, 58, 0.28);
        border-radius: 24px;
        bottom: 24px !important;
        box-shadow: 0 24px 64px rgba(44, 26, 18, 0.28);
        max-height: calc(100dvh - 48px);
        overflow-y: auto;
        padding: 12px;
        position: fixed !important;
        right: 24px !important;
        width: min(440px, calc(100vw - 32px));
        z-index: 10001;
        backdrop-filter: blur(18px);
        -webkit-backdrop-filter: blur(18px);
    }
    .st-key-chat-widget-header {
        background: linear-gradient(120deg, #2c1a12, #493022);
        border-radius: 17px;
        color: #faf6f0;
        margin-bottom: 0.65rem;
        padding: 0.85rem 0.95rem 0.8rem;
    }
    .chat-widget-kicker {
        color: #e7c7a8;
        font-size: 0.65rem;
        font-weight: 750;
        letter-spacing: 0.13em;
        margin: 0 0 0.12rem;
        text-transform: uppercase;
    }
    .chat-widget-title {
        color: #faf6f0;
        font-family: Georgia, "Times New Roman", ui-serif, serif;
        font-size: 1.08rem;
        font-weight: 680;
        letter-spacing: -0.02em;
        line-height: 1.3;
        margin: 0;
    }
    .chat-widget-status {
        align-items: center;
        color: #e8d8c8;
        display: flex;
        font-size: 0.69rem;
        gap: 0.42rem;
        margin-top: 0.22rem;
    }
    .chat-widget-status::before {
        background: #c87d4b;
        border-radius: 50%;
        content: "";
        height: 7px;
        width: 7px;
    }
    .st-key-chat-close button {
        background: rgba(250, 246, 240, 0.1) !important;
        border: 1px solid rgba(250, 246, 240, 0.24) !important;
        border-radius: 11px !important;
        color: #faf6f0 !important;
        font-size: 0.74rem;
        min-height: 2.25rem !important;
        padding: 0.35rem 0.55rem !important;
        white-space: nowrap;
    }
    .st-key-chat-close button:hover {
        background: rgba(250, 246, 240, 0.18) !important;
        border-color: rgba(250, 246, 240, 0.45) !important;
    }
    #stMain div.st-key-chat-widget div.st-key-chat-history {
        background: rgba(247, 243, 238, 0.82);
        border: 1px solid rgba(140, 88, 58, 0.14);
        border-radius: 16px;
        max-height: clamp(170px, calc(100dvh - 320px), 420px) !important;
        margin: 0.55rem 0;
        overflow-y: auto !important;
    }
    .st-key-chat-history [data-testid="stVerticalBlockBorderWrapper"] {
        background: transparent !important;
        border: 0 !important;
        box-shadow: none !important;
    }
    @keyframes chat-panel-enter {
        from {
            opacity: 0;
            transform: translateY(16px) scale(0.96);
        }
        to {
            opacity: 1;
            transform: translateY(0) scale(1);
        }
    }
    @media (max-width: 760px) {
        .block-container { padding: 1.2rem 1rem 3rem; }
        .hero-panel { align-items: flex-start; flex-direction: column; gap: 0.85rem; }
        .hero-label { margin-left: 0; }
        .st-key-chat-launcher {
            bottom: 16px !important;
            right: 16px !important;
        }
        .st-key-chat-widget {
            bottom: 12px !important;
            left: 12px !important;
            max-height: calc(100dvh - 24px);
            right: 12px !important;
            width: auto;
        }
    }
    @media (max-height: 720px) {
        #stMain div.st-key-chat-widget div.st-key-chat-history {
            max-height: 280px !important;
        }
    }
    @media (max-height: 540px) {
        #stMain div.st-key-chat-widget div.st-key-chat-history {
            max-height: 170px !important;
        }
    }
    @media (max-height: 480px) {
        #stMain div.st-key-chat-widget div.st-key-chat-history {
            max-height: 150px !important;
        }
    }
    @media (prefers-reduced-motion: reduce) {
        .st-key-chat-widget { animation: none; }
        .st-key-chat-open button { transition: none; }
    }
    </style>
    """,
    unsafe_allow_html=True,
)

if "mensajes" not in st.session_state:
    st.session_state.mensajes = []
if "agente_activo" not in st.session_state:
    st.session_state.agente_activo = "coordinador"
if "chat-profile-picker" not in st.session_state:
    st.session_state["chat-profile-picker"] = st.session_state.agente_activo
if "pregunta_rapida" not in st.session_state:
    st.session_state.pregunta_rapida = None
if "chat_abierto" not in st.session_state:
    st.session_state.chat_abierto = False


def seleccionar_agente(agente: str) -> None:
    st.session_state.agente_activo = agente
    st.session_state["chat-profile-picker"] = agente


def seleccionar_agente_desde_chat() -> None:
    st.session_state.agente_activo = st.session_state["chat-profile-picker"]


def abrir_chat() -> None:
    st.session_state.chat_abierto = True


def minimizar_chat() -> None:
    st.session_state.chat_abierto = False


def lanzar_ejemplo(agente: str, pregunta: str) -> None:
    seleccionar_agente(agente)
    st.session_state.pregunta_rapida = pregunta
    st.session_state.chat_abierto = True


with st.sidebar:
    st.markdown(
        """
        <div class="brand-lockup">
            <div class="brand-monogram">CA</div>
            <div class="brand-copy">
                <div class="brand-name">CAFÉ ANDINO</div>
                <div class="brand-subtitle">Asistentes de datos</div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )
    st.divider()
    st.subheader("Estado de conexiones")
    st.caption(
        "Cada servicio tiene un tiempo límite para que un fallo no bloquee la pantalla."
    )
    if st.button("Comprobar conexiones", use_container_width=True):
        with st.spinner("Verificando servicios. La comprobación tiene tiempo límite..."):
            st.session_state.diagnostico_conexiones = probar_conexiones()

    diagnostico = st.session_state.get("diagnostico_conexiones")
    if diagnostico:
        if diagnostico["gemini_ok"]:
            st.markdown(f"**Gemini:** modelo accesible · {diagnostico['modelo']}")
            st.caption(diagnostico["gemini_detalle"])
        elif diagnostico["gemini_key_configurada"]:
            st.markdown("**Gemini:** sin respuesta")
            st.caption(diagnostico["gemini_detalle"])
        else:
            st.markdown("**Gemini:** configuración pendiente")
            st.caption(diagnostico["gemini_detalle"])

        if diagnostico["snowflake_ok"]:
            st.markdown("**Snowflake:** conectado · solo lectura")
        elif diagnostico["snowflake_configurado"]:
            st.markdown("**Snowflake:** conexión no disponible")
            st.caption(diagnostico["snowflake_detalle"])
        else:
            st.markdown("**Snowflake:** opcional, no configurado")
            st.caption(diagnostico["snowflake_detalle"])
    else:
        st.markdown("**Gemini:** sin verificar")
        st.markdown("**Snowflake:** sin verificar")

    st.divider()
    st.caption(
        "El acceso a Snowflake es de solo lectura. "
        "Los cambios se presentan como propuestas para aprobación humana."
    )
    if st.button("Limpiar conversación", use_container_width=True):
        st.session_state.mensajes = []
        st.rerun()

st.markdown(
    """
    <div class="brand-lockup">
        <div class="brand-monogram">CA</div>
        <div class="brand-copy">
            <div class="eyebrow">CAFÉ ANDINO · ASISTENTES DE DATOS</div>
            <div class="brand-name">Centro de asistencia</div>
        </div>
    </div>
    """,
    unsafe_allow_html=True,
)
st.title("Asistencia inteligente para tus datos")
st.markdown(
    """
    <div class="hero-panel">
        <p class="hero-copy">
            Consulta el contexto del negocio, analiza datos y recibe recomendaciones
            claras de un equipo especializado en Snowflake.
        </p>
        <span class="hero-label">Modo seguro · Solo lectura</span>
    </div>
    """,
    unsafe_allow_html=True,
)

st.subheader("Selecciona un perfil")
st.caption("Elige el agente adecuado para el tipo de consulta que necesitas resolver.")
columnas = st.columns(3, gap="medium")
for columna, (clave, agente_info) in zip(columnas, AGENTES_INFO.items()):
    with columna:
        with st.container(border=True):
            st.markdown(
                f'<div class="agent-monogram">{agente_info["sigla"]}</div>',
                unsafe_allow_html=True,
            )
            st.markdown(
                f'<p class="agent-card-meta">{ETIQUETAS_AGENTES[clave]}</p>',
                unsafe_allow_html=True,
            )
            st.markdown(f"#### {agente_info['nombre']}")
            st.write(agente_info["descripcion"])
            st.caption(agente_info["cuando_usarlo"])
            if clave == st.session_state.agente_activo:
                st.markdown(
                    '<span class="selected-label">Perfil activo</span>',
                    unsafe_allow_html=True,
                )
                st.button(
                    "Perfil seleccionado",
                    key=f"perfil_{clave}",
                    disabled=True,
                    use_container_width=True,
                )
            else:
                st.button(
                    "Usar este perfil",
                    key=f"perfil_{clave}",
                    on_click=seleccionar_agente,
                    args=(clave,),
                    use_container_width=True,
                )

with st.expander("Capacidades, límites y ejemplos"):
    columnas = st.columns(3, gap="medium")
    for columna, (clave, agente_info) in zip(columnas, AGENTES_INFO.items()):
        with columna:
            st.markdown(f"#### {agente_info['nombre']}")
            st.markdown("**Puede ayudarte a**")
            for capacidad in agente_info["capacidades"]:
                st.markdown(f"- {capacidad}")
            st.markdown("**Límites**")
            for limite in agente_info["limites"]:
                st.markdown(f"- {limite}")
            st.markdown("**Ejemplos**")
            for ejemplo in agente_info["ejemplos"]:
                st.markdown(f"- {ejemplo}")

agente = st.session_state.agente_activo
info = AGENTES_INFO[agente]
if not st.session_state.mensajes:
    st.markdown("**Prueba con una consulta como estas:**")
    columnas = st.columns(min(3, len(info["ejemplos"])), gap="small")
    for indice, ejemplo in enumerate(info["ejemplos"][:3]):
        with columnas[indice]:
            st.button(
                ejemplo,
                key=f"ejemplo_{agente}_{indice}",
                on_click=lanzar_ejemplo,
                args=(agente, ejemplo),
                use_container_width=True,
            )

if st.session_state.chat_abierto:
    with st.container(key="chat-widget", border=True):
        with st.container(key="chat-widget-header"):
            encabezado, acciones = st.columns([4, 2], vertical_alignment="center")
            with encabezado:
                st.markdown(
                    """
                    <p class="chat-widget-kicker">CAFÉ ANDINO</p>
                    <p class="chat-widget-title">Asistente de datos</p>
                    <div class="chat-widget-status">Consultas de datos · Solo lectura</div>
                    """,
                    unsafe_allow_html=True,
                )
            with acciones:
                st.button(
                    "Minimizar",
                    key="chat-close",
                    help="Minimizar el asistente",
                    on_click=minimizar_chat,
                    use_container_width=True,
                )

        st.caption(f"Perfil activo: {info['nombre']}")
        st.selectbox(
            "Cambiar perfil",
            options=list(AGENTES_INFO),
            format_func=lambda clave: AGENTES_INFO[clave]["nombre"],
            key="chat-profile-picker",
            on_change=seleccionar_agente_desde_chat,
        )
        estado_chat = st.empty()
        area_mensajes = st.empty()
        pregunta = st.chat_input(
            "Escribe tu consulta...",
            key="chat-input",
            max_chars=4000,
        )

    if st.session_state.pregunta_rapida:
        pregunta = st.session_state.pregunta_rapida
        st.session_state.pregunta_rapida = None

    error_consulta = None
    if pregunta and pregunta.strip():
        pregunta = pregunta.strip()
        mensaje_usuario = {"rol": "user", "texto": pregunta, "fallida": False}
        st.session_state.mensajes.append(mensaje_usuario)
        historial = [
            mensaje
            for mensaje in st.session_state.mensajes[:-1]
            if not mensaje.get("fallida")
        ]

        with estado_chat.container():
            with st.spinner(f"{info['nombre']} está analizando tu consulta..."):
                try:
                    resultado = responder_pregunta(
                        agente,
                        pregunta,
                        historial=historial,
                    )
                except Exception as error:
                    mensaje_usuario["fallida"] = True
                    error_consulta = str(error)
                else:
                    st.session_state.mensajes.append(
                        {
                            "rol": "assistant",
                            "texto": resultado["respuesta"],
                            "delegados": resultado.get("delegados", []),
                            "agente": agente,
                        }
                    )

    if st.session_state.chat_abierto:
        with area_mensajes.container(key="chat-history"):
            if error_consulta:
                st.error(f"No se pudo completar la consulta: {error_consulta}")
                st.caption("Revisa la configuración de conexiones y vuelve a intentarlo.")
            if not st.session_state.mensajes:
                st.markdown(
                    "Escribe una consulta para comenzar. "
                    "El historial permanecerá disponible mientras esta sesión esté abierta."
                )
            for mensaje in st.session_state.mensajes:
                rol = mensaje["rol"]
                with st.chat_message(rol):
                    if rol == "assistant":
                        nombre = AGENTES_INFO.get(mensaje.get("agente", agente), info)["nombre"]
                        st.markdown(
                            f'<div class="chat-role chat-role-agent">{nombre}</div>',
                            unsafe_allow_html=True,
                        )
                        if mensaje.get("delegados"):
                            st.caption(f"Consultó a: {' · '.join(mensaje['delegados'])}")
                    else:
                        st.markdown(
                            '<div class="chat-role chat-role-user">Tú</div>',
                            unsafe_allow_html=True,
                        )
                    st.markdown(mensaje["texto"])
                    if mensaje.get("fallida"):
                        st.caption(
                            "Este mensaje se conserva en pantalla, pero no se incluirá en el historial."
                        )
else:
    with st.container(key="chat-launcher"):
        st.button(
            "Abrir asistente de datos",
            key="chat-open",
            help="Abrir el asistente de datos",
            on_click=abrir_chat,
            use_container_width=True,
        )

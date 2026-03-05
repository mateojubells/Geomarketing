"""
═══════════════════════════════════════════════════════════════════
Ojeador Local — Streamlit Dashboard Principal
═══════════════════════════════════════════════════════════════════

Layout:
  ┌────────────────────┬──────────────┐
  │                    │              │
  │   Mapa Folium      │  Chat Panel  │
  │   (2/3 ancho)      │  (1/3 ancho) │
  │                    │              │
  ├────────────────────┴──────────────┤
  │  Gráficos y métricas (expandible) │
  └───────────────────────────────────┘

Ejecución:
    streamlit run frontend/app.py
"""

import streamlit as st

# Configuración de página (DEBE ser la primera llamada a Streamlit)
st.set_page_config(
    page_title="Ojeador Local — Asistente de Geomarketing",
    page_icon="🔍",
    layout="wide",
    initial_sidebar_state="collapsed",
)

import os
import sys
import uuid

# Añadir raíz del proyecto al path
PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, PROJECT_ROOT)

from frontend.utils.api_client import APIClient
from frontend.components.map_view import create_map, render_map, apply_map_commands
from frontend.components.chat_panel import render_chat_panel
from frontend.components.charts import (
    render_isc_gauge,
    render_competitors_chart,
    render_demographics_card,
    render_sentiment_chart,
)


# ═══════════════════════════════════════════
# Inicialización de estado
# ═══════════════════════════════════════════

def init_session_state():
    """Inicializa variables de estado persistentes entre reruns."""
    defaults = {
        "session_id": str(uuid.uuid4())[:8],
        "map_center_lat": 40.4168,     # Madrid por defecto
        "map_center_lng": -3.7038,
        "map_zoom": 13,
        "competitors": [],
        "isc_data": None,
        "demographics": None,
        "transit_stops": [],
        "isc_zones": [],
        "last_response": None,
    }
    for key, value in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = value


init_session_state()


# ═══════════════════════════════════════════
# Backend API Client
# ═══════════════════════════════════════════

BACKEND_URL = os.environ.get("BACKEND_URL", "http://localhost:8000")
api_client = APIClient(base_url=BACKEND_URL)


# ═══════════════════════════════════════════
# Header
# ═══════════════════════════════════════════

st.markdown("""
<div style="text-align: center; padding: 0.5rem 0 1rem 0;">
    <h1 style="margin-bottom: 0.2rem;">🔍 Ojeador Local</h1>
    <p style="color: #666; font-size: 1.1rem;">Asistente Estratégico de Expansión — Geomarketing con IA</p>
</div>
""", unsafe_allow_html=True)


# ═══════════════════════════════════════════
# Layout principal: Mapa (2/3) + Chat (1/3)
# ═══════════════════════════════════════════

col_map, col_chat = st.columns([2, 1])

# ── Columna del Mapa ─────────────────────────────────────────────
with col_map:
    st.markdown("#### 🗺️ Mapa de Oportunidades")

    # Generar HTML del mapa con el estado actual
    map_html = create_map(
        center_lat=st.session_state.map_center_lat,
        center_lng=st.session_state.map_center_lng,
        zoom=st.session_state.map_zoom,
        competitors=st.session_state.competitors,
        isc_zones=st.session_state.isc_zones,
        transit_stops=st.session_state.transit_stops,
    )
    render_map(map_html, height=550)

    # Leyenda del mapa
    st.markdown("""
    <div style="display: flex; gap: 1.5rem; font-size: 0.85rem; padding: 0.3rem 0;">
        <span>🟢 ISC < 0.3 (oportunidad alta)</span>
        <span>🟡 ISC 0.3-0.7 (moderada)</span>
        <span>🔴 ISC > 0.7 (saturado)</span>
        <span>🔴● Competidor</span>
    </div>
    """, unsafe_allow_html=True)

# ── Columna del Chat ─────────────────────────────────────────────
with col_chat:
    st.markdown("#### 💬 Consultor IA")

    response = render_chat_panel(api_client)

    # Si hubo respuesta, actualizar estado del mapa
    if response:
        st.session_state.last_response = response

        # Aplicar map_commands
        map_commands = response.get("map_commands", [])
        if map_commands:
            new_state = apply_map_commands(
                commands=map_commands,
                current_state={
                    "center_lat": st.session_state.map_center_lat,
                    "center_lng": st.session_state.map_center_lng,
                    "zoom": st.session_state.map_zoom,
                    "active_layers": [],
                },
            )
            st.session_state.map_center_lat = new_state.get("center_lat", st.session_state.map_center_lat)
            st.session_state.map_center_lng = new_state.get("center_lng", st.session_state.map_center_lng)
            st.session_state.map_zoom = new_state.get("zoom", st.session_state.map_zoom)

            # Re-renderizar para aplicar cambios
            st.rerun()


# ═══════════════════════════════════════════
# Panel inferior: Gráficos y métricas
# ═══════════════════════════════════════════

with st.expander("📊 Panel de análisis detallado", expanded=False):
    tab1, tab2, tab3 = st.tabs(["ISC & Competencia", "Demografía", "Sentimiento"])

    with tab1:
        if st.session_state.isc_data:
            isc = st.session_state.isc_data
            render_isc_gauge(isc.get("isc_score", 0), isc.get("opportunity_level", "?"))

        if st.session_state.competitors:
            render_competitors_chart(st.session_state.competitors)
        else:
            st.info("Usa el chat para buscar competidores en una zona y ver los gráficos aquí.")

    with tab2:
        if st.session_state.demographics:
            render_demographics_card(st.session_state.demographics)
        else:
            st.info("Los datos demográficos aparecerán aquí cuando analices una zona.")

    with tab3:
        st.info("Pide al consultor IA que analice las reseñas de la competencia.")


# ═══════════════════════════════════════════
# Sidebar: Configuración rápida
# ═══════════════════════════════════════════

with st.sidebar:
    st.markdown("### ⚙️ Configuración")

    # Estado del backend
    backend_ok = api_client.health()
    if backend_ok:
        st.success("✅ Backend conectado")
    else:
        st.error("❌ Backend no disponible")
        st.caption(f"URL: {BACKEND_URL}")
        st.caption("Ejecuta: `uvicorn backend.main:app --reload`")

    st.divider()

    # Búsqueda rápida manual
    st.markdown("#### 🔎 Búsqueda directa")
    with st.form("quick_search"):
        qs_type = st.selectbox(
            "Tipo de negocio",
            ["restaurant", "cafe", "gym", "bakery", "bar", "pharmacy", "supermarket"],
        )
        qs_address = st.text_input("Dirección / barrio", "Malasaña, Madrid")
        qs_radius = st.slider("Radio (m)", 200, 2000, 500, 100)
        submitted = st.form_submit_button("Buscar")

        if submitted:
            st.info(f"Buscando {qs_type} en {qs_address}…")
            result = api_client.search_places(
                lat=st.session_state.map_center_lat,
                lng=st.session_state.map_center_lng,
                radius_m=qs_radius,
                business_type=qs_type,
            )
            if result.get("places"):
                st.session_state.competitors = result["places"]
                st.success(f"Encontrados {len(result['places'])} negocios")
                st.rerun()

    st.divider()
    st.caption(f"Session: {st.session_state.session_id}")
    st.caption("Ojeador Local v0.1.0 MVP")

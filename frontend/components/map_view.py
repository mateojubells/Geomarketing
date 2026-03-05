"""
═══════════════════════════════════════════════════════════════════
Map View — Mapa Folium interactivo con capas conmutables
═══════════════════════════════════════════════════════════════════

Genera un mapa HTML con Folium que incluye:
1. Capa Base: OpenStreetMap
2. Capa Competencia: CircleMarkers rojos (radio ∝ rating)
3. Capa Oportunidad: Polígonos ISC coloreados (verde/amarillo/rojo)
4. Capa Infraestructura: Iconos de metro/bus desde OSM
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional

import folium
from folium.plugins import MarkerCluster
import streamlit.components.v1 as components


# ── Colores ISC ──────────────────────────────────────────────────
COLOR_ALTA = "#2ecc71"     # Verde
COLOR_MEDIA = "#f39c12"    # Amarillo
COLOR_BAJA = "#e74c3c"     # Rojo

# ── Iconos de transporte ────────────────────────────────────────
TRANSIT_ICONS = {
    "metro": {"icon": "subway", "color": "blue", "prefix": "fa"},
    "bus": {"icon": "bus", "color": "green", "prefix": "fa"},
    "train": {"icon": "train", "color": "purple", "prefix": "fa"},
    "tram": {"icon": "train", "color": "orange", "prefix": "fa"},
}


def create_map(
    center_lat: float = 40.4168,
    center_lng: float = -3.7038,
    zoom: int = 13,
    competitors: Optional[List[Dict]] = None,
    isc_zones: Optional[List[Dict]] = None,
    transit_stops: Optional[List[Dict]] = None,
    height: int = 600,
) -> str:
    """
    Genera un mapa Folium completo con capas conmutables.

    Retorna el HTML del mapa como string para renderizar con
    st.components.v1.html().
    """
    # ── Mapa base ────────────────────────────────────────────────
    m = folium.Map(
        location=[center_lat, center_lng],
        zoom_start=zoom,
        tiles="OpenStreetMap",
        control_scale=True,
    )

    # Añadir tile alternativo (CartoDB para visualización limpia)
    folium.TileLayer(
        tiles="CartoDB positron",
        name="CartoDB Positron",
        overlay=False,
    ).add_to(m)

    # ── Capa Competencia ─────────────────────────────────────────
    if competitors:
        fg_competitors = folium.FeatureGroup(name="🏪 Competencia", show=True)

        for comp in competitors:
            rating = comp.get("rating", 0) or 0
            name = comp.get("name", "Sin nombre")
            reviews = comp.get("user_ratings_total", 0) or comp.get("reviews_count", 0)

            # Radio proporcional al rating (mín 4, máx 12)
            radius = max(4, min(12, rating * 2.5))

            popup_html = f"""
            <b>{name}</b><br>
            ★ {rating:.1f} ({reviews} reseñas)<br>
            Precio: {'€' * (comp.get('price_level', 0) or 0) or 'N/A'}
            """

            folium.CircleMarker(
                location=[comp.get("lat", 0), comp.get("lng", 0)],
                radius=radius,
                color=COLOR_BAJA,
                fill=True,
                fill_color=COLOR_BAJA,
                fill_opacity=0.7,
                popup=folium.Popup(popup_html, max_width=250),
                tooltip=name,
            ).add_to(fg_competitors)

        fg_competitors.add_to(m)

    # ── Capa Oportunidad (zonas ISC) ─────────────────────────────
    if isc_zones:
        fg_isc = folium.FeatureGroup(name="📊 Oportunidad ISC", show=True)

        for zone in isc_zones:
            isc_score = zone.get("isc_score", 0.5)
            geojson = zone.get("geojson")

            # Color según nivel de ISC
            if isc_score < 0.3:
                fill_color = COLOR_ALTA
            elif isc_score <= 0.7:
                fill_color = COLOR_MEDIA
            else:
                fill_color = COLOR_BAJA

            if geojson:
                folium.GeoJson(
                    geojson,
                    style_function=lambda feature, color=fill_color: {
                        "fillColor": color,
                        "color": color,
                        "weight": 1,
                        "fillOpacity": 0.35,
                    },
                    tooltip=f"ISC: {isc_score:.2f}",
                ).add_to(fg_isc)

        fg_isc.add_to(m)

    # ── Capa Infraestructura (transporte) ────────────────────────
    if transit_stops:
        fg_transit = folium.FeatureGroup(name="🚇 Transporte", show=False)

        for stop in transit_stops:
            stop_type = stop.get("type", "other")
            icon_config = TRANSIT_ICONS.get(stop_type, {"icon": "info-sign", "color": "gray", "prefix": "glyphicon"})

            folium.Marker(
                location=[stop.get("lat", 0), stop.get("lng", 0)],
                popup=f"{stop.get('name', '')} ({stop_type})",
                tooltip=stop.get("name", "Parada"),
                icon=folium.Icon(
                    icon=icon_config["icon"],
                    prefix=icon_config["prefix"],
                    color=icon_config["color"],
                ),
            ).add_to(fg_transit)

        fg_transit.add_to(m)

    # ── Layer Control ────────────────────────────────────────────
    folium.LayerControl(collapsed=False).add_to(m)

    # ── Exportar HTML ────────────────────────────────────────────
    return m._repr_html_()


def render_map(map_html: str, height: int = 600) -> None:
    """Renderiza el HTML del mapa en Streamlit."""
    components.html(map_html, height=height, scrolling=False)


def apply_map_commands(
    commands: List[Dict],
    current_state: Dict,
) -> Dict:
    """
    Aplica map_commands del agente IA al estado actual del mapa.
    Retorna un nuevo estado con center, zoom y capas actualizadas.
    """
    state = dict(current_state)

    for cmd in commands:
        action = cmd.get("command", "")
        params = cmd.get("params", {})

        if action == "zoom_to":
            if "lat" in params and "lng" in params:
                state["center_lat"] = params["lat"]
                state["center_lng"] = params["lng"]
            state["zoom"] = params.get("zoom_level", state.get("zoom", 14))

        elif action == "add_layer":
            layer_name = params.get("layer_name", "")
            if layer_name not in state.get("active_layers", []):
                state.setdefault("active_layers", []).append(layer_name)

        elif action == "highlight_zone":
            state["highlight"] = {
                "zone": params.get("zone_name", ""),
                "color": params.get("color", "#3498db"),
                "opacity": params.get("opacity", 0.4),
            }

    return state

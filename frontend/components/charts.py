"""
═══════════════════════════════════════════════════════════════════
Charts — Gráficos demográficos con Plotly
═══════════════════════════════════════════════════════════════════
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional

import plotly.express as px
import plotly.graph_objects as go
import streamlit as st


def render_isc_gauge(isc_score: float, opportunity_level: str) -> None:
    """Renderiza un gauge (velocímetro) con el ISC score."""
    fig = go.Figure(go.Indicator(
        mode="gauge+number+delta",
        value=isc_score,
        title={"text": f"ISC — Oportunidad {opportunity_level}"},
        gauge={
            "axis": {"range": [0, 1.5], "tickwidth": 1},
            "bar": {"color": "darkblue"},
            "steps": [
                {"range": [0, 0.3], "color": "#2ecc71"},
                {"range": [0.3, 0.7], "color": "#f39c12"},
                {"range": [0.7, 1.5], "color": "#e74c3c"},
            ],
            "threshold": {
                "line": {"color": "red", "width": 4},
                "thickness": 0.75,
                "value": isc_score,
            },
        },
    ))
    fig.update_layout(height=250, margin=dict(l=20, r=20, t=50, b=20))
    st.plotly_chart(fig, use_container_width=True)


def render_competitors_chart(competitors: List[Dict]) -> None:
    """Gráfico de barras horizontal con ratings de competidores."""
    if not competitors:
        st.info("No hay datos de competidores para mostrar.")
        return

    names = [c.get("name", "?")[:25] for c in competitors[:15]]
    ratings = [c.get("rating", 0) or 0 for c in competitors[:15]]
    reviews = [c.get("user_ratings_total", 0) or c.get("reviews_count", 0) for c in competitors[:15]]

    fig = px.bar(
        x=ratings, y=names,
        orientation="h",
        labels={"x": "Rating", "y": ""},
        title="Rating de competidores",
        color=ratings,
        color_continuous_scale=["#e74c3c", "#f39c12", "#2ecc71"],
        range_color=[1, 5],
    )
    fig.update_layout(
        height=max(250, len(names) * 30),
        margin=dict(l=10, r=10, t=40, b=20),
        showlegend=False,
    )
    st.plotly_chart(fig, use_container_width=True)


def render_demographics_card(demographics: Dict) -> None:
    """Muestra datos demográficos en métricas de Streamlit."""
    if not demographics:
        return

    col1, col2, col3 = st.columns(3)

    with col1:
        renta = demographics.get("renta_media", 0)
        st.metric("💰 Renta media", f"{renta:,.0f} €")

    with col2:
        densidad = demographics.get("densidad_hab_km2", 0)
        st.metric("👥 Densidad", f"{densidad:,.0f} hab/km²")

    with col3:
        edad = demographics.get("edad_media", 0)
        st.metric("🎂 Edad media", f"{edad:.1f} años")

    if demographics.get("_demo"):
        st.caption("⚠️ Datos simulados — descarga el GeoJSON real del INE para datos precisos.")


def render_sentiment_chart(sentiment: Dict) -> None:
    """Muestra resultados de análisis de sentimiento."""
    if not sentiment:
        return

    score = sentiment.get("sentiment_score", 0)

    # Gauge de sentimiento
    fig = go.Figure(go.Indicator(
        mode="gauge+number",
        value=score,
        title={"text": "Sentimiento reseñas"},
        gauge={
            "axis": {"range": [-1, 1]},
            "bar": {"color": "#3498db"},
            "steps": [
                {"range": [-1, -0.3], "color": "#e74c3c"},
                {"range": [-0.3, 0.3], "color": "#f39c12"},
                {"range": [0.3, 1], "color": "#2ecc71"},
            ],
        },
    ))
    fig.update_layout(height=200, margin=dict(l=20, r=20, t=50, b=20))
    st.plotly_chart(fig, use_container_width=True)

    # Pain points
    pain_points = sentiment.get("pain_points", [])
    if pain_points:
        st.markdown("**🔴 Pain points detectados:**")
        for pp in pain_points:
            st.markdown(f"- {pp}")

    # Oportunidades
    opportunities = sentiment.get("opportunities", [])
    if opportunities:
        st.markdown("**🟢 Oportunidades de diferenciación:**")
        for opp in opportunities:
            st.markdown(f"- {opp}")

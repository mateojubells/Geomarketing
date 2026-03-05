"""
═══════════════════════════════════════════════════════════════════
Chat Panel — Panel conversacional con historial
═══════════════════════════════════════════════════════════════════

Usa st.chat_message y st.chat_input para renderizar una interfaz
de chat fluida dentro de Streamlit.
"""

from __future__ import annotations

from typing import Any, Dict, List

import streamlit as st


def render_chat_panel(api_client) -> Dict[str, Any] | None:
    """
    Renderiza el panel de chat y gestiona la interacción.

    Utiliza st.session_state para mantener el historial entre
    reruns de Streamlit.

    Retorna:
        dict con la última respuesta del agente (reply, map_commands, data_cards)
        o None si no hay mensaje nuevo.
    """
    # ── Inicializar historial ────────────────────────────────────
    if "chat_history" not in st.session_state:
        st.session_state.chat_history = [
            {
                "role": "assistant",
                "content": (
                    "¡Hola! Soy **Ojeador**, tu consultor de geomarketing. 🔍\n\n"
                    "Dime qué tipo de negocio quieres abrir y en qué zona de España, "
                    "y te ayudo a encontrar la mejor ubicación.\n\n"
                    "_Ejemplo: «Quiero abrir una cafetería en el barrio de Gracia, Barcelona»_"
                ),
            }
        ]

    # ── Renderizar historial ─────────────────────────────────────
    for msg in st.session_state.chat_history:
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])

            # Mostrar data cards si existen
            if "data_cards" in msg and msg["data_cards"]:
                cols = st.columns(len(msg["data_cards"]))
                for col, card in zip(cols, msg["data_cards"]):
                    with col:
                        st.metric(
                            label=f"{card.get('icon', '')} {card['title']}",
                            value=card["value"],
                        )

    # ── Input del usuario ────────────────────────────────────────
    user_input = st.chat_input("Pregúntame sobre una zona o tipo de negocio…")

    if user_input:
        # Añadir mensaje del usuario al historial
        st.session_state.chat_history.append({"role": "user", "content": user_input})

        with st.chat_message("user"):
            st.markdown(user_input)

        # Contexto actual del mapa
        map_context = {
            "lat": st.session_state.get("map_center_lat", 40.4168),
            "lng": st.session_state.get("map_center_lng", -3.7038),
            "zoom": st.session_state.get("map_zoom", 13),
        }

        # Llamar al backend
        with st.chat_message("assistant"):
            with st.spinner("Analizando la zona…"):
                response = api_client.chat(
                    message=user_input,
                    session_id=st.session_state.get("session_id", "default"),
                    map_context=map_context,
                )

            reply = response.get("reply", "No he podido procesar tu consulta.")
            data_cards = response.get("data_cards", [])

            st.markdown(reply)

            # Mostrar data cards
            if data_cards:
                cols = st.columns(min(len(data_cards), 3))
                for col, card in zip(cols, data_cards):
                    with col:
                        st.metric(
                            label=f"{card.get('icon', '')} {card['title']}",
                            value=card["value"],
                        )

        # Guardar en historial
        st.session_state.chat_history.append({
            "role": "assistant",
            "content": reply,
            "data_cards": data_cards,
        })

        return response

    return None

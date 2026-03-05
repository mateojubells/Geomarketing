"""
Tool: render_map_command — Genera comandos para actualizar el mapa interactivo.
"""

from __future__ import annotations

import json
import logging

from langchain_core.tools import tool

logger = logging.getLogger("ojeador.tools.render_map_command")


@tool
def generate_map_command(action: str, target: str, zoom_level: int = 14) -> str:
    """
    Genera un comando para actualizar el mapa interactivo del dashboard.

    Args:
        action: Acción a realizar. Una de: "zoom_to", "add_layer", "highlight_zone", "add_markers"
        target: Descripción del objetivo (ej: "Malasaña, Madrid" o "competidores_layer")
        zoom_level: Nivel de zoom del mapa (1-20, por defecto 14)

    Returns:
        JSON con el comando y parámetros para el frontend.
    """
    valid_actions = {"zoom_to", "add_layer", "highlight_zone", "add_markers"}

    if action not in valid_actions:
        return json.dumps({
            "error": f"Acción '{action}' no válida. Usar: {valid_actions}"
        })

    command = {
        "command": action,
        "params": {
            "target": target,
            "zoom_level": max(1, min(20, zoom_level)),
        },
    }

    # Enriquecer parámetros según la acción
    if action == "zoom_to":
        # Intentar geocodificar si target parece una dirección
        try:
            from backend.config import settings
            from backend.services.google_places import GooglePlacesService

            svc = GooglePlacesService(api_key=settings.google_maps_api_key)
            coords = svc.geocode_address(target)
            command["params"]["lat"] = coords.lat
            command["params"]["lng"] = coords.lng
            command["params"]["resolved_address"] = coords.formatted_address
        except Exception:
            # Si no se puede geocodificar, enviar solo el nombre
            pass

    elif action == "add_layer":
        command["params"]["layer_name"] = target

    elif action == "highlight_zone":
        command["params"]["zone_name"] = target
        command["params"]["color"] = "#3498db"
        command["params"]["opacity"] = 0.4

    logger.info("Map command generado: %s → %s", action, target)
    return json.dumps(command, ensure_ascii=False, indent=2)

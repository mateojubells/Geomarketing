"""
═══════════════════════════════════════════════════════════════════
OSM Data Service — Consultas a OpenStreetMap vía Overpass API
═══════════════════════════════════════════════════════════════════

Extrae infraestructura de transporte público (metro, bus, cercanías)
y otros POIs de interés para el análisis de geomarketing.

Se usa la Overpass API pública (no requiere API key).
Límite: ~10.000 peticiones/día — suficiente para un MVP.
"""

from __future__ import annotations

import logging
from typing import Dict, List, Optional

import requests

logger = logging.getLogger("ojeador.osm_data")

# Endpoint público de Overpass API
OVERPASS_URL = "https://overpass-api.de/api/interpreter"

# Timeout en segundos para queries Overpass
OVERPASS_TIMEOUT = 30


class OSMDataService:
    """Consultas a OpenStreetMap vía Overpass API."""

    def __init__(self) -> None:
        self._session = requests.Session()
        self._session.headers.update({"User-Agent": "OjeadorLocal/1.0"})

    # ═══════════════════════════════════════
    # Transporte público en un radio
    # ═══════════════════════════════════════
    def get_transit_stops(
        self, lat: float, lng: float, radius_m: int = 500
    ) -> List[Dict]:
        """
        Obtiene paradas de transporte público (metro, bus, cercanías)
        en un radio alrededor de un punto.

        Retorna lista de dicts con: name, type (metro/bus/train), lat, lng
        """
        # Query Overpass: nodos con highway=bus_stop o station=subway/railway
        query = f"""
        [out:json][timeout:{OVERPASS_TIMEOUT}];
        (
          node["highway"="bus_stop"](around:{radius_m},{lat},{lng});
          node["railway"="station"](around:{radius_m},{lat},{lng});
          node["railway"="halt"](around:{radius_m},{lat},{lng});
          node["station"="subway"](around:{radius_m},{lat},{lng});
          node["railway"="tram_stop"](around:{radius_m},{lat},{lng});
        );
        out body;
        """

        try:
            response = self._session.post(
                OVERPASS_URL, data={"data": query}, timeout=OVERPASS_TIMEOUT + 5
            )
            response.raise_for_status()
            data = response.json()
        except (requests.RequestException, ValueError) as e:
            logger.error("Error consultando Overpass API: %s", e)
            return []

        stops = []
        for element in data.get("elements", []):
            tags = element.get("tags", {})
            stop_type = self._classify_stop(tags)
            stops.append({
                "name": tags.get("name", "Sin nombre"),
                "type": stop_type,
                "lat": element.get("lat", 0),
                "lng": element.get("lon", 0),
                "operator": tags.get("operator", ""),
            })

        logger.info(
            "OSM transit: %d paradas encontradas en radio %dm de (%.4f, %.4f)",
            len(stops), radius_m, lat, lng,
        )
        return stops

    # ═══════════════════════════════════════
    # Amenities genéricos en un área
    # ═══════════════════════════════════════
    def get_amenities(
        self, lat: float, lng: float, radius_m: int = 500,
        amenity_type: Optional[str] = None,
    ) -> List[Dict]:
        """
        Obtiene amenities de OSM en un radio.

        amenity_type puede ser: "school", "hospital", "parking",
        "bank", "pharmacy", etc. Si es None, trae todos.
        """
        if amenity_type:
            filter_str = f'["amenity"="{amenity_type}"]'
        else:
            filter_str = '["amenity"]'

        query = f"""
        [out:json][timeout:{OVERPASS_TIMEOUT}];
        node{filter_str}(around:{radius_m},{lat},{lng});
        out body;
        """

        try:
            response = self._session.post(
                OVERPASS_URL, data={"data": query}, timeout=OVERPASS_TIMEOUT + 5
            )
            response.raise_for_status()
            data = response.json()
        except (requests.RequestException, ValueError) as e:
            logger.error("Error consultando Overpass API (amenities): %s", e)
            return []

        amenities = []
        for el in data.get("elements", []):
            tags = el.get("tags", {})
            amenities.append({
                "name": tags.get("name", "Sin nombre"),
                "amenity": tags.get("amenity", "unknown"),
                "lat": el.get("lat", 0),
                "lng": el.get("lon", 0),
            })

        logger.info("OSM amenities: %d encontrados (tipo=%s)", len(amenities), amenity_type)
        return amenities

    # ─────────────────────────────────────────
    # Helpers
    # ─────────────────────────────────────────
    @staticmethod
    def _classify_stop(tags: dict) -> str:
        """Clasifica una parada de transporte público por sus tags OSM."""
        if tags.get("station") == "subway" or tags.get("railway") == "subway":
            return "metro"
        if tags.get("railway") in ("station", "halt"):
            return "train"
        if tags.get("railway") == "tram_stop":
            return "tram"
        if tags.get("highway") == "bus_stop":
            return "bus"
        return "other"

"""
Tool: search_competitors — Busca negocios competidores en una zona.
"""

from __future__ import annotations

import json
import logging
from typing import Optional

from langchain_core.tools import tool

logger = logging.getLogger("ojeador.tools.search_competitors")


@tool
def search_competitors(
    city: str,
    neighborhood: str,
    business_type: str,
    radius_m: int = 500,
) -> str:
    """
    Busca negocios competidores en una zona de España.

    Args:
        city: Ciudad española (ej: "Madrid", "Barcelona")
        neighborhood: Barrio o zona (ej: "Malasaña", "Gracia")
        business_type: Tipo de negocio (ej: "restaurant", "cafe", "gym", "bakery")
        radius_m: Radio de búsqueda en metros (por defecto 500)

    Returns:
        JSON con lista de competidores encontrados y score de saturación.
    """
    from backend.config import settings
    from backend.services.google_places import GooglePlacesService
    from backend.services.ine_data import INEDataService
    from backend.services.isc_calculator import calculate_isc
    from backend.models.db import SessionLocal

    db = None
    try:
        # Crear sesión de base de datos
        db = SessionLocal()
        
        places_svc = GooglePlacesService(api_key=settings.google_maps_api_key)
        ine_svc = INEDataService(db=db)

        # 1. Geocodificar la dirección
        address = f"{neighborhood}, {city}, España"
        coords = places_svc.geocode_address(address)

        # 2. Buscar competidores
        competitors = places_svc.search_nearby_competitors(
            lat=coords.lat, lng=coords.lng,
            radius_m=radius_m,
            business_type=business_type,
        )

        # 3. Obtener demografía
        demographics = ine_svc.get_demographics(coords.lat, coords.lng)

        # 4. Calcular ISC
        isc = calculate_isc(
            num_competitors=len(competitors),
            population_density=demographics.get("densidad_hab_km2", 0),
            mean_income=demographics.get("renta_media", 0),
            radius_km=radius_m / 1000,
        )

        # Resumen de competidores (top 10 por rating)
        sorted_competitors = sorted(
            competitors, key=lambda p: p.rating or 0, reverse=True
        )[:10]

        result = {
            "total_competitors": len(competitors),
            "search_center": {"lat": coords.lat, "lng": coords.lng},
            "address_resolved": coords.formatted_address,
            "radius_m": radius_m,
            "isc": isc,
            "demographics": demographics,
            "top_competitors": [
                {
                    "name": p.name,
                    "rating": p.rating,
                    "reviews_count": p.user_ratings_total,
                    "price_level": p.price_level,
                    "place_id": p.place_id,
                }
                for p in sorted_competitors
            ],
        }

        return json.dumps(result, ensure_ascii=False, indent=2)

    except Exception as e:
        logger.error("Error en search_competitors: %s", e)
        return json.dumps({"error": str(e)}, ensure_ascii=False)
    
    finally:
        # Cerrar la sesión de base de datos
        if db is not None:
            db.close()

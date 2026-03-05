"""
Tool: get_demographics — Obtiene datos demográficos de una ubicación.
"""

from __future__ import annotations

import json
import logging

from langchain_core.tools import tool

logger = logging.getLogger("ojeador.tools.get_demographics")


@tool
def get_demographics(lat: float, lng: float) -> str:
    """
    Obtiene datos demográficos de la sección censal en una ubicación.

    Args:
        lat: Latitud del punto (WGS-84)
        lng: Longitud del punto (WGS-84)

    Returns:
        JSON con renta_media, edad_media, densidad_hab_km2 y sección censal.
        Fuente: INE Atlas de Renta de los Hogares 2021.
    """
    from backend.config import settings
    from backend.services.ine_data import INEDataService
    from backend.models.db import SessionLocal

    db = None
    try:
        db = SessionLocal()
        ine_svc = INEDataService(db=db)
        demographics = ine_svc.get_demographics(lat, lng)

        return json.dumps(demographics, ensure_ascii=False, indent=2)

    except Exception as e:
        logger.error("Error en get_demographics: %s", e)
        return json.dumps({"error": str(e)}, ensure_ascii=False)
    
    finally:
        if db is not None:
            db.close()

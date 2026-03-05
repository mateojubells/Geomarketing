"""
Router: Places — Endpoints de búsqueda de competidores y geocodificación.
"""

from __future__ import annotations

from fastapi import APIRouter, HTTPException

from backend.config import settings
from backend.models.schemas import (
    Coordinates,
    Place,
    PlacesSearchRequest,
    PlacesSearchResponse,
)
from backend.services.google_places import GooglePlacesService
from backend.services.isc_calculator import calculate_isc
from backend.services.ine_data import INEDataService

router = APIRouter(prefix="/api/places", tags=["places"])

# ── Instancias singleton de servicios ────────────────────────────
_places_service: GooglePlacesService | None = None
_ine_service: INEDataService | None = None


def _get_places_service() -> GooglePlacesService:
    global _places_service
    if _places_service is None:
        _places_service = GooglePlacesService(api_key=settings.google_maps_api_key)
    return _places_service


def _get_ine_service() -> INEDataService:
    global _ine_service
    if _ine_service is None:
        try:
            from backend.models.db import SessionLocal
            db = SessionLocal()
            _ine_service = INEDataService(db=db)
        except Exception:
            _ine_service = None
    return _ine_service


# ═══════════════════════════════════════════
# POST /api/places/search
# ═══════════════════════════════════════════
@router.post("/search", response_model=PlacesSearchResponse)
async def search_places(req: PlacesSearchRequest):
    """
    Busca competidores en un radio y calcula el ISC de la zona.
    Devuelve la lista de lugares + score de saturación.
    """
    try:
        svc = _get_places_service()
        ine = _get_ine_service()

        # Buscar competidores
        places = svc.search_nearby_competitors(
            lat=req.lat, lng=req.lng,
            radius_m=req.radius_m,
            business_type=req.business_type,
        )

        # Obtener datos demográficos para calcular ISC (con fallback)
        demographics = {}
        if ine:
            try:
                demographics = ine.get_demographics(req.lat, req.lng)
            except Exception:
                demographics = {}

        isc_result = calculate_isc(
            num_competitors=len(places),
            population_density=demographics.get("densidad_hab_km2", 0),
            mean_income=demographics.get("renta_media", 0),
            radius_km=req.radius_m / 1000,
        )

        return PlacesSearchResponse(
            places=places,
            isc_score=isc_result["isc_score"],
            isc_detail=isc_result,
        )

    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error en búsqueda: {e}")


# ═══════════════════════════════════════════
# GET /api/places/geocode
# ═══════════════════════════════════════════
@router.get("/geocode", response_model=Coordinates)
async def geocode(address: str):
    """Convierte una dirección en texto a coordenadas."""
    try:
        svc = _get_places_service()
        return svc.geocode_address(address)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))

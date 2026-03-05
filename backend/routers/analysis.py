"""
Router: Analysis — Endpoints de demografía e ISC.
Utiliza PostGIS queries en Supabase para datos de secciones censales.
"""

from __future__ import annotations

from fastapi import APIRouter, HTTPException, Depends
from sqlalchemy.orm import Session

from backend.config import settings
from backend.models.db import get_db
from backend.services.ine_data import INEDataService
from backend.services.isc_calculator import calculate_isc

router = APIRouter(prefix="/api", tags=["analysis"])


# ═══════════════════════════════════════════
# GET /api/demographics/{lat}/{lng}
# ═══════════════════════════════════════════
@router.get("/demographics/{lat}/{lng}")
async def get_demographics(
    lat: float, 
    lng: float,
    radius_km: float = 5.0,
    db: Session = Depends(get_db)
):
    """
    Devuelve datos demográficos de la sección censal que contiene el punto.
    Utiliza PostGIS queries desde Supabase.
    
    Args:
        lat: Latitud (WGS84)
        lng: Longitud (WGS84)
        radius_km: Radio opcional para agregar secciones (default: 5km)
    
    Returns:
        Información de la sección censal + geometría GeoJSON
    """
    try:
        ine = INEDataService(db)
        demographics = ine.get_demographics(lat, lng, radius_km=radius_km)
        
        if demographics.get("error"):
            raise HTTPException(
                status_code=404,
                detail=f"No section found at ({lat}, {lng})"
            )
        
        return demographics
    
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error retrieving demographics: {str(e)}")


# ═══════════════════════════════════════════
# GET /api/sections/{lat}/{lng}
# ═══════════════════════════════════════════
@router.get("/sections/{lat}/{lng}")
async def get_section(
    lat: float,
    lng: float,
    db: Session = Depends(get_db)
):
    """
    Retorna la sección censal exacta que contiene el punto.
    
    Returns:
        Sección censal con geometría GeoJSON
    """
    try:
        ine = INEDataService(db)
        section = ine.get_section_by_point(lat, lng)
        
        if not section:
            raise HTTPException(
                status_code=404,
                detail=f"No section found at ({lat}, {lng})"
            )
        
        return section
    
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error retrieving section: {str(e)}")


# ═══════════════════════════════════════════
# GET /api/sections/nearby/{lat}/{lng}
# ═══════════════════════════════════════════
@router.get("/sections/nearby/{lat}/{lng}")
async def get_nearby_sections(
    lat: float,
    lng: float,
    radius_km: float = 5.0,
    db: Session = Depends(get_db)
):
    """
    Retorna todas las secciones censales dentro de un radio.
    
    Args:
        lat: Latitud del centro
        lng: Longitud del centro
        radius_km: Radio en kilómetros (default: 5)
    
    Returns:
        Lista de secciones con geometrías GeoJSON
    """
    try:
        ine = INEDataService(db)
        sections = ine.get_sections_in_radius(lat, lng, radius_km=radius_km)
        
        return {
            "center": {"lat": lat, "lng": lng},
            "radius_km": radius_km,
            "count": len(sections),
            "sections": sections
        }
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error retrieving nearby sections: {str(e)}")


# ═══════════════════════════════════════════
# GET /api/statistics
# ═══════════════════════════════════════════
@router.get("/statistics")
async def get_statistics(db: Session = Depends(get_db)):
    """
    Retorna estadísticas globales de los datos cargados.
    
    Returns:
        Información sobre secciones, municipios, provincias, etc.
    """
    try:
        ine = INEDataService(db)
        stats = ine.get_statistics()
        total = ine.get_total_sections()
        
        return {
            "status": "operational",
            "total_sections_loaded": total,
            **stats
        }
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error retrieving statistics: {str(e)}")


# ═══════════════════════════════════════════
# POST /api/isc/calculate
# ═══════════════════════════════════════════
@router.post("/isc/calculate")
async def compute_isc(
    num_competitors: int,
    population_density: float,
    mean_income: float,
    radius_km: float = 0.5,
):
    """
    Calcula el ISC (Índice de Saturación Competitiva) con parámetros numéricos.
    
    Args:
        num_competitors: Número de competidores en la zona
        population_density: Densidad de población (hab/km²)
        mean_income: Renta media de la zona
        radius_km: Radio de análisis en km
    
    Returns:
        Puntuación ISC y detalles del cálculo
    """
    try:
        result = calculate_isc(
            num_competitors=num_competitors,
            population_density=population_density,
            mean_income=mean_income,
            radius_km=radius_km,
        )
        return result
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error calculating ISC: {str(e)}")

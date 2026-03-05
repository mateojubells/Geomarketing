"""
═══════════════════════════════════════════════════════════════════
INE Data Service — Consultas PostGIS en Supabase
═══════════════════════════════════════════════════════════════════

Utilizará PostGIS queries directamente en la tabla ine_secciones.
Las geometrías están almacenadas en SRID 4326 (WGS84).
Se usan índices GIST para optimizar queries espaciales.
"""

import logging
from typing import Optional, List, Dict
from sqlalchemy.orm import Session
from sqlalchemy import text
import json

logger = logging.getLogger("ojeador.ine_data")


class INEDataService:
    """
    Servicio de consulta de datos demográficos del INE usando PostGIS.
    Accede a la tabla ine_secciones en Supabase.
    """

    def __init__(self, db: Session) -> None:
        """Inicializa con una sesión SQLAlchemy."""
        self.db = db

    # ─────────────────────────────────────────
    # Consultas Espaciales
    # ─────────────────────────────────────────

    def get_section_by_point(self, lat: float, lng: float) -> Optional[Dict]:
        """
        Retorna la sección censal que contiene el punto (lat, lng).
        
        Args:
            lat: Latitud en WGS84
            lng: Longitud en WGS84
            
        Returns:
            Dict con datos de la sección o None si no existe
        """
        try:
            query = text("""
                SELECT 
                    id,
                    seccion_censal,
                    municipio,
                    provincia,
                    comunidad_autonoma,
                    ST_AsGeoJSON(geometry) as geometry
                FROM ine_secciones
                WHERE ST_Contains(geometry, ST_GeomFromText('POINT(:lng :lat)', 4326))
                LIMIT 1
            """)
            
            result = self.db.execute(
                query,
                {"lat": lat, "lng": lng}
            ).fetchone()
            
            if result:
                return {
                    "id": result[0],
                    "seccion_censal": result[1],
                    "municipio": result[2],
                    "provincia": result[3],
                    "comunidad_autonoma": result[4],
                    "geometry": json.loads(result[5]) if result[5] else None
                }
            return None
            
        except Exception as e:
            logger.error(f"Error en get_section_by_point: {e}")
            return None

    def get_sections_by_bounds(
        self,
        min_lat: float,
        min_lng: float,
        max_lat: float,
        max_lng: float
    ) -> List[Dict]:
        """
        Retorna todas las secciones que intersectan con el bounding box.
        
        Args:
            min_lat, min_lng: Esquina inferior izquierda
            max_lat, max_lng: Esquina superior derecha
            
        Returns:
            Lista de dicts con secciones que intersectan
        """
        try:
            query = text("""
                SELECT 
                    id,
                    seccion_censal,
                    municipio,
                    provincia,
                    comunidad_autonoma,
                    ST_AsGeoJSON(geometry) as geometry
                FROM ine_secciones
                WHERE ST_Intersects(
                    geometry,
                    ST_GeomFromText(
                        'POLYGON((:min_lng :min_lat, :max_lng :min_lat, :max_lng :max_lat, :min_lng :max_lat, :min_lng :min_lat))',
                        4326
                    )
                )
                LIMIT 1000
            """)
            
            results = self.db.execute(
                query,
                {
                    "min_lat": min_lat,
                    "min_lng": min_lng,
                    "max_lat": max_lat,
                    "max_lng": max_lng
                }
            ).fetchall()
            
            sections = []
            for row in results:
                sections.append({
                    "id": row[0],
                    "seccion_censal": row[1],
                    "municipio": row[2],
                    "provincia": row[3],
                    "comunidad_autonoma": row[4],
                    "geometry": json.loads(row[5]) if row[5] else None
                })
            return sections
            
        except Exception as e:
            logger.error(f"Error en get_sections_by_bounds: {e}")
            return []

    def get_sections_in_radius(
        self,
        lat: float,
        lng: float,
        radius_km: float = 5
    ) -> List[Dict]:
        """
        Retorna secciones dentro de un radio (en km) desde un punto.
        
        Args:
            lat: Latitud del centro
            lng: Longitud del centro
            radius_km: Radio en kilómetros
            
        Returns:
            Lista de secciones en el radio
        """
        try:
            # ST_DWithin requiere distancia en unidades de referencia (grados aprox)
            # 1 grado ≈ 111 km, así que convertimos km a grados
            radius_degrees = radius_km / 111.0
            
            query = text("""
                SELECT 
                    id,
                    seccion_censal,
                    municipio,
                    provincia,
                    comunidad_autonoma,
                    ST_Distance(geometry, ST_GeomFromText('POINT(:lng :lat)', 4326)) * 111 as distance_km,
                    ST_AsGeoJSON(geometry) as geometry
                FROM ine_secciones
                WHERE ST_DWithin(
                    geometry,
                    ST_GeomFromText('POINT(:lng :lat)', 4326),
                    :radius_deg
                )
                ORDER BY distance_km
                LIMIT 100
            """)
            
            results = self.db.execute(
                query,
                {
                    "lat": lat,
                    "lng": lng,
                    "radius_deg": radius_degrees
                }
            ).fetchall()
            
            sections = []
            for row in results:
                sections.append({
                    "id": row[0],
                    "seccion_censal": row[1],
                    "municipio": row[2],
                    "provincia": row[3],
                    "comunidad_autonoma": row[4],
                    "distance_km": float(row[5]) if row[5] else None,
                    "geometry": json.loads(row[6]) if row[6] else None
                })
            return sections
            
        except Exception as e:
            logger.error(f"Error en get_sections_in_radius: {e}")
            return []

    def get_demographics(self, lat: float, lng: float, radius_km: float = 5) -> Dict:
        """
        Retorna estadísticas demográficas agregadas de secciones en un radio.
        
        Args:
            lat: Latitud
            lng: Longitud
            radius_km: Radio en km para agregar datos
            
        Returns:
            Dict con estadísticas: poblacion_media, municipio, provincia, etc.
        """
        # Primero obtener la sección del punto exacto
        section = self.get_section_by_point(lat, lng)
        if not section:
            return self._empty_demographics(lat, lng)
        
        # Si quisieras agregar datos de un radio, descomentar:
        # sections_in_radius = self.get_sections_in_radius(lat, lng, radius_km)
        
        return {
            "seccion_censal": section.get("seccion_censal"),
            "municipio": section.get("municipio"),
            "provincia": section.get("provincia"),
            "comunidad_autonoma": section.get("comunidad_autonoma"),
            "lat": lat,
            "lng": lng,
            "geometry": section.get("geometry"),
            "source": "PostGIS/Supabase"
        }

    # ─────────────────────────────────────────
    # Helper methods
    # ─────────────────────────────────────────

    def _empty_demographics(self, lat: float, lng: float) -> Dict:
        """Retorna dict vacío cuando no hay datos."""
        return {
            "seccion_censal": None,
            "municipio": None,
            "provincia": None,
            "comunidad_autonoma": None,
            "lat": lat,
            "lng": lng,
            "error": "No section found at this location"
        }

    def get_total_sections(self) -> int:
        """Retorna el total de secciones cargadas en la BD."""
        try:
            query = text("SELECT COUNT(*) FROM ine_secciones")
            result = self.db.execute(query).scalar()
            return result or 0
        except Exception as e:
            logger.error(f"Error en get_total_sections: {e}")
            return 0

    def get_statistics(self) -> Dict:
        """Retorna estadísticas globales de los datos cargados."""
        try:
            query = text("""
                SELECT 
                    COUNT(*) as total_sections,
                    COUNT(DISTINCT municipio) as municipios,
                    COUNT(DISTINCT provincia) as provincias,
                    COUNT(DISTINCT comunidad_autonoma) as ccaa
                FROM ine_secciones
            """)
            row = self.db.execute(query).fetchone()
            if row:
                return {
                    "total_sections": row[0],
                    "municipios": row[1],
                    "provincias": row[2],
                    "ccaa": row[3]
                }
            return {}
        except Exception as e:
            logger.error(f"Error en get_statistics: {e}")
            return {}

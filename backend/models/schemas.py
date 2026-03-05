"""
Modelos Pydantic compartidos por toda la aplicación.
Cada esquema refleja una entidad del dominio de geomarketing.
"""

from __future__ import annotations

from enum import Enum
from typing import List, Optional

from pydantic import BaseModel, Field


# ═══════════════════════════════════════════
# Coordenadas y geometría básica
# ═══════════════════════════════════════════

class Coordinates(BaseModel):
    """Par latitud/longitud con dirección opcional."""
    lat: float = Field(..., ge=-90, le=90, description="Latitud WGS-84")
    lng: float = Field(..., ge=-180, le=180, description="Longitud WGS-84")
    formatted_address: Optional[str] = None


# ═══════════════════════════════════════════
# Google Places
# ═══════════════════════════════════════════

class Place(BaseModel):
    """Resultado resumido de una búsqueda nearby en Google Places."""
    place_id: str
    name: str
    lat: float
    lng: float
    rating: Optional[float] = None
    user_ratings_total: Optional[int] = 0
    price_level: Optional[int] = None
    types: List[str] = Field(default_factory=list)
    vicinity: Optional[str] = None


class Review(BaseModel):
    """Reseña individual de un lugar."""
    author_name: str = ""
    rating: int = 0
    text: str = ""
    relative_time_description: str = ""


class PlaceDetails(BaseModel):
    """Datos extendidos de un lugar obtenidos vía Place Details API."""
    place_id: str
    name: str
    reviews: List[Review] = Field(default_factory=list, max_length=5)
    opening_hours: Optional[List[str]] = None       # horarios formateados
    website: Optional[str] = None
    formatted_phone_number: Optional[str] = None
    formatted_address: Optional[str] = None


# ═══════════════════════════════════════════
# Demografía INE
# ═══════════════════════════════════════════

class Demographics(BaseModel):
    """Datos demográficos de una sección censal del INE."""
    seccion_censal: str = Field(..., description="Código de sección censal INE")
    renta_media: float = Field(..., description="Renta media anual en €")
    edad_media: Optional[float] = Field(None, description="Edad media de la sección")
    densidad_hab_km2: float = Field(..., description="Habitantes / km²")
    poblacion: Optional[int] = None


# ═══════════════════════════════════════════
# ISC — Índice de Saturación Comercial
# ═══════════════════════════════════════════

class OpportunityLevel(str, Enum):
    ALTA = "ALTA"
    MEDIA = "MEDIA"
    BAJA = "BAJA"


class ISCResult(BaseModel):
    """Resultado del cálculo del Índice de Saturación Comercial."""
    isc_score: float = Field(..., description="0→oportunidad máxima, >1→saturado")
    opportunity_level: OpportunityLevel
    color_hex: str = Field(..., description="Color para heatmap (#rrggbb)")
    interpretation: str = Field(..., description="Explicación legible del resultado")


# ═══════════════════════════════════════════
# Sentiment — Análisis de reseñas
# ═══════════════════════════════════════════

class SentimentResult(BaseModel):
    """Resultado del análisis de sentimiento de reseñas de competidores."""
    pain_points: List[str] = Field(default_factory=list)
    opportunities: List[str] = Field(default_factory=list)
    sentiment_score: float = Field(0.0, ge=-1.0, le=1.0)
    summary: Optional[str] = None


# ═══════════════════════════════════════════
# Mapa — Comandos que el agente IA envía al frontend
# ═══════════════════════════════════════════

class MapCommandType(str, Enum):
    ZOOM_TO = "zoom_to"
    ADD_LAYER = "add_layer"
    HIGHLIGHT_ZONE = "highlight_zone"
    ADD_MARKERS = "add_markers"


class MapCommand(BaseModel):
    """Instrucción para que el frontend actualice el mapa."""
    command: MapCommandType
    params: dict = Field(default_factory=dict)


# ═══════════════════════════════════════════
# Chat — Request / Response
# ═══════════════════════════════════════════

class ChatRequest(BaseModel):
    message: str
    session_id: str = "default"
    map_context: Optional[dict] = None   # {lat, lng, zoom}


class DataCard(BaseModel):
    """Tarjeta de datos que el chat puede inyectar junto a su respuesta."""
    title: str
    value: str
    icon: Optional[str] = None


class ChatResponse(BaseModel):
    reply: str
    map_commands: List[MapCommand] = Field(default_factory=list)
    data_cards: List[DataCard] = Field(default_factory=list)


# ═══════════════════════════════════════════
# Places Search — Request / Response
# ═══════════════════════════════════════════

class PlacesSearchRequest(BaseModel):
    lat: float
    lng: float
    radius_m: int = Field(500, gt=0, le=50000)
    business_type: str


class PlacesSearchResponse(BaseModel):
    places: List[Place]
    isc_score: Optional[float] = None
    isc_detail: Optional[dict] = None


# ═══════════════════════════════════════════
# Sentiment Analyze — Request
# ═══════════════════════════════════════════

class SentimentRequest(BaseModel):
    place_ids: List[str] = Field(..., min_length=1, max_length=20)

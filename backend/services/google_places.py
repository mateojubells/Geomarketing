"""
═══════════════════════════════════════════════════════════════════
Google Places Service — Wrapper sobre el SDK googlemaps para
búsquedas de competidores, detalles de locales y geocodificación.
═══════════════════════════════════════════════════════════════════

Decisiones técnicas:
- Se usa el SDK oficial `googlemaps` en vez de requests crudos porque
  maneja automáticamente paginación, firma y serialización.
- Cache en memoria (dict) para evitar llamadas duplicadas dentro de
  la misma sesión. En producción se sustituye por Redis.
- Retry con backoff exponencial para manejar errores 429 (rate limit)
  y errores transitorios de red.
- El grid de búsqueda en polígono usa celdas de ~500 m para respetar
  el radio máximo eficaz de la API Nearby Search.
"""

from __future__ import annotations

import hashlib
import json
import logging
import math
import time
from typing import Dict, List, Optional, Tuple

import googlemaps
from googlemaps.exceptions import ApiError, TransportError

# ── Modelos de dominio ───────────────────────────────────────────
# Importamos los schemas Pydantic compartidos.
from backend.models.schemas import Coordinates, Place, PlaceDetails, Review

# ── Logging ──────────────────────────────────────────────────────
logger = logging.getLogger("ojeador.google_places")
logger.setLevel(logging.DEBUG)
if not logger.handlers:
    handler = logging.StreamHandler()
    handler.setFormatter(
        logging.Formatter("[%(asctime)s] %(name)s %(levelname)s — %(message)s")
    )
    logger.addHandler(handler)


# ═══════════════════════════════════════════
# Constantes
# ═══════════════════════════════════════════

# Radio máximo recomendado para Places Nearby (en metros)
MAX_NEARBY_RADIUS = 50_000

# Tamaño de celda para cubrir polígonos (en metros)
GRID_CELL_SIZE_M = 500

# Máximo de reintentos ante errores transitorios / 429
MAX_RETRIES = 4

# Factor de backoff exponencial (seg)
BACKOFF_BASE = 1.5

# Radio de la Tierra en metros (para conversiones grados ↔ metros)
EARTH_RADIUS_M = 6_371_000


# ═══════════════════════════════════════════
# Utilidades geométricas
# ═══════════════════════════════════════════

def _meters_to_degrees_lat(meters: float) -> float:
    """Convierte metros a grados de latitud (aprox constante en cualquier parte)."""
    return meters / 111_320


def _meters_to_degrees_lng(meters: float, lat: float) -> float:
    """Convierte metros a grados de longitud en una latitud dada."""
    return meters / (111_320 * math.cos(math.radians(lat)))


def _bounding_box(polygon: List[Tuple[float, float]]) -> Tuple[float, float, float, float]:
    """Devuelve (min_lat, min_lng, max_lat, max_lng) del polígono."""
    lats = [p[0] for p in polygon]
    lngs = [p[1] for p in polygon]
    return min(lats), min(lngs), max(lats), max(lngs)


def _point_in_polygon(lat: float, lng: float, polygon: List[Tuple[float, float]]) -> bool:
    """Ray-casting para saber si un punto está dentro de un polígono."""
    n = len(polygon)
    inside = False
    j = n - 1
    for i in range(n):
        yi, xi = polygon[i]
        yj, xj = polygon[j]
        if ((yi > lng) != (yj > lng)) and (lat < (xj - xi) * (lng - yi) / (yj - yi) + xi):
            inside = not inside
        j = i
    return inside


# ═══════════════════════════════════════════
# Cache en memoria (por sesión)
# ═══════════════════════════════════════════

class InMemoryCache:
    """
    Cache sencillo basado en dict para evitar llamadas duplicadas
    durante la misma sesión del servidor.

    En producción se reemplaza por Redis usando REDIS_URL.
    La clave es un hash SHA-256 de los parámetros serializados.
    """

    def __init__(self) -> None:
        self._store: Dict[str, object] = {}
        self._hits = 0
        self._misses = 0

    @staticmethod
    def _make_key(prefix: str, params: dict) -> str:
        raw = f"{prefix}:{json.dumps(params, sort_keys=True)}"
        return hashlib.sha256(raw.encode()).hexdigest()

    def get(self, prefix: str, params: dict) -> Optional[object]:
        key = self._make_key(prefix, params)
        val = self._store.get(key)
        if val is not None:
            self._hits += 1
            logger.debug("Cache HIT  [%s] (hits=%d)", prefix, self._hits)
        else:
            self._misses += 1
            logger.debug("Cache MISS [%s] (misses=%d)", prefix, self._misses)
        return val

    def set(self, prefix: str, params: dict, value: object) -> None:
        key = self._make_key(prefix, params)
        self._store[key] = value

    @property
    def stats(self) -> dict:
        return {"hits": self._hits, "misses": self._misses, "entries": len(self._store)}


# ═══════════════════════════════════════════
# GooglePlacesService — Clase principal
# ═══════════════════════════════════════════

class GooglePlacesService:
    """
    Encapsula toda la interacción con Google Maps Platform.
    Una instancia por vida del servidor FastAPI (singleton recomendado).
    """

    def __init__(self, api_key: str) -> None:
        if not api_key:
            raise ValueError("Se requiere GOOGLE_MAPS_API_KEY. Revisa tu archivo .env")
        self._client = googlemaps.Client(key=api_key)
        self._cache = InMemoryCache()
        # Contador estimado de créditos consumidos (referencia: Places Nearby = 0.032 USD)
        self._api_calls = 0
        logger.info("GooglePlacesService inicializado correctamente.")

    # ─────────────────────────────────────────
    # Método interno: retry con backoff
    # ─────────────────────────────────────────
    def _call_with_retry(self, fn, *args, **kwargs):
        """
        Ejecuta `fn` con reintentos ante errores transitorios (429, 500, red).
        Aplica backoff exponencial: 1.5s → 2.25s → 3.375s → 5.06s
        """
        last_error = None
        for attempt in range(1, MAX_RETRIES + 1):
            try:
                result = fn(*args, **kwargs)
                self._api_calls += 1
                logger.info(
                    "API call #%d exitosa (intento %d): %s",
                    self._api_calls, attempt, fn.__name__,
                )
                return result
            except (ApiError, TransportError) as exc:
                last_error = exc
                wait = BACKOFF_BASE ** attempt
                logger.warning(
                    "Error en %s (intento %d/%d): %s — reintentando en %.1fs",
                    fn.__name__, attempt, MAX_RETRIES, exc, wait,
                )
                time.sleep(wait)
        # Si agotamos los reintentos, lanzamos el último error
        raise RuntimeError(
            f"Agotados {MAX_RETRIES} reintentos para {fn.__name__}: {last_error}"
        ) from last_error

    # ═══════════════════════════════════════
    # 1. search_nearby_competitors
    # ═══════════════════════════════════════
    def search_nearby_competitors(
        self,
        lat: float,
        lng: float,
        radius_m: int,
        business_type: str,
    ) -> List[Place]:
        """
        Busca competidores cercanos usando Places Nearby Search.

        Parámetros:
            lat, lng     — Centro de búsqueda (WGS-84)
            radius_m     — Radio en metros (máx 50 000)
            business_type — Tipo de negocio (ej: "restaurant", "cafe", "gym")

        Retorna:
            Lista de Place con los campos resumidos de cada resultado.

        Notas técnicas:
        - `type` se pasa como tipo de establecimiento de Google y `keyword`
          como búsqueda textual adicional para mayor precisión.
        - La API devuelve máx 20 resultados por página; aquí iteramos las
          hasta 3 páginas (60 máx) usando next_page_token.
        """
        if radius_m > MAX_NEARBY_RADIUS:
            radius_m = MAX_NEARBY_RADIUS
            logger.warning("Radio recortado a %d m (máximo permitido).", MAX_NEARBY_RADIUS)

        # ── Cache check ──
        cache_params = {
            "lat": round(lat, 5), "lng": round(lng, 5),
            "radius_m": radius_m, "type": business_type,
        }
        cached = self._cache.get("nearby", cache_params)
        if cached is not None:
            return cached  # type: ignore[return-value]

        # ── Llamada paginada ──
        all_results: List[dict] = []
        location = (lat, lng)

        response = self._call_with_retry(
            self._client.places_nearby,
            location=location,
            radius=radius_m,
            type=business_type,
            keyword=business_type,
        )
        all_results.extend(response.get("results", []))

        # Páginas adicionales (la API permite hasta 3 páginas × 20 = 60 resultados)
        while "next_page_token" in response and len(all_results) < 60:
            # Google exige ~2 s entre solicitudes con page_token
            time.sleep(2)
            response = self._call_with_retry(
                self._client.places_nearby,
                location=location,
                page_token=response["next_page_token"],
            )
            all_results.extend(response.get("results", []))

        # ── Transformar a modelo Place ──
        places: List[Place] = []
        for r in all_results:
            loc = r.get("geometry", {}).get("location", {})
            places.append(
                Place(
                    place_id=r["place_id"],
                    name=r.get("name", ""),
                    lat=loc.get("lat", 0.0),
                    lng=loc.get("lng", 0.0),
                    rating=r.get("rating"),
                    user_ratings_total=r.get("user_ratings_total", 0),
                    price_level=r.get("price_level"),
                    types=r.get("types", []),
                    vicinity=r.get("vicinity"),
                )
            )

        logger.info(
            "search_nearby_competitors: %d resultados en (%.4f, %.4f) r=%dm tipo='%s'",
            len(places), lat, lng, radius_m, business_type,
        )

        self._cache.set("nearby", cache_params, places)
        return places

    # ═══════════════════════════════════════
    # 2. get_place_details
    # ═══════════════════════════════════════
    def get_place_details(self, place_id: str) -> PlaceDetails:
        """
        Obtiene datos extendidos de un lugar: reseñas, horarios, web y teléfono.

        - Se limitan las reseñas a 5 (máximo que devuelve la API gratuita).
        - Se usa el parámetro `fields` para reducir coste (Places Details SKU).
        """
        cache_params = {"place_id": place_id}
        cached = self._cache.get("details", cache_params)
        if cached is not None:
            return cached  # type: ignore[return-value]

        # Solo pedimos los campos que necesitamos → reduce coste (Basic + Contact + Atmosphere)
        fields = [
            "place_id", "name", "review",
            "opening_hours", "website",
            "formatted_phone_number", "formatted_address",
        ]

        result = self._call_with_retry(
            self._client.place, place_id=place_id, fields=fields,
        )

        data = result.get("result", {})

        # Parsear reseñas (máx 5)
        raw_reviews = data.get("reviews", [])[:5]
        reviews = [
            Review(
                author_name=rv.get("author_name", ""),
                rating=rv.get("rating", 0),
                text=rv.get("text", ""),
                relative_time_description=rv.get("relative_time_description", ""),
            )
            for rv in raw_reviews
        ]

        # Parsear horarios
        opening_hours = None
        if "opening_hours" in data and "weekday_text" in data["opening_hours"]:
            opening_hours = data["opening_hours"]["weekday_text"]

        details = PlaceDetails(
            place_id=data.get("place_id", place_id),
            name=data.get("name", ""),
            reviews=reviews,
            opening_hours=opening_hours,
            website=data.get("website"),
            formatted_phone_number=data.get("formatted_phone_number"),
            formatted_address=data.get("formatted_address"),
        )

        logger.info("get_place_details: '%s' (%s) — %d reseñas", details.name, place_id, len(reviews))
        self._cache.set("details", cache_params, details)
        return details

    # ═══════════════════════════════════════
    # 3. geocode_address
    # ═══════════════════════════════════════
    def geocode_address(self, address: str) -> Coordinates:
        """
        Convierte una dirección en texto libre a coordenadas (lat, lng).

        Se añade "España" automáticamente si no aparece en la cadena,
        porque el sistema solo opera en territorio español.
        """
        # Forzar contexto español
        query = address if "españa" in address.lower() or "spain" in address.lower() else f"{address}, España"

        cache_params = {"address": query.lower().strip()}
        cached = self._cache.get("geocode", cache_params)
        if cached is not None:
            return cached  # type: ignore[return-value]

        results = self._call_with_retry(
            self._client.geocode, address=query, region="es",
        )

        if not results:
            raise ValueError(f"No se encontró la dirección: '{address}'")

        loc = results[0]["geometry"]["location"]
        coords = Coordinates(
            lat=loc["lat"],
            lng=loc["lng"],
            formatted_address=results[0].get("formatted_address"),
        )

        logger.info("geocode_address: '%s' → (%.5f, %.5f)", address, coords.lat, coords.lng)
        self._cache.set("geocode", cache_params, coords)
        return coords

    # ═══════════════════════════════════════
    # 4. get_places_in_polygon
    # ═══════════════════════════════════════
    def get_places_in_polygon(
        self,
        polygon_coords: List[Tuple[float, float]],
        business_type: str,
    ) -> List[Place]:
        """
        Busca negocios dentro de un polígono arbitrario (p.ej. una sección censal).

        Estrategia:
        1. Calcula el bounding box del polígono.
        2. Lo divide en celdas cuadradas de ~500 m.
        3. Para cada celda cuyo centro cae dentro del polígono,
           ejecuta search_nearby_competitors con radio = 350 m
           (diagonal de la celda / 2 ≈ 354 m, usamos 350 m).
        4. Deduplica resultados por place_id.

        Esto garantiza cobertura completa incluso en polígonos irregulares,
        a cambio de más llamadas a la API (se mitiga con el cache interno).
        """
        if len(polygon_coords) < 3:
            raise ValueError("El polígono necesita al menos 3 vértices.")

        min_lat, min_lng, max_lat, max_lng = _bounding_box(polygon_coords)

        # Paso del grid en grados
        step_lat = _meters_to_degrees_lat(GRID_CELL_SIZE_M)
        step_lng = _meters_to_degrees_lng(GRID_CELL_SIZE_M, (min_lat + max_lat) / 2)

        # Radio de búsqueda = mitad de la diagonal de la celda ≈ 354 m → 350 m
        search_radius = int(GRID_CELL_SIZE_M * math.sqrt(2) / 2)

        seen_ids: set = set()
        unique_places: List[Place] = []
        cell_count = 0

        lat = min_lat + step_lat / 2
        while lat <= max_lat:
            lng = min_lng + step_lng / 2
            while lng <= max_lng:
                # Solo buscar si el centro de la celda está dentro del polígono
                if _point_in_polygon(lat, lng, polygon_coords):
                    cell_count += 1
                    results = self.search_nearby_competitors(lat, lng, search_radius, business_type)
                    for place in results:
                        if place.place_id not in seen_ids:
                            seen_ids.add(place.place_id)
                            unique_places.append(place)
                lng += step_lng
            lat += step_lat

        logger.info(
            "get_places_in_polygon: %d celdas exploradas, %d lugares únicos (tipo='%s')",
            cell_count, len(unique_places), business_type,
        )
        return unique_places

    # ═══════════════════════════════════════
    # Utilidades de diagnóstico
    # ═══════════════════════════════════════
    @property
    def api_calls_count(self) -> int:
        """Número total de llamadas a la API de Google realizadas."""
        return self._api_calls

    @property
    def cache_stats(self) -> dict:
        """Estadísticas del cache en memoria."""
        return self._cache.stats


# ═══════════════════════════════════════════
# Test rápido — Ejecución directa
# ═══════════════════════════════════════════

if __name__ == "__main__":
    """
    Test de integración rápido.
    Busca restaurantes en el barrio de Malasaña, Madrid.
    
    Uso:
        python google_places.py
    
    Requiere:
        Variable de entorno GOOGLE_MAPS_API_KEY configurada
        (o archivo .env en la raíz del proyecto).
    """
    from dotenv import load_dotenv
    import os

    # Cargar .env desde la raíz del proyecto
    env_path = os.path.join(os.path.dirname(__file__), "..", "..", ".env")
    load_dotenv(env_path)

    api_key = os.environ.get("GOOGLE_MAPS_API_KEY", "")
    if not api_key or api_key == "tu_clave_aqui":
        print("⚠️  Configura GOOGLE_MAPS_API_KEY en tu .env para ejecutar el test.")
        print("   Mostrando ejemplo de uso sin conexión real:\n")

        # Ejemplo de salida simulada para documentación
        ejemplo = Place(
            place_id="ChIJ_example",
            name="Café de Malasaña (ejemplo simulado)",
            lat=40.4245,
            lng=-3.7025,
            rating=4.3,
            user_ratings_total=287,
            price_level=2,
            types=["cafe", "food", "establishment"],
            vicinity="Calle del Espíritu Santo, 15, Madrid",
        )
        print(f"  Ejemplo Place: {ejemplo.model_dump_json(indent=2)}")
        print("\n  Para un test real, configura la API key y vuelve a ejecutar.")
    else:
        service = GooglePlacesService(api_key=api_key)

        # ── Test 1: Geocodificar Malasaña ──
        print("=" * 60)
        print("TEST 1 — Geocodificar 'Malasaña, Madrid'")
        print("=" * 60)
        coords = service.geocode_address("Malasaña, Madrid")
        print(f"  Coordenadas: ({coords.lat}, {coords.lng})")
        print(f"  Dirección:   {coords.formatted_address}")

        # ── Test 2: Buscar restaurantes nearby ──
        print("\n" + "=" * 60)
        print("TEST 2 — Buscar restaurantes en 500m alrededor de Malasaña")
        print("=" * 60)
        competitors = service.search_nearby_competitors(
            lat=coords.lat, lng=coords.lng,
            radius_m=500, business_type="restaurant",
        )
        print(f"  Encontrados: {len(competitors)} restaurantes")
        for i, p in enumerate(competitors[:5], 1):
            stars = f"★{p.rating}" if p.rating else "sin rating"
            reviews = f"({p.user_ratings_total} reseñas)" if p.user_ratings_total else ""
            print(f"  {i}. {p.name} — {stars} {reviews}")

        # ── Test 3: Detalles del primer resultado ──
        if competitors:
            print("\n" + "=" * 60)
            print(f"TEST 3 — Detalles de '{competitors[0].name}'")
            print("=" * 60)
            details = service.get_place_details(competitors[0].place_id)
            print(f"  Teléfono: {details.formatted_phone_number or 'N/A'}")
            print(f"  Web:      {details.website or 'N/A'}")
            print(f"  Reseñas:  {len(details.reviews)}")
            for rv in details.reviews[:3]:
                snippet = rv.text[:80] + "…" if len(rv.text) > 80 else rv.text
                print(f"    - ★{rv.rating} «{snippet}»")

        # ── Estadísticas ──
        print("\n" + "=" * 60)
        print("ESTADÍSTICAS DE SESIÓN")
        print("=" * 60)
        print(f"  Llamadas API: {service.api_calls_count}")
        print(f"  Cache:        {service.cache_stats}")

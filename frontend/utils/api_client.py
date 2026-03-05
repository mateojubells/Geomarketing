"""
Cliente HTTP para comunicarse con el backend FastAPI desde Streamlit.
"""

from __future__ import annotations

import logging
from typing import Any, Dict, List, Optional

import requests

logger = logging.getLogger("ojeador.frontend.api_client")


class APIClient:
    """Cliente HTTP que conecta el frontend Streamlit con el backend FastAPI."""

    def __init__(self, base_url: str = "http://localhost:8000") -> None:
        self._base = base_url.rstrip("/")
        self._session = requests.Session()
        self._session.headers.update({"Content-Type": "application/json"})

    # ── Chat ─────────────────────────────────────────────────────
    def chat(
        self, message: str, session_id: str = "default",
        map_context: Optional[dict] = None,
    ) -> Dict[str, Any]:
        """Envía un mensaje al agente IA y devuelve reply + map_commands."""
        payload = {
            "message": message,
            "session_id": session_id,
            "map_context": map_context,
        }
        try:
            resp = self._session.post(f"{self._base}/api/chat", json=payload, timeout=60)
            resp.raise_for_status()
            return resp.json()
        except requests.RequestException as e:
            logger.error("Error en /api/chat: %s", e)
            return {"reply": f"Error de conexión con el backend: {e}", "map_commands": [], "data_cards": []}

    # ── Places Search ────────────────────────────────────────────
    def search_places(
        self, lat: float, lng: float, radius_m: int, business_type: str,
    ) -> Dict[str, Any]:
        payload = {
            "lat": lat, "lng": lng,
            "radius_m": radius_m, "business_type": business_type,
        }
        try:
            resp = self._session.post(f"{self._base}/api/places/search", json=payload, timeout=30)
            resp.raise_for_status()
            return resp.json()
        except requests.RequestException as e:
            logger.error("Error en /api/places/search: %s", e)
            return {"places": [], "isc_score": None}

    # ── Demographics ─────────────────────────────────────────────
    def get_demographics(self, lat: float, lng: float) -> Dict[str, Any]:
        try:
            resp = self._session.get(f"{self._base}/api/demographics/{lat}/{lng}", timeout=15)
            resp.raise_for_status()
            return resp.json()
        except requests.RequestException as e:
            logger.error("Error en /api/demographics: %s", e)
            return {}

    # ── Sentiment ────────────────────────────────────────────────
    def analyze_sentiment(self, place_ids: List[str]) -> Dict[str, Any]:
        try:
            resp = self._session.post(
                f"{self._base}/api/sentiment/analyze",
                json=place_ids, timeout=45,
            )
            resp.raise_for_status()
            return resp.json()
        except requests.RequestException as e:
            logger.error("Error en /api/sentiment/analyze: %s", e)
            return {"pain_points": [], "opportunities": []}

    # ── Health ───────────────────────────────────────────────────
    def health(self) -> bool:
        try:
            resp = self._session.get(f"{self._base}/health", timeout=5)
            return resp.status_code == 200
        except requests.RequestException:
            return False

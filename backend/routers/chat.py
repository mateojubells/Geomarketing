"""
Router: Chat — Endpoint principal del chatbot con el agente IA.
"""

from __future__ import annotations

import logging
from fastapi import APIRouter, HTTPException

from backend.models.schemas import ChatRequest, ChatResponse

router = APIRouter(prefix="/api", tags=["chat"])
logger = logging.getLogger("ojeador.chat_router")


# ═══════════════════════════════════════════
# POST /api/chat
# ═══════════════════════════════════════════
@router.post("/chat", response_model=ChatResponse)
async def chat(req: ChatRequest):
    """
    Punto de entrada del chatbot.
    Recibe el mensaje del usuario + contexto del mapa y devuelve:
    - reply: texto del consultor IA
    - map_commands: instrucciones para actualizar el mapa
    - data_cards: tarjetas de datos relevantes
    """
    try:
        # Importamos el agente aquí para evitar imports circulares
        # y permitir lazy loading del modelo LLM
        from ai.agent import run_agent

        result = await run_agent(
            user_message=req.message,
            session_id=req.session_id,
            map_context=req.map_context,
        )

        return ChatResponse(
            reply=result.get("reply", "No he podido procesar tu consulta."),
            map_commands=result.get("map_commands", []),
            data_cards=result.get("data_cards", []),
        )

    except Exception as e:
        logger.error("Error en /api/chat: %s", e, exc_info=True)
        raise HTTPException(
            status_code=500,
            detail=f"Error interno del agente IA: {e}",
        )


# ═══════════════════════════════════════════
# POST /api/sentiment/analyze
# ═══════════════════════════════════════════
@router.post("/sentiment/analyze")
async def analyze_sentiment(place_ids: list[str]):
    """
    Analiza las reseñas de los lugares dados y devuelve pain points + oportunidades.
    """
    try:
        from backend.config import settings
        from backend.services.google_places import GooglePlacesService
        from backend.services.sentiment import SentimentService

        places_svc = GooglePlacesService(api_key=settings.google_maps_api_key)
        sentiment_svc = SentimentService(github_token=settings.github_token)

        # Recopilar reseñas de todos los lugares
        all_reviews = []
        for pid in place_ids[:10]:  # Limitar a 10 lugares
            details = places_svc.get_place_details(pid)
            for rv in details.reviews:
                all_reviews.append({"text": rv.text, "rating": rv.rating})

        result = sentiment_svc.analyze_reviews(all_reviews)
        return result

    except Exception as e:
        logger.error("Error en análisis de sentimiento: %s", e)
        raise HTTPException(status_code=500, detail=str(e))

"""
═══════════════════════════════════════════════════════════════════
LangChain Agent — Cerebro del consultor IA "Ojeador"
═══════════════════════════════════════════════════════════════════

Implementa el agente conversacional con 4 tools:
1. search_competitors    — Busca negocios competidores
2. get_demographics      — Datos demográficos INE
3. analyze_competitor_reviews — Sentimiento de reseñas
4. generate_map_command  — Comandos para el mapa

Usa GitHub Models (gpt-4o) como LLM vía el SDK de OpenAI
con base_url custom apuntando a Azure AI Inference.
"""

from __future__ import annotations

import json
import logging
import os
from typing import Any, Dict, List, Optional

from langchain_core.messages import AIMessage, HumanMessage, SystemMessage
from langchain_core.tools import tool
from langchain_openai import ChatOpenAI

# ── Tools del agente ─────────────────────────────────────────────
from ai.tools.search_competitors import search_competitors
from ai.tools.get_demographics import get_demographics
from ai.tools.render_map_command import generate_map_command
from ai.prompts.system_prompt import SYSTEM_PROMPT

logger = logging.getLogger("ojeador.agent")

# ═══════════════════════════════════════════
# Tool 3: analyze_competitor_reviews (definida aquí porque usa el LLM)
# ═══════════════════════════════════════════

@tool
def analyze_competitor_reviews(place_ids: List[str]) -> str:
    """
    Analiza las reseñas de negocios competidores para detectar pain points y oportunidades.

    Args:
        place_ids: Lista de place_id de Google Places a analizar (máx 5)

    Returns:
        JSON con pain_points, opportunities y sentiment_score.
    """
    from backend.config import settings
    from backend.services.google_places import GooglePlacesService
    from backend.services.sentiment import SentimentService

    try:
        places_svc = GooglePlacesService(api_key=settings.google_maps_api_key)
        sentiment_svc = SentimentService(github_token=settings.github_token)

        # Recopilar reseñas
        all_reviews = []
        for pid in place_ids[:5]:
            details = places_svc.get_place_details(pid)
            for rv in details.reviews:
                all_reviews.append({
                    "text": rv.text,
                    "rating": rv.rating,
                    "business_name": details.name,
                })

        result = sentiment_svc.analyze_reviews(all_reviews)
        return json.dumps(result, ensure_ascii=False, indent=2)

    except Exception as e:
        logger.error("Error en analyze_competitor_reviews: %s", e)
        return json.dumps({"error": str(e)}, ensure_ascii=False)


# ═══════════════════════════════════════════
# Configuración del LLM (GitHub Models → gpt-4o)
# ═══════════════════════════════════════════

def _create_llm() -> ChatOpenAI:
    """
    Crea la instancia del LLM conectando a GitHub Models.
    Usa el SDK de OpenAI con base_url custom.
    """
    from backend.config import settings

    return ChatOpenAI(
        model=settings.llm_model,
        api_key=settings.github_token,
        base_url=settings.llm_base_url,
        temperature=0.4,
        max_tokens=1500,
    )


# ═══════════════════════════════════════════
# Lista de tools del agente
# ═══════════════════════════════════════════

AGENT_TOOLS = [
    search_competitors,
    get_demographics,
    analyze_competitor_reviews,
    generate_map_command,
]


# ═══════════════════════════════════════════
# Historial de conversación por sesión
# ═══════════════════════════════════════════

# Cache de sesiones en memoria (en producción usar Redis)
_sessions: Dict[str, List] = {}


def _get_session_messages(session_id: str) -> List:
    """Obtiene o inicializa el historial de una sesión."""
    if session_id not in _sessions:
        _sessions[session_id] = [SystemMessage(content=SYSTEM_PROMPT)]
    return _sessions[session_id]


# ═══════════════════════════════════════════
# Función principal del agente
# ═══════════════════════════════════════════

async def run_agent(
    user_message: str,
    session_id: str = "default",
    map_context: Optional[dict] = None,
) -> Dict[str, Any]:
    """
    Ejecuta el agente IA con el mensaje del usuario.

    Flujo:
    1. Añade el mensaje al historial de la sesión
    2. Llama al LLM con tools habilitadas (function calling)
    3. Si el LLM invoca tools, las ejecuta y vuelve al LLM con los resultados
    4. Extrae map_commands de las llamadas a generate_map_command
    5. Devuelve reply + map_commands + data_cards

    Retorna:
        dict con {reply, map_commands, data_cards}
    """
    llm = _create_llm()
    llm_with_tools = llm.bind_tools(AGENT_TOOLS)

    messages = _get_session_messages(session_id)

    # Añadir contexto del mapa si existe
    context_note = ""
    if map_context:
        context_note = (
            f"\n[Contexto del mapa: centro=({map_context.get('lat', '?')}, "
            f"{map_context.get('lng', '?')}), zoom={map_context.get('zoom', '?')}]"
        )

    messages.append(HumanMessage(content=user_message + context_note))

    map_commands = []
    data_cards = []

    # ── Bucle de ejecución de tools (máx 5 iteraciones) ──────────
    max_iterations = 5
    for iteration in range(max_iterations):
        response = llm_with_tools.invoke(messages)
        messages.append(response)

        # Si no hay tool calls, tenemos la respuesta final
        if not response.tool_calls:
            break

        # Ejecutar cada tool call
        from langchain_core.messages import ToolMessage

        for tool_call in response.tool_calls:
            tool_name = tool_call["name"]
            tool_args = tool_call["args"]

            logger.info("Agent ejecutando tool: %s(%s)", tool_name, tool_args)

            # Buscar y ejecutar el tool
            tool_fn = _find_tool(tool_name)
            if tool_fn:
                tool_result = tool_fn.invoke(tool_args)

                # Si es un map_command, guardarlo
                if tool_name == "generate_map_command":
                    try:
                        cmd = json.loads(tool_result)
                        if "error" not in cmd:
                            map_commands.append(cmd)
                    except json.JSONDecodeError:
                        pass

                # Extraer data_cards de search_competitors
                if tool_name == "search_competitors":
                    try:
                        data = json.loads(tool_result)
                        if "isc" in data:
                            isc = data["isc"]
                            data_cards.extend([
                                {"title": "Competidores", "value": str(data.get("total_competitors", 0)), "icon": "🏪"},
                                {"title": "ISC", "value": f"{isc.get('isc_score', 0):.2f}", "icon": "📊"},
                                {"title": "Oportunidad", "value": isc.get("opportunity_level", "?"), "icon": "🎯"},
                            ])
                    except (json.JSONDecodeError, KeyError):
                        pass

                messages.append(
                    ToolMessage(content=str(tool_result), tool_call_id=tool_call["id"])
                )
            else:
                messages.append(
                    ToolMessage(
                        content=f"Error: tool '{tool_name}' no encontrada.",
                        tool_call_id=tool_call["id"],
                    )
                )

    # ── Extraer respuesta final ──────────────────────────────────
    final_reply = ""
    if messages and isinstance(messages[-1], AIMessage):
        final_reply = messages[-1].content or ""

    # Limitar historial para no exceder contexto del LLM
    if len(messages) > 30:
        # Mantener system prompt + últimos 20 mensajes
        _sessions[session_id] = [messages[0]] + messages[-20:]

    return {
        "reply": final_reply,
        "map_commands": map_commands,
        "data_cards": data_cards,
    }


def _find_tool(name: str):
    """Busca un tool por nombre en la lista de tools del agente."""
    for t in AGENT_TOOLS:
        if t.name == name:
            return t
    return None

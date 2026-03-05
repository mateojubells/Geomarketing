"""
═══════════════════════════════════════════════════════════════════
Sentiment Analysis Service — Análisis de reseñas vía GitHub Models
═══════════════════════════════════════════════════════════════════

Usa el modelo gpt-4o a través de la API de GitHub Models para
analizar las reseñas de negocios competidores y extraer:
- Pain points (quejas recurrentes)
- Oportunidades de diferenciación
- Score de sentimiento agregado [-1, +1]
"""

from __future__ import annotations

import json
import logging
import os
from typing import List

from openai import OpenAI

logger = logging.getLogger("ojeador.sentiment")

# ── Prompt de análisis de reseñas ────────────────────────────────
REVIEW_ANALYSIS_PROMPT = """
Analiza las siguientes reseñas de un negocio competidor.
Tu objetivo es ayudar a un emprendedor a encontrar huecos de mercado.

RESEÑAS:
{reviews_text}

Responde EXCLUSIVAMENTE en JSON válido con esta estructura:
{{
    "pain_points": ["queja 1", "queja 2", "queja 3"],
    "strengths": ["punto fuerte 1", "punto fuerte 2"],
    "opportunities": ["oportunidad de diferenciación 1", "oportunidad 2"],
    "sentiment_score": 0.0,
    "summary": "Resumen en 2 frases"
}}

Reglas:
- pain_points: las 3 quejas más frecuentes o graves
- strengths: qué valoran positivamente los clientes
- opportunities: qué podría hacer MEJOR un nuevo competidor
- sentiment_score: de -1.0 (muy negativo) a +1.0 (muy positivo)
- Responde en español
- NO añadas texto fuera del JSON
"""


class SentimentService:
    """Analiza reseñas de Google Places usando GitHub Models (gpt-4o)."""

    def __init__(
        self,
        github_token: str | None = None,
        base_url: str = "https://models.inference.ai.azure.com",
        model: str = "gpt-4o",
    ) -> None:
        token = github_token or os.environ.get("GITHUB_TOKEN", "")
        if not token:
            logger.warning("GITHUB_TOKEN no configurado — el análisis de sentimiento fallará.")

        self._client = OpenAI(base_url=base_url, api_key=token)
        self._model = model

    def analyze_reviews(self, reviews: List[dict]) -> dict:
        """
        Analiza una lista de reseñas y devuelve pain_points, oportunidades y score.

        Parámetros:
            reviews — Lista de dicts con al menos {text: str, rating: int}

        Retorna:
            dict con pain_points, opportunities, sentiment_score, summary
        """
        if not reviews:
            return {
                "pain_points": [],
                "opportunities": [],
                "sentiment_score": 0.0,
                "summary": "No se proporcionaron reseñas para analizar.",
            }

        # Formatear reseñas para el prompt
        reviews_text = "\n".join(
            f"- ★{r.get('rating', '?')}: \"{r.get('text', '')}\""
            for r in reviews
            if r.get("text")
        )

        if not reviews_text:
            return {
                "pain_points": [],
                "opportunities": [],
                "sentiment_score": 0.0,
                "summary": "Las reseñas no contienen texto para analizar.",
            }

        prompt = REVIEW_ANALYSIS_PROMPT.format(reviews_text=reviews_text)

        try:
            response = self._client.chat.completions.create(
                model=self._model,
                messages=[
                    {"role": "system", "content": "Eres un analista de mercado experto. Responde solo en JSON."},
                    {"role": "user", "content": prompt},
                ],
                temperature=0.3,
                max_tokens=800,
            )

            content = response.choices[0].message.content.strip()

            # Limpiar posibles bloques markdown ```json ... ```
            if content.startswith("```"):
                content = content.split("\n", 1)[1]
            if content.endswith("```"):
                content = content.rsplit("```", 1)[0]
            content = content.strip()

            result = json.loads(content)

            # Validar y normalizar campos
            return {
                "pain_points": result.get("pain_points", [])[:5],
                "opportunities": result.get("opportunities", [])[:5],
                "sentiment_score": max(-1.0, min(1.0, float(result.get("sentiment_score", 0)))),
                "summary": result.get("summary", ""),
                "strengths": result.get("strengths", []),
            }

        except json.JSONDecodeError as e:
            logger.error("Error parseando JSON del LLM: %s — contenido: %s", e, content[:200])
            return {
                "pain_points": [],
                "opportunities": [],
                "sentiment_score": 0.0,
                "summary": f"Error al parsear la respuesta del modelo: {e}",
            }
        except Exception as e:
            logger.error("Error en análisis de sentimiento: %s", e)
            return {
                "pain_points": [],
                "opportunities": [],
                "sentiment_score": 0.0,
                "summary": f"Error al conectar con el modelo LLM: {e}",
            }

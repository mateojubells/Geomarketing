"""
═══════════════════════════════════════════════════════════════════
Ojeador Local — FastAPI Application
═══════════════════════════════════════════════════════════════════

Punto de entrada del backend. Registra routers, CORS y health check.

Ejecución:
    uvicorn backend.main:app --reload --port 8000
"""

from __future__ import annotations

import logging

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from backend.routers import places, analysis, chat

# ── Logging global ───────────────────────────────────────────────
logging.basicConfig(
    level=logging.INFO,
    format="[%(asctime)s] %(name)s %(levelname)s — %(message)s",
)

# ── App FastAPI ──────────────────────────────────────────────────
app = FastAPI(
    title="Ojeador Local API",
    description=(
        "Backend del Asistente Estratégico de Expansión. "
        "Proporciona búsqueda de competidores, datos demográficos INE, "
        "análisis de sentimiento y chat IA con geomarketing."
    ),
    version="0.1.0-mvp",
)

# ── CORS — permitir Streamlit (u otros frontends) ───────────────
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],          # En producción: restringir a dominio real
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ── Registrar routers ───────────────────────────────────────────
app.include_router(places.router)
app.include_router(analysis.router)
app.include_router(chat.router)


# ── Health check ─────────────────────────────────────────────────
@app.get("/health", tags=["system"])
async def health():
    return {"status": "ok", "service": "ojeador-local-api", "version": "0.1.0"}


@app.get("/", tags=["system"])
async def root():
    return {
        "message": "🔍 Ojeador Local API — Asistente Estratégico de Expansión",
        "docs": "/docs",
        "health": "/health",
    }

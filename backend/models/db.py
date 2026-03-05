"""
Conexión a base de datos PostgreSQL + Supabase.
Configurada para usar connection pooling y health checks.
"""

import logging
from sqlalchemy import create_engine, event, text
from sqlalchemy.orm import sessionmaker, declarative_base
from sqlalchemy.pool import QueuePool
import sys
import os

# Añadir el directorio padre al path para importar config
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from config import settings

logger = logging.getLogger(__name__)

# ── Engine Configuration ─────────────────────────────────
# PostgreSQL + Supabase con connection pooling
engine = create_engine(
    settings.database_url,
    echo=settings.debug,
    poolclass=QueuePool,
    pool_size=5,  # Connections to keep open
    max_overflow=10,  # Additional connections if needed
    pool_pre_ping=True,  # Test connections before use
    pool_recycle=3600,  # Recycle connections after 1 hour
)

# ── Health Check on Startup ──────────────────────────────
def check_db_connection():
    """Verify database connection on startup."""
    try:
        with engine.connect() as conn:
            result = conn.execute(text("SELECT 1"))
            result.fetchone()
            logger.info("✅ Database connection successful")
            
            # Check if ine_secciones table exists
            result = conn.execute(
                text("""
                SELECT EXISTS (
                    SELECT FROM information_schema.tables 
                    WHERE table_name = 'ine_secciones'
                )
                """)
            )
            if result.fetchone()[0]:
                logger.info("✅ Table ine_secciones found")
            else:
                logger.warning("⚠️ Table ine_secciones not found")
            
    except Exception as e:
        logger.error(f"❌ Database connection failed: {e}")
        raise

# ── Session Factory ─────────────────────────────────────
SessionLocal = sessionmaker(
    autocommit=False, 
    autoflush=False, 
    bind=engine,
    expire_on_commit=False
)

# ── Base declarativa para modelos ORM ───────────────────
Base = declarative_base()


def get_db():
    """
    Generador de sesión para inyección de dependencias en FastAPI.
    Asegura que la sesión se cierre correctamente tras usarse.
    """
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

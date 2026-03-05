"""
Test Connection Script
Verifica que la conexión a Supabase + PostgreSQL funciona correctamente.

Uso:
    python -m backend.scripts.test_connection
    o
    python backend/scripts/test_connection.py
"""

import sys
import logging
from pathlib import Path

# Agregar el parent directorio al path para importar config
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from backend.config import settings
from backend.models.db import engine, check_db_connection
from sqlalchemy import text

logging.basicConfig(level=logging.INFO, format="%(message)s")
logger = logging.getLogger(__name__)


def test_connection():
    """Prueba la conexión a Supabase."""
    print("=" * 70)
    print("🔍 TESTING SUPABASE CONNECTION")
    print("=" * 70)
    print()
    
    # 1. Check environment variables
    print("📋 Environment Variables:")
    if not settings.database_url:
        print("   ❌ DATABASE_URL no está configurada en .env")
        return False
    
    if not settings.supabase_url:
        print("   ⚠️  SUPABASE_URL no está configurada (opcional para conexión directa)")
    else:
        print(f"   ✔️ SUPABASE_URL: {settings.supabase_url}")
    
    print(f"   ✔️ DATABASE_URL configurada (server: {settings.database_url.split('@')[1] if '@' in settings.database_url else 'N/A'})")
    print()
    
    # 2. Test database connection
    print("🔌 Testing Database Connection...")
    try:
        check_db_connection()
        print("   ✅ Database connection successful!")
    except Exception as e:
        print(f"   ❌ Database connection failed: {e}")
        return False
    print()
    
    # 3. Check ine_secciones table
    print("📊 Checking INE Data Table...")
    try:
        with engine.connect() as conn:
            # Check table existence
            result = conn.execute(
                text("""
                SELECT EXISTS (
                    SELECT FROM information_schema.tables 
                    WHERE table_name = 'ine_secciones'
                )
                """)
            )
            table_exists = result.fetchone()[0]
            
            if not table_exists:
                print("   ❌ Table 'ine_secciones' not found!")
                print("      Run the data upload script first: python test.py")
                return False
            
            print("   ✔️ Table 'ine_secciones' exists")
            
            # Count records
            result = conn.execute(text("SELECT COUNT(*) FROM ine_secciones"))
            count = result.scalar() or 0
            print(f"   ✔️ Total sections: {count:,}")
            
            if count == 0:
                print("      ⚠️  Table is empty! Run data upload script.")
                return False
            
            # Check geometry
            result = conn.execute(
                text("SELECT ST_GeometryType(geometry) FROM ine_secciones LIMIT 1")
            )
            geom_type = result.scalar()
            print(f"   ✔️ Geometry type: {geom_type}")
            
            # Check spatial index
            result = conn.execute(
                text("""
                SELECT indexname FROM pg_indexes 
                WHERE tablename = 'ine_secciones' AND indexdef LIKE '%GIST%'
                """)
            )
            index_exists = result.fetchone() is not None
            if index_exists:
                print("   ✔️ Spatial index (GIST) exists")
            else:
                print("   ⚠️  No spatial index found (queries will be slower)")
            
            # Test a sample query
            result = conn.execute(
                text("""
                SELECT 
                    seccion_censal,
                    municipio,
                    provincia
                FROM ine_secciones
                LIMIT 1
                """)
            )
            row = result.fetchone()
            if row:
                print(f"   ✔️ Sample section: {row[0]} ({row[1]}, {row[2]})")
    
    except Exception as e:
        print(f"   ❌ Error checking table: {e}")
        return False
    
    print()
    print("=" * 70)
    print("✅ ALL TESTS PASSED!")
    print("=" * 70)
    print()
    print("Next steps:")
    print("1. Start the backend: python -m backend.main")
    print("2. Test the API: curl http://localhost:8000/api/demographics/40.4168/-3.7038")
    print("3. Launch frontend: streamlit run frontend/app.py")
    print()
    
    return True


if __name__ == "__main__":
    success = test_connection()
    sys.exit(0 if success else 1)

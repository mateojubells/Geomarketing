# 🏗️ ARCHITECTURE

Diagrama, componentes y decisiones técnicas de Ojeador Local.

---

## 📐 System Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                         CLIENTE (User)                          │
│                      (Browser / Mobile)                         │
└────────────────────────┬──────────────────────────────────────┘
                         │ HTTP/HTTPS
                         ▼
┌─────────────────────────────────────────────────────────────────┐
│                    FRONTEND LAYER (Streamlit)                   │
│  ┌────────────────────────────────────────────────────────────┐ │
│  │ app.py → Punto de entrada Streamlit                       │ │
│  │ components/                                                │ │
│  │   ├── map_view.py      (Mapas con Folium)                │ │
│  │   ├── chat_panel.py    (Chat con IA)                     │ │
│  │   └── charts.py        (Gráficos con Plotly)            │ │
│  │ utils/                                                     │ │
│  │   └── api_client.py    (Cliente HTTP para backend)        │ │
│  └────────────────────────────────────────────────────────────┘ │
└────────────────────────┬──────────────────────────────────────┘
                         │ REST API (JSON)
                         ▼
┌─────────────────────────────────────────────────────────────────┐
│              BACKEND LAYER (FastAPI + Python)                   │
│  ┌────────────────────────────────────────────────────────────┐ │
│  │ main.py → Aplicación FastAPI principal                    │ │
│  │                                                             │ │
│  │ routers/                                                   │ │
│  │   ├── analysis.py      (GET /api/demographics/*)          │ │
│  │   ├── places.py        (GET /api/competitors/*)           │ │
│  │   └── chat.py          (POST /api/chat/analyze)           │ │
│  │                                                             │ │
│  │ services/                                                  │ │
│  │   ├── ine_data.py      (PostGIS queries) ────────┐       │ │
│  │   ├── google_places.py (Google Places API)       │       │ │
│  │   ├── isc_calculator.py (Índices)                │       │ │
│  │   └── sentiment.py     (Análisis de texto)       │       │ │
│  │                                                    │       │ │
│  │ models/                                            │       │ │
│  │   ├── db.py            (SQLAlchemy + Pooling)    │       │ │
│  │   └── schemas.py       (Pydantic models)         │       │ │
│  │                                                    │       │ │
│  │ config.py → Configuración centralizada           │       │ │
│  │ __init__.py                                       │       │ │
│  └────────────────────────────────────────────────────┼──────┘ │
│                                                       │        │
│  LLM Integration: LangChain + GitHub Models         │        │
│                                                       │        │
└───────────────────────────────────────────────────────┼────────┘
                                                        │
                    ┌───────────────────────────────────┤
                    │                                   │
                    ▼                                   ▼
        ┌────────────────────┐    ┌──────────────────────────────┐
        │  EXTERNAL APIs     │    │  SUPABASE (Cloud Database)   │
        ├────────────────────┤    ├──────────────────────────────┤
        │ • Google Places    │    │ PostgreSQL + PostGIS         │
        │ • Google Geocoding │    │                              │
        │ • GitHub Models    │    │ Tables:                      │
        │ • OpenAI (opt)     │    │  ├── ine_secciones (36k+)    │
        └────────────────────┘    │  │   - Geometries (GIST idx) │
                                   │  │   - Municipios/secciones  │
                                   │  └── (extensible)           │
                                   └──────────────────────────────┘
```

---

## 🔄 Data Flow

### Flow 1: Obtener Demografía

```
User Query: "Datos de Plaza Mayor, Madrid"
  │
  ▼
Frontend: GET /api/demographics/40.4155/-3.7033
  │
  ▼
Backend: routers/analysis.py → get_demographics()
  │
  ├─ Extract lat/lng
  │
  ├─ INEDataService.get_demographics()
  │
  ├─ SQL Query (PostGIS):
  │   SELECT ... FROM ine_secciones
  │   WHERE ST_Contains(geometry, POINT(...))
  │
  ▼ (Execute en Supabase)
Supabase: PostgreSQL + PostGIS
  │
  ├─ Use GIST index (O(log n))
  │
  ├─ Find polygon containing point
  │
  ▼
Return: GeoJSON + attributes
  │
  ▼
Frontend: Display on Folium map
```

### Flow 2: Buscar Competidores

```
User Input: "Restaurantes a 500m"
  │
  ▼
Frontend: GET /api/competitors/40.4155/-3.7033/restaurant?radius=500
  │
  ▼
Backend: routers/places.py
  │
  ├─ Call Google Places API
  │   - Text Search / Nearby Search
  │
  ├─ Cache results (Redis opcional)
  │
  ├─ Enrich with demographics
  │   (call get_demographics for each)
  │
  ▼
Return: List with { name, rating, distance, demographics }
  │
  ▼
Frontend: Show in table + markers on map
```

### Flow 3: Análisis con IA

```
User Question: "¿Es buena zona para café?"
  │
  ▼
Frontend: POST /api/chat/analyze
  │
  ├─ lat, lng, business_type, question
  │
  ▼
Backend: routers/chat.py
  │
  ├─ 1. Get Demographics (PostGIS)
  │
  ├─ 2. Get Competitors (Google Places)
  │
  ├─ 3. Calculate ISC
  │
  ├─ 4. Build LLM Prompt (LangChain)
  │    - Demographics context
  │    - Competitors context
  │    - ISC score
  │    - User question
  │
  ├─ 5. Call GitHub Models (gpt-4o)
  │    via LangChain
  │
  ▼ (LLM processing)
GitHub Models API
  │
  ▼
Return: Natural language analysis
  │
  ▼
Frontend: Display in chat-like interface
```

---

## 🗄️ Database Schema

### ine_secciones Table

```sql
CREATE TABLE ine_secciones (
  -- Primary key
  id BIGSERIAL PRIMARY KEY,
  
  -- Administrativo
  seccion_censal VARCHAR(10) NOT NULL,
  municipio VARCHAR(100) NOT NULL,
  provincia VARCHAR(50) NOT NULL,
  comunidad_autonoma VARCHAR(50) NOT NULL,
  
  -- Geometría (PostGIS)
  geometry GEOMETRY(MultiPolygon, 4326) NOT NULL,
  
  -- Timestamps
  created_at TIMESTAMP DEFAULT NOW(),
  updated_at TIMESTAMP DEFAULT NOW(),
  
  -- Índices
  CONSTRAINT unique_seccion_censal UNIQUE(seccion_censal),
  INDEX idx_municipio (municipio),
  INDEX idx_provincia (provincia),
  INDEX idx_ccaa (comunidad_autonoma),
  GIST INDEX idx_geometry (geometry)  -- PostGIS spatial index
);
```

### Query Patterns

**Punto en Polígono:**
```sql
SELECT * FROM ine_secciones
WHERE ST_Contains(geometry, ST_GeomFromText('POINT(...)', 4326));
```

**Dentro de Radio:**
```sql
SELECT * FROM ine_secciones
WHERE ST_DWithin(geometry, ST_GeomFromText('POINT(...)', 4326), 0.05)
ORDER BY ST_Distance(geometry, ST_GeomFromText('POINT(...)', 4326));
```

**Intersección con BBox:**
```sql
SELECT * FROM ine_secciones
WHERE ST_Intersects(geometry, ST_GeomFromText('POLYGON((...', 4326));
```

---

## 🔧 Technology Stack

| Layer | Technology | Purpose |
|-------|-----------|---------|
| **Frontend** | Streamlit | Interactive dashboard |
|  | Folium | Maps visualization |
|  | Plotly | Charts & graphs |
| **Backend** | FastAPI | REST API framework |
|  | SQLAlchemy | ORM + queries |
|  | Pydantic | Data validation |
| **Database** | PostgreSQL | RDBMS |
|  | PostGIS | Spatial queries |
|  | Supabase | Cloud hosting + auth |
| **External** | Google Places API | Competitors search |
|  | GitHub Models | LLM (gpt-4o) |
|  | LangChain | LLM orchestration |
| **DevOps** | Docker | Containerization |
|  | Docker Compose | Multi-container setup |

---

## 📚 Design Patterns

### 1. Service Layer Pattern

```python
# Backend organization
routers/         # HTTP request handlers
  └─ analysis.py:   @router.get("/demographics/{lat}/{lng}")
                      └─> INEDataService.get_demographics()

services/        # Business logic
  └─ ine_data.py:   class INEDataService
                      └─> execute PostGIS queries
                      
models/
  └─ db.py:        SQLAlchemy setup + connection pool
```

**Benefit**: Separation of concerns, testability, reusability

### 2. Dependency Injection

```python
# FastAPI dependency pattern
@router.get("/demographics/{lat}/{lng}")
async def get_demographics(
    lat: float,
    lng: float,
    db: Session = Depends(get_db)  # ← Injected
):
    service = INEDataService(db)
    return service.get_demographics(lat, lng)
```

**Benefit**: Loose coupling, easy testing/mocking

### 3. Connection Pooling

```python
# db.py configuration
engine = create_engine(
    DATABASE_URL,
    poolclass=QueuePool,
    pool_size=5,           # Keep 5 connections open
    max_overflow=10,       # Allow up to 10 additional
    pool_pre_ping=True,    # Test connections before use
    pool_recycle=3600      # Recycle after 1 hour
)
```

**Benefit**: Efficient resource usage, handles disconnects

---

## 🔐 Security Considerations

### 1. Credentials Management

```
.env (local, not in git)
  │
  ├─ DATABASE_URL         (connection string)
  ├─ SUPABASE_URL/KEY     (auth tokens)
  ├─ GOOGLE_MAPS_API_KEY  (external APIs)
  └─ GITHUB_TOKEN         (LLM access)
```

### 2. Environment Separation

```
Development:   SQLite local (for testing)
Production:    Supabase PostgreSQL (managed cloud)
Staging:       Supabase test database
```

### 3. Input Validation

```python
# Pydantic models validate all inputs
class DemographicsRequest(BaseModel):
    lat: float = Field(..., ge=-90, le=90)    # Latitude range
    lng: float = Field(..., ge=-180, le=180)  # Longitude range
    radius_km: float = Field(5, ge=0.1, le=50)  # Sensible bounds
```

### 4. Rate Limiting

Future enhancement:
```python
from slowapi import Limiter
limiter.limit("100/minute")(get_demographics)
```

---

## 📈 Performance Optimization

### 1. PostGIS Spatial Indexes

```sql
-- GIST (Generalized Search Tree) for polygon queries
CREATE INDEX idx_ine_geom ON ine_secciones USING GIST(geometry);

-- Query execution time: ~50ms (with 36k+ rows)
```

### 2. Database Connection Pooling

```
Connections: 5-15 (pool_size + max_overflow)
Recycle: 3600 seconds (prevent stale connections)
Pre-ping: Verify connection health before use
```

### 3. Caching (Optional Redis)

```python
# Cache competitors for 1 hour
@router.get("/competitors/{lat}/{lng}/{tipo}")
@cache(ttl=3600)
async def get_competitors(...):
    ...
```

### 4. Frontend Optimization

```
- Lazy load maps (Streamlit caching)
- Pagination for large result sets
- WebSocket for real-time updates (future)
```

---

## 🧪 Testing Strategy

### Unit Tests
```python
# backend/tests/
├── test_ine_data.py      # PostGIS query logic
├── test_isc_calculator.py
└── test_config.py
```

### Integration Tests
```python
# Full flow tests
├── test_demographics_endpoint.py
├── test_competitors_endpoint.py
└── test_chat_endpoint.py
```

### Run Tests
```bash
pytest backend/tests/ -v --cov
```

---

## 🚀 Deployment

### Option 1: Local Development

```bash
# Development with auto-reload
python -m backend.main  # or uvicorn backend.main:app --reload
streamlit run frontend/app.py
```

### Option 2: Docker Compose

```bash
# Production-like environment
docker compose up --build
```

### Option 3: Cloud Deployment (Future)

Candidates:
- **Railway**: Simple, FastAPI-ready
- **Render**: Free tier available
- **AWS Lambda** + **API Gateway** (serverless)
- **Google Cloud Run** (containerized)

---

## 📊 Monitoring & Logging

### Logging Setup

```python
# config.py
LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO")

# Routers
logger = logging.getLogger("ojeador.analysis")
logger.info("Processing request: lat=%.4f, lng=%.4f", lat, lng)
```

### Health Checks

```python
# db.py → check_db_connection()
# Called on app startup to verify Supabase connectivity
```

---

## 🔄 Future Enhancements

1. **WebSocket Real-time Updates**
   ```python
   @app.websocket("/ws/analytics/{session_id}")
   async def websocket_endpoint(websocket):
       ...
   ```

2. **Caching Layer (Redis)**
   ```python
   from redis import Redis
   cache = Redis.from_url(REDIS_URL)
   ```

3. **Rate Limiting**
   ```python
   limiter = Limiter(key_func=get_remote_address)
   ```

4. **Authentication/Authorization**
   ```python
   from fastapi_jwt_auth import AuthJWT
   ```

5. **Background Tasks**
   ```python
   from celery import Celery
   # For async preprocessing, data refreshes
   ```

6. **Multi-language Support**
   ```python
   i18n = I18n(default_locale="es", locales=["es", "en", "fr"])
   ```

---

## 📖 Related Documentation

- [API Reference](API.md)
- [Supabase Setup](SUPABASE_SETUP.md)
- [README](../README.md)

---

**Last Updated**: 2024-03-05  
**Version**: v1.0

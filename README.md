# 🏠 Ojeador Local

**Análisis de competencia geoespacial para negocios en España**

Herramienta que utiliza datos del INE (Instituto Nacional de Estadística) y PostGIS para analizar zonas comerciales y calcular índices de saturación competitiva.

---

## ✨ Características

- 🗺️ **Análisis Geoespacial**: Consultas PostGIS en toda España
- 📊 **Datos del INE**: 36,000+ secciones censales mapeadas
- 🏪 **Google Places Integration**: Análisis de competencia en tiempo real
- 🤖 **IA Generativa**: Análisis con LLM (GitHub Models)
- 📈 **Dashboard Interactivo**: Streamlit + Folium
- ☁️ **Cloud Ready**: Supabase + PostgreSQL

---

## 🚀 Quick Start

### Requisitos Previos

- Python 3.10+
- Cuenta Supabase (gratis en https://supabase.com)
- API Keys:
  - Google Maps (Places API)
  - GitHub Token (para GitHub Models)

### 1. Setup Supabase

Sigue la guía completa: [SUPABASE_SETUP.md](docs/SUPABASE_SETUP.md)

**Resumen rápido:**
1. Sube la tabla `ine_secciones` a Supabase (ver `test.py` en raíz)
2. Copia las credenciales desde el dashboard

### 2. Configurar Variables de Entorno

```bash
# Copia el template
cp .env.example .env

# Edita .env con tus valores
# SUPABASE_URL, SUPABASE_KEY, DATABASE_URL, GOOGLE_MAPS_API_KEY, GITHUB_TOKEN
```

### 3. Instalar Dependencias

```bash
pip install -r requirements.txt
```

### 4. Verificar Conexión

```bash
python -m backend.scripts.test_connection
```

Expected output:
```
======================================================================
🔍 TESTING SUPABASE CONNECTION
======================================================================
✅ ALL TESTS PASSED!
```

### 5. Lanzar Backend

```bash
python -m backend.main
# o
uvicorn backend.main:app --reload
```

Docs interactivos: http://localhost:8000/docs

### 6. Lanzar Frontend

```bash
streamlit run frontend/app.py
```

Frontend: http://localhost:8501

---

## 📡 API Endpoints

### Demografía

```
GET /api/demographics/{lat}/{lng}
  Retorna sección censal + datos demográficos

GET /api/sections/{lat}/{lng}
  Retorna la sección censal exacta (+ geometría)

GET /api/sections/nearby/{lat}/{lng}?radius_km=5
  Retorna secciones en un radio

GET /api/statistics
  Estadísticas globales (total secciones, municipios, etc)
```

### Competencia

```
GET /api/competitors/{lat}/{lng}/{tipo}
  Busca competidores en Google Places

POST /api/isc/calculate
  Calcula Índice de Saturación Competitiva
```

### Chat IA

```
POST /api/chat/analyze
  Análisis de zona con IA generativa
```

---

## 🐳 Docker Compose

```bash
# Con variables de entorno en .env
docker compose up --build

# Backend en puerto 8000
# Frontend en puerto 8501
# Redis opcional:
docker compose --profile with-redis up
```

---

## 📁 Estructura del Proyecto

```
ojeador_local/
├── backend/
│   ├── main.py          # Punto de entrada FastAPI
│   ├── config.py        # Configuración centralizada
│   ├── models/
│   │   ├── db.py        # Conexión PostgreSQL + health check
│   │   └── schemas.py   # Modelos Pydantic
│   ├── routers/
│   │   ├── analysis.py  # GET /api/demographics, /api/sections
│   │   ├── places.py    # GET /api/competitors (Google Places)
│   │   └── chat.py      # POST /api/chat (IA)
│   ├── services/
│   │   ├── ine_data.py        # PostGIS queries en ine_secciones
│   │   ├── google_places.py   # Google Places API wrapper
│   │   ├── isc_calculator.py  # Cálculo de índices
│   │   └── sentiment.py       # Análisis de sentiment
│   └── scripts/
│       └── test_connection.py # Verificar conexión Supabase
├── frontend/
│   ├── app.py           # Punto de entrada Streamlit
│   ├── components/
│   │   ├── chat_panel.py
│   │   ├── map_view.py
│   │   └── charts.py
│   └── utils/
│       └── api_client.py
├── data/
│   └── ine_renta_secciones.geojson  # (opcional local)
├── .env.example         # Template de variables
├── requirements.txt     # Dependencias Python
├── docker-compose.yml   # Servicios (backend + frontend)
├── Dockerfile.backend   # Build image backend
├── Dockerfile.frontend  # Build image frontend
└── README.md           # Este archivo
```

---

## 🔧 Troubleshooting

### Error: "No section found at this location"

**Causa**: El punto está fuera de España o en una zona sin datos INE

**Solución**: Usa coordenadas dentro de España. Ejemplo Madrid:
```
lat=40.4168, lng=-3.7038
```

### Error: "connection to server failed"

**Causa**: DATABASE_URL incorrecta o Supabase paused

**Solución**:
1. Verifica DATABASE_URL en .env
2. Ve a Supabase Dashboard → Settings > Database
3. Si hay banner "PAUSED", resuelve el proyecto

### Error: "Table ine_secciones not found"

**Causa**: No se han subido los datos del INE

**Solución**: Ejecuta el script de carga:
```bash
python test.py
```

### Frontend no conecta con backend

**Causa**: BACKEND_URL incorrecto en .env

**Solución**: 
```
# Local development
BACKEND_URL=http://localhost:8000

# Docker
BACKEND_URL=http://backend:8000
```

---

## 📚 Documentación Adicional

- [**SUPABASE_SETUP.md**](docs/SUPABASE_SETUP.md) - Guía paso a paso Supabase
- [**API.md**](docs/API.md) - Referencia completa de endpoints
- [**ARCHITECTURE.md**](docs/ARCHITECTURE.md) - Diagrama y decisiones técnicas

---

## 🛠️ Desarrollo

### Agregar un nuevo endpoint

1. Crea un router en `backend/routers/nuevo.py`
2. Registra en `backend/main.py`:
   ```python
   from backend.routers import nuevo
   app.include_router(nuevo.router)
   ```
3. Documenta en [API.md](docs/API.md)

### Ejecutar tests

```bash
pytest backend/tests/
```

### Lint & Format

```bash
black backend/ frontend/
flake8 backend/
```

---

## 📦 Dependencias Principales

| Package | Propósito |
|---------|-----------|
| **FastAPI** | Framework backend REST |
| **SQLAlchemy** | ORM + queries PostgreSQL |
| **psycopg2** | Driver PostgreSQL |
| **GeoAlchemy2** | PostGIS queries |
| **Streamlit** | Dashboard frontend |
| **Folium** | Mapas interactivos |
| **LangChain** | Orchestración LLM |

---

## 📝 Licencia

Proyecto privado. Todos los derechos reservados.

---

## 👥 Contacto & Soporte

- **Repositorio**: [GitHub Houseing](https://github.com/tu-usuario/Houseing)
- **Issues**: Crea un issue en GitHub
- **Documentación**: Ver carpeta `/docs`

---

**Last Updated**: 2024-03-05  
**Status**: ✅ Production Ready

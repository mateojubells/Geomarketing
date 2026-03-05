# 📡 API REFERENCE

Documentación completa de los endpoints de la API Ojeador Local.

**Base URL:** `http://localhost:8000`  
**Docs interactivos:** `http://localhost:8000/docs`

---

## 🏠 Health Check

### GET `/`

Verifica que el servidor está funcionando.

**Response:**
```json
{
  "status": "operational",
  "version": "1.0.0"
}
```

---

## 📊 Demographics

### GET `/api/demographics/{lat}/{lng}`

Retorna datos demográficos de la sección censal que contiene el punto.

**Parameters:**
- `lat` (float, required): Latitud en WGS84
- `lng` (float, required): Longitud en WGS84  
- `radius_km` (float, optional): Radio para agregar datos (default: 5)

**Example Request:**
```bash
curl http://localhost:8000/api/demographics/40.4168/-3.7038
```

**Response:**
```json
{
  "seccion_censal": "2807901001",
  "municipio": "MADRID",
  "provincia": "MADRID",
  "comunidad_autonoma": "MADRID",
  "lat": 40.4168,
  "lng": -3.7038,
  "geometry": {
    "type": "MultiPolygon",
    "coordinates": [...]
  },
  "source": "PostGIS/Supabase"
}
```

**Error Response (404):**
```json
{
  "detail": "No section found at (0, 0)"
}
```

---

## 🗺️ Sections

### GET `/api/sections/{lat}/{lng}`

Retorna la sección censal exacta que contiene el punto.

**Parameters:**
- `lat` (float, required): Latitud
- `lng` (float, required): Longitud

**Example:**
```bash
curl http://localhost:8000/api/sections/40.4168/-3.7038
```

**Response:**
```json
{
  "id": 1,
  "seccion_censal": "2807901001",
  "municipio": "MADRID",
  "provincia": "MADRID",
  "comunidad_autonoma": "MADRID",
  "geometry": {
    "type": "MultiPolygon",
    "coordinates": [...]
  }
}
```

---

### GET `/api/sections/nearby/{lat}/{lng}`

Retorna todas las secciones dentro de un radio.

**Parameters:**
- `lat` (float, required): Latitud del centro
- `lng` (float, required): Longitud del centro
- `radius_km` (float, optional): Radio en kilómetros (default: 5)

**Example:**
```bash
curl "http://localhost:8000/api/sections/nearby/40.4168/-3.7038?radius_km=3"
```

**Response:**
```json
{
  "center": {
    "lat": 40.4168,
    "lng": -3.7038
  },
  "radius_km": 3,
  "count": 12,
  "sections": [
    {
      "id": 1,
      "seccion_censal": "2807901001",
      "municipio": "MADRID",
      "provincia": "MADRID",
      "comunidad_autonoma": "MADRID",
      "distance_km": 0.0,
      "geometry": { ... }
    },
    ...
  ]
}
```

---

## 📈 Statistics

### GET `/api/statistics`

Retorna estadísticas globales de la base de datos.

**Example:**
```bash
curl http://localhost:8000/api/statistics
```

**Response:**
```json
{
  "status": "operational",
  "total_sections_loaded": 36554,
  "total_sections": 36554,
  "municipios": 8131,
  "provincias": 52,
  "ccaa": 19
}
```

---

## 🏪 Competitors

### GET `/api/competitors/{lat}/{lng}/{tipo}`

Busca competidores usando Google Places API.

**Parameters:**
- `lat` (float, required): Latitud
- `lng` (float, required): Longitud
- `tipo` (string, required): Tipo de negocio (ej: `restaurant`, `cafe`, `hotel`, `retail`)
- `radius` (integer, optional): Radio en metros (default: 500)
- `limit` (integer, optional): Máximo de resultados (default: 10)

**Example:**
```bash
curl "http://localhost:8000/api/competitors/40.4168/-3.7038/restaurant?radius=1000&limit=20"
```

**Response:**
```json
{
  "location": {
    "lat": 40.4168,
    "lng": -3.7038
  },
  "tipo": "restaurant",
  "radius_meters": 1000,
  "results": [
    {
      "name": "Gran Vía Restaurant",
      "lat": 40.4179,
      "lng": -3.7089,
      "rating": 4.5,
      "user_ratings_total": 234,
      "types": ["restaurant", "food", "point_of_interest", "establishment"],
      "address": "Gran Vía, 25, Madrid",
      "distance_meters": 756
    },
    ...
  ],
  "total_found": 47
}
```

---

## 📊 ISC (Índice de Saturación Competitiva)

### POST `/api/isc/calculate`

Calcula el Índice de Saturación Competitiva (ISC) para una zona.

**Request Body:**
```json
{
  "num_competitors": 15,
  "population_density": 8500,
  "mean_income": 32000,
  "radius_km": 1.0
}
```

**Example:**
```bash
curl -X POST http://localhost:8000/api/isc/calculate \
  -H "Content-Type: application/json" \
  -d '{
    "num_competitors": 15,
    "population_density": 8500,
    "mean_income": 32000,
    "radius_km": 1.0
  }'
```

**Response:**
```json
{
  "isc_score": 0.68,
  "level": "MODERATE_SATURATION",
  "interpretation": "Zona con saturación competitiva moderada. Hay oportunidad pero con competencia notable.",
  "details": {
    "competitors_factor": 0.45,
    "density_factor": 0.75,
    "income_factor": 0.80,
    "radius_factor": 1.0
  },
  "recommendation": "Considerar diferenciación o nichos específicos."
}
```

**ISC Levels:**
- **0.0 - 0.3**: LOW_SATURATION (Excelente oportunidad)
- **0.3 - 0.6**: MODERATE_SATURATION (Competencia manejable)
- **0.6 - 0.8**: HIGH_SATURATION (Competencia notable)
- **0.8 - 1.0**: VERY_HIGH_SATURATION (Muy saturado)

---

## 💬 Chat / Analysis

### POST `/api/chat/analyze`

Análisis de zona con IA generativa.

**Request Body:**
```json
{
  "lat": 40.4168,
  "lng": -3.7038,
  "business_type": "cafe",
  "question": "¿Es buena zona para abrir una cafetería?"
}
```

**Example:**
```bash
curl -X POST http://localhost:8000/api/chat/analyze \
  -H "Content-Type: application/json" \
  -d '{
    "lat": 40.4168,
    "lng": -3.7038,
    "business_type": "cafe",
    "question": "¿Es buena zona para abrir una cafetería?"
  }'
```

**Response:**
```json
{
  "location": {
    "lat": 40.4168,
    "lng": -3.7038,
    "municipio": "MADRID"
  },
  "analysis": "La zona de Puerta del Sol es excelente para una cafetería debido a:\n- Alto flujo de turistas y trabajadores\n- Densidad de población de 8,500 hab/km²\n- Renta media alta (€32,000)\n- Ya hay 12 competidores en 500m\n\nRecomendación: Buscar diferenciación por especialidad (café de especialidad, tema cultural, etc.)",
  "demographics": {
    "seccion_censal": "2807901001",
    "municipio": "MADRID",
    "provincia": "MADRID",
    "poblacion_estimada": 4250
  }
}
```

---

## 🛠️ General

### Error Responses

**400 Bad Request:**
```json
{
  "detail": "Invalid latitude value: 95"
}
```

**404 Not Found:**
```json
{
  "detail": "No section found at (0, 0)"
}
```

**500 Internal Server Error:**
```json
{
  "detail": "Error retrieving demographics: connection timeout"
}
```

---

## 📋 Query Examples

### Ejemplo 1: Analizar zona para cafetería

```bash
# 1. Obtener datos demográficos del punto
curl http://localhost:8000/api/demographics/40.4168/-3.7038

# 2. Buscar competidores (otros cafés)
curl "http://localhost:8000/api/competitors/40.4168/-3.7038/cafe?radius=1000"

# 3. Calcular ISC
curl -X POST http://localhost:8000/api/isc/calculate \
  -H "Content-Type: application/json" \
  -d '{
    "num_competitors": 15,
    "population_density": 8500,
    "mean_income": 32000
  }'

# 4. Análisis con IA
curl -X POST http://localhost:8000/api/chat/analyze \
  -H "Content-Type: application/json" \
  -d '{
    "lat": 40.4168,
    "lng": -3.7038,
    "business_type": "cafe",
    "question": "¿Es buena zona?"
  }'
```

### Ejemplo 2: Explorar secciones nearby

```bash
# Obtener 10 secciones a 2km de distancia
curl "http://localhost:8000/api/sections/nearby/41.4036/2.1744?radius_km=2"

# Iterar sobre cada sección para análisis detallado
for section in $(curl -s "..." | jq -r '.sections[].geometry'); do
  # Procesar cada sección...
done
```

---

## 🔒 Authentication

Endpoints sin autenticación requerida (public API).

Para producción, se recomienda:
- Agregar API Key (FastAPI dependency)
- Usar OAuth + JWT tokens
- Rate limiting

---

## 📊 Performance Tips

1. **Cache**: Resultados de demographics se cachean 1 hora
2. **Índices**: PostGIS índices GIST aceleran queries espaciales
3. **Radius**: Usar radius_km pequeños (<5km) para mejor performance
4. **Batch**: El endpoint nearby retorna máximo 100 secciones

---

## 🔄 Webhooks (Futuro)

POST `/api/webhooks/section-update`

Notificaciones cuando hay cambios en datos de una sección.

---

## 📖 Swagger/OpenAPI

Documentación interactiva disponible en:
```
http://localhost:8000/docs
```

Allí puedes probar todos los endpoints directamente.

---

**Last Updated**: 2024-03-05  
**API Version**: v1.0

# 🚀 SUPABASE SETUP GUIDE

Guía paso a paso para configurar Supabase y subir los datos del INE.

---

## 📋 Pre-requisitos

- Cuenta GitHub (para login)
- Credenciales de base de datos (las crearás en este proceso)
- ~1-2 horas para la primera carga de datos

---

## 1️⃣ Crear Proyecto Supabase

### 1.1 Ir a Supabase

```
https://supabase.com/dashboard
```

### 1.2 Click en "New Project"

- **Name**: `houseing` (o el que prefieras)
- **Database Password**: Establece una contraseña segura (copiarla en seguro)
- **Region**: Selecciona la más cercana a tu ubicación (ej: `eu-west-1` para España)
- Click **Create new project**

⏳ Espera a que se inicie (2-3 minutos)

### 1.3 Obtener Credenciales

Una vez creado, ve a **Settings > API**:

```
SUPABASE_URL = https://[PROJECT-ID].supabase.co
SUPABASE_KEY = eyJhbGci... (Copiar "anon key" por ahora)
```

Luego ve a **Settings > Database >Connection string > URI**:

```
DATABASE_URL = postgresql://postgres:[PASSWORD]@db.[PROJECT-ID].supabase.co:5432/postgres
```

> ⚠️ Reemplaza `[PASSWORD]` con la contraseña que estableciste

---

## 2️⃣ Preparar Datos INE

### 2.1 Descargar Shapefile

Del INE (Instituto Nacional de Estadística):
- Web: https://www.ine.es/prodyser/cartogr.htm
- Carpeta: "Secciones censales"
- Archivo: `SECC_CE_20250101.shp` (+ .dbf, .shx, .prj)

Descargar a: `C:\Users\mateo\Downloads\seccionado_2025\`

### 2.2 Actualizar `test.py` (raíz del proyecto)

Asegúrate de que apunta a tu directorio de descargas:

```python
RUTA_SHAPEFILE = r"C:\Users\mateo\Downloads\seccionado_2025\España_Seccionado2025_ETRS89H30\SECC_CE_20250101.shp"
```

---

## 3️⃣ Crear .env

En la raíz del proyecto (`c:\Users\mateo\Proyectos\Houseing\`):

```bash
cp .env.example .env
```

Edita `.env` con tus credenciales:

```dotenv
# === SUPABASE CONFIG ===
SUPABASE_URL=https://your-project.supabase.co
SUPABASE_KEY=your_supabase_anon_key_here
DATABASE_URL=postgresql://postgres.your_project:YOUR_PASSWORD@aws-1-eu-west-1.pooler.supabase.com:6543/postgres

# === GOOGLE MAPS ===
GOOGLE_MAPS_API_KEY=your_google_maps_api_key_here

# === GITHUB ===
GITHUB_TOKEN=your_github_personal_access_token_here
```

> ⚠️ **NUNCA** comitas `.env` a Git (ya está en `.gitignore`)

---

## 4️⃣ Instalar Dependencias

```bash
cd c:\Users\mateo\Proyectos\Houseing
pip install -r requirements.txt geopandas shapely
```

Si tienes problemas con GeoPandas en Windows:

```bash
# Especificación de versiones compatibles
pip install geopandas==0.14.0 shapely==2.0.0
```

---

## 5️⃣ Subir Datos del INE

⏰ **Esto tarda 15-45 minutos** dependiendo de tu conexión

```bash
python test.py
```

**Qué hace:**
1. Lee el shapefile del INE (36,554 secciones)
2. Transforma coordinadas a WGS84 (SRID 4326)
3. Renombra columnas
4. **Sube a Supabase en bloques de 100**
5. Crea tabla `ine_secciones` con geometría PostGIS
6. Crea índice GIST para queries espaciales rápidas

**Output esperado:**
```
1. Conectando a Supabase...
2. Leyendo el archivo del INE...
   ✔️ Archivo leído. Registros: 36554
3. Transformando coordenadas a formato Web (EPSG:4326)...
   ✔️ Coordenadas transformadas.
4. Renombrando columnas...
5. Subiendo a Supabase (puede tardar 5-15 minutos)...
   ✔️ Bloque 1 subido.
   ✔️ Bloque 2 subido.
   ...
✅ ¡Éxito! El mapa de toda España ya está en tu Supabase.
```

Si se corta: **Simplemente ejecuta de nuevo** (retoma desde donde se quedó).

---

## 6️⃣ Verificar en Supabase Dashboard

Una vez terminada la carga:

1. Ve a: https://supabase.com/dashboard
2. Tu proyecto → **Table Editor**
3. Deberías ver tabla `ine_secciones` con ~36,554 filas
4. Columnas: `id`, `municipio`, `seccion_censal`, `provincia`, `comunidad_autonoma`, `geometry`

---

## 7️⃣ Configurar Índice Espacial (Opcional pero Recomendado)

Va a mejorar la velocidad de las queries PostGIS.

En Supabase → **SQL Editor**, ejecuta:

```sql
-- Crear índice GIST si no existe
CREATE INDEX IF NOT EXISTS idx_ine_secciones_geometry 
ON public.ine_secciones 
USING GIST(geometry);

-- Crear índices textuales para búsquedas faster
CREATE INDEX IF NOT EXISTS idx_municipio ON public.ine_secciones(municipio);
CREATE INDEX IF NOT EXISTS idx_provincia ON public.ine_secciones(provincia);
```

---

## 8️⃣ Probar Conexión Backend

```bash
python -m backend.scripts.test_connection
```

Expected output:
```
===============================================================================
🔍 TESTING SUPABASE CONNECTION
===============================================================================
📋 Environment Variables:
   ✔️ SUPABASE_URL: https://gckcrlizwaciyktmmmrh.supabase.co
   ✔️ DATABASE_URL configurada
📊 Checking INE Data Table...
   ✔️ Table 'ine_secciones' exists
   ✔️ Total sections: 36,554
   ✔️ Geometry type: ST_MultiPolygon
   ✔️ Spatial index (GIST) exists
   ✔️ Sample section: 2807901001 (MADRID, MADRID)
===============================================================================
✅ ALL TESTS PASSED!
===============================================================================
```

---

## 9️⃣ Troubleshooting

### Error: "FATAL: password authentication failed"

**Causa**: Contraseña incorrecta en DATABASE_URL

**Solución**:
1. Vuelve al dashboard de Supabase
2. **Settings > Database Password**
3. Si la olvidaste: **Reset database password**
4. Copia la nueva contraseña a `.env`

### Error: "coul d not translate host name"

**Causa**: Punto de conexión incorrecto o red sin acceso

**Soluciones**:
1. Verifica el hostname:
   - Directo: `db.[PROJECT-ID].supabase.co`
   - Pooler: `aws-1-eu-west-1.pooler.supabase.com` (recomendado para aplicaciones)

2. Comprueba tu conexión de red:
   ```bash
   ping google.com  # ¿Tienes internet?
   ```

3. Si usas VPN corporate: Algunos bloquean conexiones a Supabase

### Error: "Table ine_secciones not found"

**Causa**: La carga no completó

**Solución**: Ejecuta `python test.py` de nuevo (retoma desde donde se quedó)

### Error: "Timeout" durante la carga

**Causa**: Límite de tiempo del pooler de Supabase (free tier)

**Solución**: Usa la versión directa del script con reintentos (ya incluido):
```bash
python test.py
# Si se corta, vuelve a ejecutar
```

---

## 🔐 Seguridad

### Credenciales

- ✅ Guardar `.env` **localmente solo** (no en Git)
- ✅ Usar **Service Role Key** para backend (no Anon Key)
- ✅ Cambiar PASSWORD periódicamente
- ❌ NO compartir DATABASE_URL por email/Slack

### Supabase

- Ve a **Settings > Auth** para cambiar políticas si lo necesitas
- Ve a **Settings > Security** para verificar SSO

---

## 📊 Datos de Ejemplo

Una vez configurado, prueba con estas coordenadas:

| Lugar | Lat | Lng | Municipio |
|-------|-----|-----|-----------|
| Madrid (Puerta del Sol) | 40.4168 | -3.7038 | MADRID |
| Barcelona (Sagrada Familia) | 41.4036 | 2.1744 | BARCELONA |
| Valencia (Ciudad de las Artes) | 39.4603 | -0.3779 | VALENCIA |
| Sevilla (Catedral) | 37.3891 | -5.9845 | SEVILLA |

Ejemplo:
```bash
curl http://localhost:8000/api/demographics/40.4168/-3.7038
```

---

## ✅ Checklist Final

- [ ] Proyecto Supabase creado
- [ ] Credenciales copiadas a `.env`
- [ ] Shapefile INE descargado
- [ ] `test.py` ejecutado correctamente (36,554+ secciones)
- [ ] Backend test_connection.py pasa ✅
- [ ] Tabla visible en Supabase Dashboard
- [ ] Índices GIST creados
- [ ] Endpoints de API responden

---

## 📞 Soporte

Si algo no funciona:

1. Revisa los **logs** de test_connection.py
2. Verifica que DATABASE_URL es correcto
3. Comprueba en Supabase Dashboard que la tabla existe
4. Abre un issue en GitHub

---

**Next Step**: Lanza el backend y frontend (ver [README.md](../README.md))

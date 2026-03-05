import { useState } from 'react'
import { geocode, searchPlaces } from '../utils/api'
import MapView from './MapView'
import MetricsPanel from './MetricsPanel'

const BUSINESS_TYPES = [
  { value: 'restaurant', label: 'Restaurante' },
  { value: 'peluquería', label: 'Peluquería' },
  { value: 'farmacia', label: 'Farmacia' },
  { value: 'supermercado', label: 'Supermercado' },
  { value: 'gimnasio', label: 'Gimnasio' },
  { value: 'cafetería', label: 'Cafetería' },
  { value: 'bar', label: 'Bar' },
  { value: 'clínica', label: 'Clínica' },
]

function calcISC(numCompetitors, radiusMeters) {
  const radiusKm = radiusMeters / 1000
  const area = Math.PI * radiusKm * radiusKm
  const population = area * 500
  const factorRadio = radiusMeters / 500
  const isc = (numCompetitors * factorRadio) / population
  return Math.min(isc, 10)
}

export default function ExplorerTab() {
  const [businessType, setBusinessType] = useState('restaurant')
  const [zone, setZone] = useState('')
  const [radius, setRadius] = useState(500)
  const [loading, setLoading] = useState(false)
  const [center, setCenter] = useState([40.4168, -3.7038])
  const [competitors, setCompetitors] = useState([])
  const [metrics, setMetrics] = useState(null)
  const [error, setError] = useState(null)

  async function handleAnalyze() {
    if (!zone.trim()) return
    setLoading(true)
    setError(null)
    try {
      const geo = await geocode(zone)
      const lat = geo.lat
      const lon = geo.lng || geo.lon
      if (!lat || !lon) {
        setError('No se pudo geocodificar la zona.')
        setLoading(false)
        return
      }

      setCenter([lat, lon])

      const data = await searchPlaces({ query: businessType, lat, lon, radius })
      const comps = data.places || []
      setCompetitors(comps)

      const isc = data.isc_score != null ? data.isc_score : calcISC(comps.length, radius)
      const opportunity = data.opportunity || getOpportunity(isc)
      const viability = data.viability_index != null ? data.viability_index : calcViability(isc)

      setMetrics({
        competitors_count: comps.length,
        isc,
        opportunity,
        viability_index: viability
      })
    } catch (e) {
      setError('Error al analizar la zona: ' + e.message)
    } finally {
      setLoading(false)
    }
  }

  function getOpportunity(isc) {
    if (isc < 0.05) return 'MUY ALTA'
    if (isc < 0.1) return 'ALTA'
    if (isc < 0.2) return 'MEDIA'
    return 'BAJA'
  }

  function calcViability(isc) {
    return Math.max(0, Math.min(10, 10 - isc * 20))
  }

  const selectStyle = {
    width: '100%',
    padding: '10px 12px',
    background: 'var(--bg-main)',
    border: '1px solid var(--border)',
    borderRadius: 6,
    color: 'var(--text)',
    fontSize: 13,
    fontFamily: "'Outfit', sans-serif",
    outline: 'none',
    cursor: 'pointer'
  }

  const inputStyle = {
    ...selectStyle,
    cursor: 'text'
  }

  return (
    <div style={{
      display: 'flex',
      height: 'calc(100vh - 60px)',
      position: 'relative',
      zIndex: 1
    }}>
      {/* SIDEBAR */}
      <div style={{
        width: 280,
        minWidth: 280,
        background: 'var(--bg-panel)',
        borderRight: '1px solid var(--border)',
        padding: 20,
        display: 'flex',
        flexDirection: 'column',
        gap: 16,
        overflowY: 'auto'
      }}>
        <div style={{
          fontFamily: "'Space Mono', monospace",
          fontSize: 11,
          color: 'var(--cyan)',
          letterSpacing: 2,
          textTransform: 'uppercase'
        }}>
          Explorador de Zonas
        </div>

        {/* Business type */}
        <div>
          <label style={{ fontSize: 12, color: 'var(--text-dim)', marginBottom: 6, display: 'block' }}>
            Tipo de negocio
          </label>
          <select
            value={businessType}
            onChange={e => setBusinessType(e.target.value)}
            style={selectStyle}
          >
            {BUSINESS_TYPES.map(b => (
              <option key={b.value} value={b.value}>{b.label}</option>
            ))}
          </select>
        </div>

        {/* Zone */}
        <div>
          <label style={{ fontSize: 12, color: 'var(--text-dim)', marginBottom: 6, display: 'block' }}>
            Zona
          </label>
          <input
            type="text"
            value={zone}
            onChange={e => setZone(e.target.value)}
            placeholder="Ej: Gracia, Barcelona"
            style={inputStyle}
            onKeyDown={e => e.key === 'Enter' && handleAnalyze()}
          />
        </div>

        {/* Radius */}
        <div>
          <label style={{ fontSize: 12, color: 'var(--text-dim)', marginBottom: 6, display: 'block' }}>
            Radio: {radius}m
          </label>
          <input
            type="range"
            min={250}
            max={2000}
            step={50}
            value={radius}
            onChange={e => setRadius(Number(e.target.value))}
            style={{
              width: '100%',
              accentColor: 'var(--cyan)'
            }}
          />
          <div style={{
            display: 'flex',
            justifyContent: 'space-between',
            fontSize: 10,
            color: 'var(--text-dim)',
            marginTop: 4
          }}>
            <span>250m</span>
            <span>2000m</span>
          </div>
        </div>

        {/* Button */}
        <button
          onClick={handleAnalyze}
          disabled={loading || !zone.trim()}
          style={{
            width: '100%',
            padding: '12px 16px',
            background: loading ? 'var(--border)' : 'linear-gradient(135deg, var(--cyan), var(--blue))',
            border: 'none',
            borderRadius: 8,
            color: '#fff',
            fontWeight: 600,
            fontSize: 13,
            fontFamily: "'Space Mono', monospace",
            letterSpacing: 1,
            cursor: loading ? 'wait' : 'pointer',
            transition: 'all 0.2s ease',
            opacity: !zone.trim() ? 0.5 : 1
          }}
        >
          {loading ? (
            <span style={{ display: 'flex', alignItems: 'center', justifyContent: 'center', gap: 8 }}>
              <Spinner /> ANALIZANDO...
            </span>
          ) : 'ANALIZAR ZONA'}
        </button>

        {error && (
          <div style={{
            padding: 10,
            background: 'rgba(255,68,68,0.1)',
            border: '1px solid var(--red)',
            borderRadius: 6,
            color: 'var(--red)',
            fontSize: 12
          }}>
            {error}
          </div>
        )}

        {/* Legend */}
        <div style={{ marginTop: 'auto', paddingTop: 16 }}>
          <div style={{
            fontFamily: "'Space Mono', monospace",
            fontSize: 10,
            color: 'var(--text-dim)',
            letterSpacing: 1,
            marginBottom: 8,
            textTransform: 'uppercase'
          }}>
            Leyenda ISC
          </div>
          <LegendItem color="var(--green)" label="Baja saturación (oportunidad alta)" />
          <LegendItem color="var(--yellow)" label="Saturación media" />
          <LegendItem color="var(--red)" label="Alta saturación (riesgo)" />
        </div>
      </div>

      {/* MAP */}
      <div style={{ flex: 1, position: 'relative' }}>
        <MapView center={center} zoom={14} competitors={competitors} />
      </div>

      {/* METRICS */}
      <div style={{
        width: 260,
        minWidth: 260,
        background: 'var(--bg-panel)',
        borderLeft: '1px solid var(--border)'
      }}>
        <MetricsPanel data={metrics} />
      </div>
    </div>
  )
}

function Spinner() {
  return (
    <svg width="16" height="16" viewBox="0 0 24 24" style={{ animation: 'spin 1s linear infinite' }}>
      <style>{`@keyframes spin { to { transform: rotate(360deg) } }`}</style>
      <circle cx="12" cy="12" r="10" fill="none" stroke="currentColor" strokeWidth="3" strokeDasharray="31.4 31.4" strokeLinecap="round" />
    </svg>
  )
}

function LegendItem({ color, label }) {
  return (
    <div style={{ display: 'flex', alignItems: 'center', gap: 8, marginBottom: 6 }}>
      <span style={{
        width: 8,
        height: 8,
        borderRadius: '50%',
        background: color,
        flexShrink: 0
      }} />
      <span style={{ fontSize: 11, color: 'var(--text-dim)' }}>{label}</span>
    </div>
  )
}

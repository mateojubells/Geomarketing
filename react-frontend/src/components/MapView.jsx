import { useEffect, useRef } from 'react'
import L from 'leaflet'
import 'leaflet/dist/leaflet.css'

const TILE_URL = 'https://cartodb-basemaps-{s}.global.ssl.fastly.net/dark_all/{z}/{x}/{y}.png'

export default function MapView({ center, zoom = 14, competitors = [] }) {
  const mapRef = useRef(null)
  const mapInstance = useRef(null)

  function iscColor(isc) {
    if (isc < 0.08) return '#00FF88'
    if (isc < 0.15) return '#00CC66'
    if (isc < 0.25) return '#FFD700'
    return '#FF4444'
  }

  // Init map
  useEffect(() => {
    if (!mapRef.current || mapInstance.current) return
    mapInstance.current = L.map(mapRef.current, {
      zoomControl: false
    }).setView(center || [40.4168, -3.7038], zoom)

    L.control.zoom({ position: 'topright' }).addTo(mapInstance.current)
    L.tileLayer(TILE_URL, { attribution: '&copy; CartoDB' }).addTo(mapInstance.current)

    return () => {
      if (mapInstance.current) {
        mapInstance.current.remove()
        mapInstance.current = null
      }
    }
  }, [])

  // Update center
  useEffect(() => {
    if (mapInstance.current && center) {
      mapInstance.current.setView(center, zoom)
    }
  }, [center, zoom])

  // Paint competitors
  useEffect(() => {
    if (!mapInstance.current) return
    mapInstance.current.eachLayer(l => {
      if (l._isCompetitor) mapInstance.current.removeLayer(l)
    })
    competitors.forEach(c => {
      if (!c.lat && !c.latitude) return
      const lat = c.lat || c.latitude
      const lon = c.lng || c.lon || c.longitude
      if (!lat || !lon) return
      const circle = L.circleMarker([lat, lon], {
        radius: 6,
        color: '#0066FF',
        fillColor: '#0066FF',
        fillOpacity: 0.8,
        weight: 1
      }).addTo(mapInstance.current)
      circle._isCompetitor = true
      if (c.name) circle.bindPopup(`<b>${c.name}</b><br/>${c.vicinity || c.address || ''}`)
    })
  }, [competitors])

  return (
    <div
      ref={mapRef}
      style={{
        width: '100%',
        height: '100%',
        minHeight: 400,
        borderRadius: 8,
        border: '1px solid var(--border)'
      }}
    />
  )
}

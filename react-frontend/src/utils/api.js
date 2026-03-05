const BASE = ''

async function requestJson(url, options) {
  const response = await fetch(`${BASE}${url}`, options)
  const raw = await response.text()
  const payload = raw ? safeParseJson(raw) : null

  if (!response.ok) {
    const detail = payload?.detail || payload?.message || `HTTP ${response.status}`
    throw new Error(detail)
  }

  if (payload === null) {
    throw new Error('Respuesta vacía del servidor')
  }

  return payload
}

function safeParseJson(text) {
  try {
    return JSON.parse(text)
  } catch {
    return null
  }
}

export async function searchPlaces({ query, lat, lon, radius }) {
  return requestJson('/api/places/search', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      business_type: query,
      lat,
      lng: lon,
      radius_m: radius
    })
  })
}

export async function geocode(q) {
  return requestJson(`/api/places/geocode?address=${encodeURIComponent(q)}`)
}

export async function sendChat(message, sessionId) {
  return requestJson('/api/chat', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ message, session_id: sessionId })
  })
}

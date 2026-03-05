import { useState, useRef, useEffect } from 'react'
import { sendChat } from '../utils/api'
import MapView from './MapView'
import MetricsPanel from './MetricsPanel'

const SUGGESTIONS = [
  'Cafetería en Gracia, Barcelona',
  'Peluquería en Málaga',
  'Restaurante en Salamanca',
]

function generateId() {
  return 'sess_' + Math.random().toString(36).slice(2, 10)
}

export default function ChatTab() {
  const [messages, setMessages] = useState([
    {
      role: 'assistant',
      content: '¡Hola! Soy **OJEADOR AI**, tu asistente de geomarketing. Dime qué tipo de negocio quieres abrir y en qué zona de España, y te haré un análisis completo de la competencia y oportunidad.',
      timestamp: new Date()
    }
  ])
  const [input, setInput] = useState('')
  const [loading, setLoading] = useState(false)
  const [sessionId] = useState(generateId)
  const messagesEndRef = useRef(null)
  const inputRef = useRef(null)

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' })
  }, [messages, loading])

  async function handleSend(text) {
    const msg = (text || input).trim()
    if (!msg || loading) return

    const userMsg = { role: 'user', content: msg, timestamp: new Date() }
    setMessages(prev => [...prev, userMsg])
    setInput('')
    setLoading(true)

    try {
      const data = await sendChat(msg, sessionId)
      const assistantMsg = {
        role: 'assistant',
        content: data.reply || 'Sin respuesta del servidor.',
        timestamp: new Date(),
        mapData: extractMapData(data.map_commands),
        dataCards: data.data_cards || []
      }
      setMessages(prev => [...prev, assistantMsg])
    } catch (e) {
      setMessages(prev => [...prev, {
        role: 'assistant',
        content: `Error del backend: ${e.message}`,
        timestamp: new Date()
      }])
    } finally {
      setLoading(false)
    }
  }

  function extractMapData(commands) {
    if (!commands || commands.length === 0) return null
    
    // Buscar comandos ZOOM_TO o ADD_MARKERS para extraer coordenadas y competidores
    for (const cmd of commands) {
      if (cmd.command === 'zoom_to' && cmd.params) {
        return {
          lat: cmd.params.lat,
          lng: cmd.params.lng,
          lon: cmd.params.lng,
          zoom: cmd.params.zoom || 15,
          competitors: cmd.params.markers || []
        }
      }
      if (cmd.command === 'add_markers' && cmd.params) {
        return {
          lat: cmd.params.center_lat || 40.4168,
          lng: cmd.params.center_lng || -3.7038,
          lon: cmd.params.center_lng || -3.7038,
          zoom: 15,
          competitors: cmd.params.markers || []
        }
      }
    }
    return null
  }

  function handleKeyDown(e) {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault()
      handleSend()
    }
  }

  return (
    <div style={{
      display: 'flex',
      flexDirection: 'column',
      height: 'calc(100vh - 60px)',
      position: 'relative',
      zIndex: 1
    }}>
      {/* HEADER */}
      <div style={{
        padding: '14px 24px',
        background: 'var(--bg-panel)',
        borderBottom: '1px solid var(--border)',
        display: 'flex',
        alignItems: 'center',
        gap: 12
      }}>
        <div style={{
          width: 36,
          height: 36,
          borderRadius: '50%',
          background: 'rgba(0,212,255,0.1)',
          border: '1px solid var(--cyan)',
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'center',
          fontSize: 18,
          boxShadow: '0 0 12px rgba(0,212,255,0.2)'
        }}>
          🔍
        </div>
        <div>
          <div style={{
            fontFamily: "'Space Mono', monospace",
            fontSize: 14,
            color: 'var(--text)',
            fontWeight: 600
          }}>
            OJEADOR AI
          </div>
          <div style={{ display: 'flex', alignItems: 'center', gap: 6 }}>
            <span style={{
              width: 6,
              height: 6,
              borderRadius: '50%',
              background: 'var(--green)',
              animation: 'blink 1.5s infinite'
            }} />
            <span style={{ fontSize: 11, color: 'var(--green)' }}>ONLINE</span>
          </div>
        </div>
      </div>

      {/* MESSAGES AREA */}
      <div style={{
        flex: 1,
        overflowY: 'auto',
        padding: '20px 24px',
        display: 'flex',
        flexDirection: 'column',
        gap: 16
      }}>
        {messages.map((msg, i) => (
          <MessageBubble key={i} msg={msg} />
        ))}
        {loading && <TypingIndicator />}
        <div ref={messagesEndRef} />
      </div>

      {/* SUGGESTIONS */}
      {messages.length <= 1 && (
        <div style={{
          padding: '0 24px 12px',
          display: 'flex',
          gap: 8,
          flexWrap: 'wrap'
        }}>
          {SUGGESTIONS.map(s => (
            <button
              key={s}
              onClick={() => handleSend(s)}
              style={{
                padding: '8px 14px',
                background: 'rgba(0,212,255,0.08)',
                border: '1px solid var(--border)',
                borderRadius: 20,
                color: 'var(--cyan)',
                fontSize: 12,
                cursor: 'pointer',
                fontFamily: "'Outfit', sans-serif",
                transition: 'all 0.2s ease'
              }}
              onMouseEnter={e => {
                e.target.style.borderColor = 'var(--cyan)'
                e.target.style.background = 'rgba(0,212,255,0.15)'
              }}
              onMouseLeave={e => {
                e.target.style.borderColor = 'var(--border)'
                e.target.style.background = 'rgba(0,212,255,0.08)'
              }}
            >
              {s}
            </button>
          ))}
        </div>
      )}

      {/* INPUT */}
      <div style={{
        padding: '14px 24px',
        background: 'var(--bg-panel)',
        borderTop: '1px solid var(--border)',
        display: 'flex',
        gap: 10,
        alignItems: 'flex-end'
      }}>
        <textarea
          ref={inputRef}
          value={input}
          onChange={e => setInput(e.target.value)}
          onKeyDown={handleKeyDown}
          placeholder="Escribe tu consulta de geomarketing..."
          rows={1}
          style={{
            flex: 1,
            padding: '10px 14px',
            background: 'var(--bg-main)',
            border: '1px solid var(--border)',
            borderRadius: 8,
            color: 'var(--text)',
            fontSize: 14,
            fontFamily: "'Outfit', sans-serif",
            resize: 'none',
            outline: 'none',
            lineHeight: 1.5
          }}
          onFocus={e => e.target.style.borderColor = 'var(--cyan)'}
          onBlur={e => e.target.style.borderColor = 'var(--border)'}
        />
        <button
          onClick={() => handleSend()}
          disabled={loading || !input.trim()}
          style={{
            padding: '10px 16px',
            background: (loading || !input.trim()) ? 'var(--border)' : 'linear-gradient(135deg, var(--cyan), var(--blue))',
            border: 'none',
            borderRadius: 8,
            color: '#fff',
            fontSize: 16,
            cursor: (loading || !input.trim()) ? 'default' : 'pointer',
            transition: 'all 0.2s ease',
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'center',
            minWidth: 44,
            height: 40
          }}
          onMouseEnter={e => {
            if (!loading && input.trim()) {
              e.target.style.boxShadow = '0 0 16px rgba(0,212,255,0.4)'
            }
          }}
          onMouseLeave={e => {
            e.target.style.boxShadow = 'none'
          }}
        >
          →
        </button>
      </div>
    </div>
  )
}

function MessageBubble({ msg }) {
  const isUser = msg.role === 'user'

  return (
    <div style={{
      display: 'flex',
      flexDirection: 'column',
      alignItems: isUser ? 'flex-end' : 'flex-start',
      animation: 'fadeInUp 0.3s ease'
    }}>
      <div style={{
        maxWidth: '75%',
        padding: '12px 16px',
        borderRadius: isUser ? '14px 14px 4px 14px' : '14px 14px 14px 4px',
        background: isUser ? 'rgba(0,102,255,0.15)' : 'var(--bg-panel)',
        border: isUser ? '1px solid rgba(0,212,255,0.3)' : '1px solid var(--border)',
        fontSize: 14,
        lineHeight: 1.6,
        whiteSpace: 'pre-wrap',
        wordBreak: 'break-word'
      }}>
        <SimpleMarkdown text={msg.content} />
      </div>

      {/* Embedded map if mapData exists */}
      {msg.mapData && (
        <div style={{
          width: '75%',
          marginTop: 10,
          borderRadius: 10,
          overflow: 'hidden',
          border: '1px solid var(--border)'
        }}>
          <div style={{ height: 350 }}>
            <MapView
              center={[msg.mapData.lat, msg.mapData.lng || msg.mapData.lon]}
              zoom={msg.mapData.zoom || 15}
              competitors={msg.mapData.competitors || []}
            />
          </div>
          {msg.dataCards && msg.dataCards.length > 0 && (
            <div style={{
              background: 'var(--bg-panel)',
              padding: '10px 14px',
              borderTop: '1px solid var(--border)',
              display: 'flex',
              gap: 10,
              flexWrap: 'wrap'
            }}>
              {msg.dataCards.map((card, i) => (
                <div key={i} style={{
                  flex: '1 1 100px',
                  padding: '10px',
                  background: 'rgba(10,22,40,0.5)',
                  border: '1px solid var(--border)',
                  borderRadius: 6,
                  textAlign: 'center'
                }}>
                  <div style={{ fontSize: 20, marginBottom: 4 }}>{card.icon || '📊'}</div>
                  <div style={{ fontSize: 11, color: 'var(--text-dim)', marginBottom: 4 }}>{card.title}</div>
                  <div style={{ fontSize: 16, fontWeight: 600, color: 'var(--cyan)' }}>{card.value}</div>
                </div>
              ))}
            </div>
          )}
        </div>
      )}

      <span style={{
        fontSize: 10,
        color: 'var(--text-dim)',
        marginTop: 4,
        opacity: 0.7
      }}>
        {msg.timestamp ? new Date(msg.timestamp).toLocaleTimeString('es-ES', { hour: '2-digit', minute: '2-digit' }) : ''}
      </span>
    </div>
  )
}

function SimpleMarkdown({ text }) {
  if (!text) return null
  // Very basic markdown: bold **text**
  const parts = text.split(/(\*\*[^*]+\*\*)/g)
  return (
    <>
      {parts.map((part, i) => {
        if (part.startsWith('**') && part.endsWith('**')) {
          return <strong key={i}>{part.slice(2, -2)}</strong>
        }
        return <span key={i}>{part}</span>
      })}
    </>
  )
}

function TypingIndicator() {
  return (
    <div style={{
      display: 'flex',
      alignItems: 'flex-start',
      animation: 'fadeInUp 0.3s ease'
    }}>
      <div style={{
        padding: '12px 20px',
        borderRadius: '14px 14px 14px 4px',
        background: 'var(--bg-panel)',
        border: '1px solid var(--border)',
        display: 'flex',
        gap: 5,
        alignItems: 'center'
      }}>
        <DotAnim delay={0} />
        <DotAnim delay={150} />
        <DotAnim delay={300} />
      </div>
    </div>
  )
}

function DotAnim({ delay }) {
  return (
    <span style={{
      width: 7,
      height: 7,
      borderRadius: '50%',
      background: 'var(--cyan)',
      display: 'inline-block',
      animation: `blink 1.2s ${delay}ms infinite`
    }} />
  )
}

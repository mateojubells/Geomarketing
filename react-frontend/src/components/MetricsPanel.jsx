export default function MetricsPanel({ data }) {
  if (!data) {
    return (
      <div style={{
        display: 'flex',
        alignItems: 'center',
        justifyContent: 'center',
        height: '100%',
        color: 'var(--text-dim)',
        fontStyle: 'italic',
        fontSize: 14,
        textAlign: 'center',
        padding: 24
      }}>
        Analiza una zona para ver métricas
      </div>
    )
  }

  const {
    competitors_count = 0,
    isc = 0,
    opportunity = 'N/A',
    viability_index = 0,
  } = data

  function oppColor(opp) {
    const o = (opp || '').toUpperCase()
    if (o === 'MUY ALTA' || o === 'ALTA') return 'var(--green)'
    if (o === 'MEDIA') return 'var(--yellow)'
    return 'var(--red)'
  }

  function iscBarColor(val) {
    if (val < 0.08) return 'var(--green)'
    if (val < 0.15) return 'var(--cyan)'
    if (val < 0.25) return 'var(--yellow)'
    return 'var(--red)'
  }

  const cardStyle = {
    background: 'rgba(10,22,40,0.7)',
    backdropFilter: 'blur(12px)',
    WebkitBackdropFilter: 'blur(12px)',
    border: '1px solid var(--border)',
    borderRadius: 10,
    padding: '16px 14px',
    marginBottom: 10
  }

  const labelStyle = {
    fontFamily: "'Space Mono', monospace",
    fontSize: 10,
    color: 'var(--text-dim)',
    letterSpacing: 1.5,
    marginBottom: 8,
    textTransform: 'uppercase'
  }

  return (
    <div style={{ padding: 12, overflowY: 'auto', height: '100%' }}>
      <div style={{
        fontFamily: "'Space Mono', monospace",
        fontSize: 11,
        color: 'var(--cyan)',
        letterSpacing: 2,
        marginBottom: 14,
        textTransform: 'uppercase'
      }}>
        Métricas
      </div>

      {/* Competitors */}
      <div style={cardStyle}>
        <div style={labelStyle}>Competidores</div>
        <div style={{ fontSize: 32, fontWeight: 700, color: 'var(--cyan)' }}>
          {competitors_count}
        </div>
      </div>

      {/* ISC */}
      <div style={cardStyle}>
        <div style={labelStyle}>ISC Score</div>
        <div style={{ fontSize: 28, fontWeight: 700, color: iscBarColor(isc), marginBottom: 8 }}>
          {typeof isc === 'number' ? isc.toFixed(3) : isc}
        </div>
        <div style={{
          width: '100%',
          height: 5,
          background: 'var(--bg-main)',
          borderRadius: 3,
          overflow: 'hidden'
        }}>
          <div style={{
            width: `${Math.min(isc * 100 / 0.5, 100)}%`,
            height: '100%',
            background: iscBarColor(isc),
            borderRadius: 3,
            transition: 'width 0.5s ease'
          }} />
        </div>
      </div>

      {/* Opportunity */}
      <div style={cardStyle}>
        <div style={labelStyle}>Oportunidad</div>
        <span style={{
          display: 'inline-block',
          padding: '4px 12px',
          borderRadius: 6,
          fontSize: 13,
          fontWeight: 600,
          color: '#050A14',
          background: oppColor(opportunity)
        }}>
          {opportunity}
        </span>
      </div>

      {/* Viability */}
      <div style={cardStyle}>
        <div style={labelStyle}>Viabilidad</div>
        <div style={{ fontSize: 28, fontWeight: 700, color: 'var(--text)', marginBottom: 8 }}>
          {typeof viability_index === 'number' ? viability_index.toFixed(1) : viability_index}
          <span style={{ fontSize: 14, color: 'var(--text-dim)', fontWeight: 400 }}> / 10</span>
        </div>
        <div style={{
          width: '100%',
          height: 5,
          background: 'var(--bg-main)',
          borderRadius: 3,
          overflow: 'hidden'
        }}>
          <div style={{
            width: `${Math.min((viability_index || 0) * 10, 100)}%`,
            height: '100%',
            background: 'linear-gradient(90deg, var(--cyan), var(--blue))',
            borderRadius: 3,
            transition: 'width 0.5s ease'
          }} />
        </div>
      </div>
    </div>
  )
}

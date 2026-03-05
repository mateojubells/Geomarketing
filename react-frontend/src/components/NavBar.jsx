export default function NavBar({ activeTab, onTabChange }) {
  return (
    <nav style={{
      display: 'flex',
      alignItems: 'center',
      justifyContent: 'space-between',
      height: 60,
      padding: '0 24px',
      background: 'var(--bg-panel)',
      borderBottom: '1px solid var(--border)',
      position: 'relative',
      zIndex: 10
    }}>
      <div style={{
        fontFamily: "'Space Mono', monospace",
        fontSize: 22,
        fontWeight: 700,
        color: 'var(--cyan)',
        letterSpacing: 3,
        display: 'flex',
        alignItems: 'center',
        gap: 8
      }}>
        OJEADOR
        <span style={{
          width: 8,
          height: 8,
          borderRadius: '50%',
          background: 'var(--green)',
          display: 'inline-block',
          animation: 'blink 1.5s infinite'
        }} />
      </div>

      <div style={{ display: 'flex', gap: 4 }}>
        <TabBtn
          label="🗺️ Explorador"
          active={activeTab === 'explorer'}
          onClick={() => onTabChange('explorer')}
        />
        <TabBtn
          label="🤖 Consultor IA"
          active={activeTab === 'chat'}
          onClick={() => onTabChange('chat')}
        />
      </div>
    </nav>
  )
}

function TabBtn({ label, active, onClick }) {
  return (
    <button
      onClick={onClick}
      style={{
        background: 'none',
        border: 'none',
        borderBottom: active ? '2px solid var(--cyan)' : '2px solid transparent',
        color: active ? 'var(--cyan)' : 'var(--text-dim)',
        fontFamily: "'Outfit', sans-serif",
        fontSize: 14,
        fontWeight: 500,
        padding: '8px 18px',
        cursor: 'pointer',
        transition: 'all 0.2s ease'
      }}
    >
      {label}
    </button>
  )
}

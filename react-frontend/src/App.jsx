import { useState } from 'react'
import NavBar from './components/NavBar'
import ExplorerTab from './components/ExplorerTab'
import ChatTab from './components/ChatTab'

function App() {
  const [activeTab, setActiveTab] = useState('explorer')

  return (
    <div style={{ position: 'relative', zIndex: 1, height: '100vh', display: 'flex', flexDirection: 'column' }}>
      <NavBar activeTab={activeTab} onTabChange={setActiveTab} />
      {activeTab === 'explorer' ? <ExplorerTab /> : <ChatTab />}
    </div>
  )
}

export default App

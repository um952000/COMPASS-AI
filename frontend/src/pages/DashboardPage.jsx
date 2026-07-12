import { useState } from 'react'
import { useAuth } from '../context/AuthContext'
import UploadForm  from '../components/UploadForm'
import SourceList  from '../components/SourceList'
import ChatWindow  from '../components/ChatWindow'
 
export default function DashboardPage() {
  const { user, logout }         = useAuth()
  const [refresh, setRefresh]    = useState(0)
  const [selected, setSelected]  = useState(null)
 
  const handleUploaded = () => {
    setRefresh(r => r + 1)   // triggers SourceList to reload
  }
 
  return (
    <div style={styles.shell}>
      {/* Top nav */}
      <header style={styles.nav}>
        <span style={styles.logo}>📚 COMPASS AI</span>
        <div style={styles.navRight}>
          <span style={{ fontSize: 14, color: '#6b7280' }}>Signed in as <strong>{user}</strong></span>
          <button style={styles.logoutBtn} onClick={logout}>Sign out</button>
        </div>
      </header>
 
      {/* Main two-column layout */}
      <main style={styles.main}>
        {/* Left panel — sources */}
        <aside style={styles.sidebar}>
          <h3 style={styles.panelTitle}>Upload</h3>
          <UploadForm onUploaded={handleUploaded} />
 
          <h3 style={{ ...styles.panelTitle, marginTop: 24 }}>Your sources</h3>
          {selected && (
            <div style={styles.selectedBanner}>
              Chatting about: <strong>{selected.title}</strong>
              <button style={styles.clearBtn} onClick={() => setSelected(null)}>✕</button>
            </div>
          )}
          <SourceList
            refresh={refresh}
            onSelect={setSelected}
            selectedId={selected?.id}
          />
        </aside>
 
        {/* Right panel — chat */}
        <section style={styles.chat}>
          <h3 style={styles.panelTitle}>Chat</h3>
          <ChatWindow selectedSource={selected} />
        </section>
      </main>
    </div>
  )
}
 
const styles = {
  shell:    { display: 'flex', flexDirection: 'column', height: '100vh', background: '#f9fafb' },
  nav:      { display: 'flex', alignItems: 'center', justifyContent: 'space-between',
              padding: '0 24px', height: 56, background: '#fff', borderBottom: '1px solid #e5e7eb' },
  logo:     { fontWeight: 700, fontSize: 18 },
  navRight: { display: 'flex', alignItems: 'center', gap: 16 },
  logoutBtn:{ padding: '6px 14px', background: 'transparent', border: '1px solid #d1d5db',
              borderRadius: 7, fontSize: 13, cursor: 'pointer' },
  main:     { display: 'flex', flex: 1, overflow: 'hidden', gap: 0 },
  sidebar:  { width: 340, flexShrink: 0, overflowY: 'auto', padding: 20,
              borderRight: '1px solid #e5e7eb', background: '#fff' },
  chat:     { flex: 1, display: 'flex', flexDirection: 'column', padding: 20, overflow: 'hidden' },
  panelTitle:{ margin: '0 0 12px', fontSize: 15, fontWeight: 700, color: '#111827' },
  selectedBanner: { display: 'flex', alignItems: 'center', justifyContent: 'space-between',
                    background: '#eff6ff', color: '#1e40af', fontSize: 13, borderRadius: 7,
                    padding: '6px 12px', marginBottom: 10 },
  clearBtn: { background: 'none', border: 'none', color: '#1e40af', cursor: 'pointer',
              fontSize: 15, lineHeight: 1, padding: 0 },
}

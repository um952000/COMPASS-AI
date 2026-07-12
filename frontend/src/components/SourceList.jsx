import { useEffect, useState, useCallback } from 'react'
import client from '../api/client'
 
// src/components/SourceList.jsx

const STATUS_STYLE = {
  pending:    { background: '#fef9c3', color: '#854d0e', label: 'Pending' },
  processing: { background: '#dbeafe', color: '#1e40af', label: 'Processing...' },
  completed:  { background: '#dcfce7', color: '#166534', label: 'Ready' },
  processed:  { background: '#dcfce7', color: '#166534', label: 'Ready' },   // ← add this
  failed:     { background: '#fee2e2', color: '#991b1b', label: 'Failed' },
  error:      { background: '#fee2e2', color: '#991b1b', label: 'Failed' },  // ← add this
}
 
const TYPE_ICON = {
  pdf: '📄', docx: '📝', audio: '🎙️', video: '🎬', youtube: '▶️',
}
 
export default function SourceList({ refresh, onSelect, selectedId }) {
  const [sources, setSources] = useState([])
 
  const load = useCallback(async () => {
    try {
      const res = await client.get('/sources/')
      setSources(res.data)
    } catch { /* ignore — interceptor handles 401 */ }
  }, [])
 
  useEffect(() => { load() }, [refresh, load])   // reload when parent signals a new upload
 
  useEffect(() => {
    // Poll only while something is still pending/processing
    const needsPoll = sources.some(s => ['pending', 'processing'].includes(s.status))
    if (!needsPoll) return
    const id = setInterval(load, 4000)
    return () => clearInterval(id)
  }, [sources, load])
 
  if (!sources.length) return (
    <p style={{ color: '#9ca3af', fontSize: 14, textAlign: 'center', marginTop: 12 }}>
      No sources yet — upload a file above.
    </p>
  )
 
  return (
    <div style={styles.list}>
      {sources.map(s => {
        const st = STATUS_STYLE[s.status] || STATUS_STYLE.pending
        const isSelected = s.id === selectedId
        return (
          <div
            key={s.id}
            // onClick={() => s.status === 'completed' && onSelect?.(s)}
            onClick={() => ['completed', 'processed'].includes(s.status) && onSelect?.(s)}
            style={{
              ...styles.item,
              borderColor: isSelected ? '#1a56db' : '#e5e7eb',
              background: isSelected ? '#eff6ff' : '#fff',
              cursor: s.status === 'completed' ? 'pointer' : 'default',
            }}
          >
            <span style={styles.icon}>{TYPE_ICON[s.source_type] || '📁'}</span>
            <div style={styles.meta}>
              <p style={styles.title}>{s.title}</p>
              {s.error_message && (
                <p style={styles.errMsg}>{s.error_message}</p>
              )}
            </div>
            <span style={{ ...styles.badge, background: st.background, color: st.color }}>
              {st.label}
            </span>
          </div>
        )
      })}
    </div>
  )
}
 
const styles = {
  list:   { display: 'flex', flexDirection: 'column', gap: 8 },
  item:   { display: 'flex', alignItems: 'center', gap: 10, padding: '10px 14px',
            borderRadius: 8, border: '1px solid', transition: 'all 0.15s' },
  icon:   { fontSize: 20, flexShrink: 0 },
  meta:   { flex: 1, minWidth: 0 },
  title:  { margin: 0, fontSize: 14, fontWeight: 500, color: '#111827',
            overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' },
  errMsg: { margin: '2px 0 0', fontSize: 12, color: '#b91c1c' },
  badge:  { flexShrink: 0, fontSize: 12, fontWeight: 600, padding: '3px 10px', borderRadius: 99 },
}
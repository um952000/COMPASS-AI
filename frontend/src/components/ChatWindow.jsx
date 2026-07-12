import { useState, useRef, useEffect } from 'react'
import client from '../api/client'
import Citation from './Citation'
 
export default function ChatWindow({ selectedSource }) {
  const [messages, setMessages] = useState([])
  const [input, setInput]       = useState('')
  const [loading, setLoading]   = useState(false)
  const bottomRef = useRef()
 
  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth' })
  }, [messages])
 
  const send = async () => {
    const q = input.trim()
    if (!q || loading) return
    setInput('')
    setMessages(prev => [...prev, { role: 'user', text: q }])
    setLoading(true)
    try {
      const res = await client.post('/chat/', {
        query: q,
        // optional: scope the search to one document
        source_id: selectedSource?.id,
      })
      setMessages(prev => [...prev, {
        role: 'assistant',
        text: res.data.answer,
        citations: res.data.citations,
      }])
    } catch {
      setMessages(prev => [...prev, {
        role: 'assistant',
        text: 'Something went wrong. Make sure Ollama is running (ollama serve).',
        citations: [],
      }])
    } finally {
      setLoading(false)
    }
  }
 
  return (
    <div style={styles.wrapper}>
      {/* Message history */}
      <div style={styles.history}>
        {messages.length === 0 && (
          <p style={styles.empty}>
            {selectedSource
              ? `Ask anything about "${selectedSource.title}"`
              : 'Upload a document above, then ask a question here.'}
          </p>
        )}
        {messages.map((m, i) => (
          <div key={i} style={{ ...styles.bubble, ...(m.role === 'user' ? styles.userBubble : styles.botBubble) }}>
            <p style={styles.msgText}>{m.text}</p>
            {m.citations?.length > 0 && (
              <div style={styles.citations}>
                {m.citations.map((c, j) => <Citation key={j} source={c} index={j + 1} />)}
              </div>
            )}
          </div>
        ))}
        {loading && (
          <div style={{ ...styles.bubble, ...styles.botBubble }}>
            <p style={{ ...styles.msgText, color: '#9ca3af' }}>Thinking...</p>
          </div>
        )}
        <div ref={bottomRef} />
      </div>
 
      {/* Input */}
      <div style={styles.inputRow}>
        <input
          style={styles.input}
          placeholder="Ask a question..."
          value={input}
          onChange={e => setInput(e.target.value)}
          onKeyDown={e => e.key === 'Enter' && !e.shiftKey && send()}
          disabled={loading}
        />
        <button style={styles.btn} onClick={send} disabled={loading || !input.trim()}>
          Send
        </button>
      </div>
    </div>
  )
}
 
const styles = {
  wrapper:   { display: 'flex', flexDirection: 'column', height: '100%' },
  history:   { flex: 1, overflowY: 'auto', padding: '12px 4px', display: 'flex',
               flexDirection: 'column', gap: 12 },
  empty:     { textAlign: 'center', color: '#9ca3af', fontSize: 14, marginTop: 40 },
  bubble:    { maxWidth: '85%', borderRadius: 10, padding: '10px 14px' },
  userBubble:{ alignSelf: 'flex-end', background: '#1a56db', color: '#fff' },
  botBubble: { alignSelf: 'flex-start', background: '#f3f4f6', color: '#111827' },
  msgText:   { margin: 0, fontSize: 14, lineHeight: 1.6, whiteSpace: 'pre-wrap' },
  citations: { marginTop: 8, display: 'flex', flexWrap: 'wrap' },
  inputRow:  { display: 'flex', gap: 8, padding: '12px 0 0', borderTop: '1px solid #e5e7eb' },
  input:     { flex: 1, padding: '10px 14px', borderRadius: 8, border: '1px solid #d1d5db',
               fontSize: 14, outline: 'none' },
  btn:       { padding: '10px 20px', background: '#1a56db', color: '#fff',
               border: 'none', borderRadius: 8, fontSize: 14, fontWeight: 600, cursor: 'pointer' },
}

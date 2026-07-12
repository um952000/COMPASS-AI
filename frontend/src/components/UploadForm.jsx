import { useState, useRef } from 'react'
import client from '../api/client'
 
const EXT_MAP = {
  pdf: 'pdf', docx: 'docx',
  mp3: 'audio', wav: 'audio', m4a: 'audio',
  mp4: 'video', mov: 'video', mkv: 'video',
}
 
function detectType(file) {
  const ext = file.name.split('.').pop().toLowerCase()
  return EXT_MAP[ext] || null
}
 
export default function UploadForm({ onUploaded }) {
  const [dragging, setDragging]   = useState(false)
  const [uploading, setUploading] = useState(false)
  const [url, setUrl]             = useState('')
  const [error, setError]         = useState('')
  const inputRef = useRef()
 
  const upload = async (file) => {
    const sourceType = detectType(file)
    if (!sourceType) {
      return setError('Unsupported file type. Use PDF, DOCX, MP3, WAV, MP4, or MOV.')
    }
    setError('')
    setUploading(true)
    try {
      const fd = new FormData()
      fd.append('file', file)
      fd.append('source_type', sourceType)
      fd.append('title', file.name)
      await client.post('/sources/', fd)
      onUploaded?.()
    } catch {
      setError('Upload failed. Make sure Django is running.')
    } finally {
      setUploading(false)
    }
  }
 
  const uploadUrl = async () => {
    if (!url.trim()) return
    setError('')
    setUploading(true)
    try {
      await client.post('/sources/', {
        source_type: 'youtube',
        title: url,
        url,
      })
      setUrl('')
      onUploaded?.()
    } catch {
      setError('Could not add YouTube link.')
    } finally {
      setUploading(false)
    }
  }
 
  const onDrop = e => {
    e.preventDefault()
    setDragging(false)
    const file = e.dataTransfer.files[0]
    if (file) upload(file)
  }
 
  return (
    <div>
      {/* File drop zone */}
      <div
        onClick={() => inputRef.current.click()}
        onDragOver={e => { e.preventDefault(); setDragging(true) }}
        onDragLeave={() => setDragging(false)}
        onDrop={onDrop}
        style={{
          ...styles.dropzone,
          borderColor: dragging ? '#1a56db' : '#d1d5db',
          background: dragging ? '#eff6ff' : '#f9fafb',
        }}
      >
        {uploading
          ? <p style={styles.hint}>Uploading...</p>
          : <>
              <p style={styles.icon}>📄</p>
              <p style={styles.hint}>Drag a file here or <span style={styles.link}>browse</span></p>
              <p style={styles.sub}>PDF, DOCX, MP3, WAV, MP4, MOV</p>
            </>
        }
        <input ref={inputRef} type="file" hidden
          accept=".pdf,.docx,.mp3,.wav,.m4a,.mp4,.mov,.mkv"
          onChange={e => e.target.files[0] && upload(e.target.files[0])} />
      </div>
 
      {/* YouTube URL */}
      <div style={styles.urlRow}>
        <input
          style={styles.urlInput}
          placeholder="Or paste a YouTube link..."
          value={url}
          onChange={e => setUrl(e.target.value)}
          onKeyDown={e => e.key === 'Enter' && uploadUrl()}
        />
        <button style={styles.urlBtn} onClick={uploadUrl} disabled={uploading || !url.trim()}>
          Add
        </button>
      </div>
 
      {error && <p style={styles.error}>{error}</p>}
    </div>
  )
}
 
const styles = {
  dropzone:  { border: '2px dashed', borderRadius: 10, padding: '28px 20px', textAlign: 'center',
               cursor: 'pointer', transition: 'all 0.2s', marginBottom: 12 },
  icon:      { fontSize: 28, margin: '0 0 6px' },
  hint:      { margin: '0 0 4px', fontSize: 14, color: '#374151', fontWeight: 500 },
  sub:       { margin: 0, fontSize: 12, color: '#9ca3af' },
  link:      { color: '#1a56db', textDecoration: 'underline' },
  urlRow:    { display: 'flex', gap: 8, marginBottom: 8 },
  urlInput:  { flex: 1, padding: '8px 12px', borderRadius: 7, border: '1px solid #d1d5db', fontSize: 14 },
  urlBtn:    { padding: '8px 18px', background: '#1a56db', color: '#fff', border: 'none',
               borderRadius: 7, fontSize: 14, fontWeight: 600, cursor: 'pointer' },
  error:     { background: '#fef2f2', color: '#b91c1c', padding: '7px 12px',
               borderRadius: 6, fontSize: 13, margin: '4px 0 0' },
}

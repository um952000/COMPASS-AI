export default function Citation({ source, index }) {
  const { title, source_type, page_number, timestamp_start, url, content_type } = source
 
  // Build a direct timestamp link for YouTube
  const tsLink = (source_type === 'youtube' || source_type === 'audio' || source_type === 'video')
    && timestamp_start != null
    ? (source_type === 'youtube' && url)
        ? `${url}&t=${Math.floor(timestamp_start)}s`
        : null
    : null
 
  const label = page_number
    ? `${title} — p.${page_number}`
    : timestamp_start != null
      ? `${title} — ${formatTime(timestamp_start)}`
      : title
 
  const icon = { text: '📄', table: '📊', image: '🖼️' }[content_type] || '📄'
 
  return (
    <span style={styles.chip}>
      {icon}{' '}
      {tsLink
        ? <a href={tsLink} target="_blank" rel="noreferrer" style={styles.link}>
            [{index}] {label}
          </a>
        : <span>[{index}] {label}</span>
      }
    </span>
  )
}
 
function formatTime(seconds) {
  const m = Math.floor(seconds / 60)
  const s = Math.floor(seconds % 60).toString().padStart(2, '0')
  return `${m}:${s}`
}
 
const styles = {
  chip: { display: 'inline-flex', alignItems: 'center', gap: 4, fontSize: 12,
          background: '#eff6ff', color: '#1e40af', borderRadius: 99,
          padding: '3px 10px', margin: '0 4px 4px 0', border: '1px solid #bfdbfe' },
  link: { color: '#1a56db', textDecoration: 'none', fontWeight: 500 },
}

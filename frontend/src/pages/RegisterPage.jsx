import { useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import client from '../api/client'
 
export default function RegisterPage() {
  const navigate = useNavigate()
  const [form, setForm]     = useState({ username: '', password: '', password2: '' })
  const [error, setError]   = useState('')
  const [loading, setLoading] = useState(false)
 
  const handleSubmit = async e => {
    e.preventDefault()
    setError('')
    if (form.password !== form.password2) {
      return setError('Passwords do not match')
    }
    setLoading(true)
    try {
      // calls your existing registration endpoint
      await client.post('/register/', {
        username: form.username,
        password: form.password,
      })
      navigate('/login')
    } catch (err) {
      setError(err.response?.data?.detail || 'Registration failed')
    } finally {
      setLoading(false)
    }
  }
 
  // same styles as LoginPage — reuse or move to a shared styles file
  return (
    <div style={styles.page}>
      <div style={styles.card}>
        <h2 style={styles.title}>Create account</h2>
        {error && <p style={styles.error}>{error}</p>}
        <form onSubmit={handleSubmit}>
          <label style={styles.label}>Username</label>
          <input style={styles.input} value={form.username}
            onChange={e => setForm(f => ({ ...f, username: e.target.value }))} />
 
          <label style={styles.label}>Password</label>
          <input style={styles.input} type="password" value={form.password}
            onChange={e => setForm(f => ({ ...f, password: e.target.value }))} />
 
          <label style={styles.label}>Confirm password</label>
          <input style={styles.input} type="password" value={form.password2}
            onChange={e => setForm(f => ({ ...f, password2: e.target.value }))} />
 
          <button style={styles.btn} disabled={loading}>
            {loading ? 'Creating...' : 'Create account'}
          </button>
        </form>
        <p style={{ textAlign: 'center', marginTop: 16, fontSize: 14 }}>
          Already have an account? <Link to="/login">Sign in</Link>
        </p>
      </div>
    </div>
  )
}
 
const styles = {
  page:  { minHeight: '100vh', display: 'flex', alignItems: 'center', justifyContent: 'center', background: '#f3f4f6' },
  card:  { background: '#fff', padding: 36, borderRadius: 12, width: 360, boxShadow: '0 4px 24px #0001' },
  title: { margin: '0 0 20px', fontSize: 22, fontWeight: 700, textAlign: 'center' },
  label: { display: 'block', fontSize: 13, fontWeight: 600, marginBottom: 4, color: '#374151' },
  input: { width: '100%', padding: '9px 12px', borderRadius: 7, border: '1px solid #d1d5db',
           fontSize: 14, marginBottom: 14, boxSizing: 'border-box' },
  btn:   { width: '100%', padding: '10px 0', background: '#1a56db', color: '#fff',
           border: 'none', borderRadius: 7, fontSize: 15, fontWeight: 600, cursor: 'pointer' },
  error: { background: '#fef2f2', color: '#b91c1c', padding: '8px 12px', borderRadius: 6,
           fontSize: 13, marginBottom: 12 },
}
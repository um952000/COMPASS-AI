import { createContext, useContext, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import client from '../api/client'

const AuthContext = createContext(null)

export function AuthProvider({ children }) {
  const [user, setUser] = useState(() => localStorage.getItem('username'))
  const navigate = useNavigate()

  const login = async (username, password) => {
    // SimpleJWT default login endpoint
    const res = await client.post('/token/', { username, password })
    localStorage.setItem('access',   res.data.access)
    localStorage.setItem('refresh',  res.data.refresh)
    localStorage.setItem('username', username)
    setUser(username)
    navigate('/dashboard')
  }

  const logout = async () => {
    // Optionally blacklist the refresh token on the server
    try {
      const refresh = localStorage.getItem('refresh')
      if (refresh) {
        await client.post('/token/blacklist/', { refresh })
      }
    } catch { /* ignore — clear locally regardless */ }

    localStorage.removeItem('access')
    localStorage.removeItem('refresh')
    localStorage.removeItem('username')
    setUser(null)
    navigate('/login')
  }

  return (
    <AuthContext.Provider value={{ user, login, logout }}>
      {children}
    </AuthContext.Provider>
  )
}

export const useAuth = () => useContext(AuthContext)
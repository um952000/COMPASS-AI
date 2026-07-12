// src/api/client.js

import axios from 'axios'

const client = axios.create({ baseURL: '/api' })

// Public endpoints that must NEVER have a token attached
const PUBLIC_URLS = ['/token/', '/token/refresh/', '/register/']

client.interceptors.request.use(config => {
  const isPublic = PUBLIC_URLS.some(url => config.url?.includes(url))
  if (!isPublic) {
    const access = localStorage.getItem('access')
    if (access) {
      config.headers.Authorization = `Bearer ${access}`
    }
  }
  return config
})

let isRefreshing = false
let queue = []

const processQueue = (error, token = null) => {
  queue.forEach(({ resolve, reject }) => {
    error ? reject(error) : resolve(token)
  })
  queue = []
}

client.interceptors.response.use(
  res => res,
  async err => {
    const original = err.config
    const isPublic = PUBLIC_URLS.some(url => original.url?.includes(url))

    if (err.response?.status === 401 && !original._retry && !isPublic) {
      const refresh = localStorage.getItem('refresh')
      if (!refresh) {
        clearAuth()
        return Promise.reject(err)
      }

      if (isRefreshing) {
        return new Promise((resolve, reject) => {
          queue.push({ resolve, reject })
        }).then(token => {
          original.headers.Authorization = `Bearer ${token}`
          return client(original)
        })
      }

      original._retry = true
      isRefreshing = true

      try {
        const res = await axios.post('/api/token/refresh/', { refresh })
        const newAccess = res.data.access
        localStorage.setItem('access', newAccess)
        processQueue(null, newAccess)
        original.headers.Authorization = `Bearer ${newAccess}`
        return client(original)
      } catch (refreshErr) {
        processQueue(refreshErr, null)
        clearAuth()
        return Promise.reject(refreshErr)
      } finally {
        isRefreshing = false
      }
    }

    return Promise.reject(err)
  }
)

function clearAuth() {
  localStorage.removeItem('access')
  localStorage.removeItem('refresh')
  localStorage.removeItem('username')
  window.location.href = '/login'
}

export default client
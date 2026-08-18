const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || ''
const TOKEN_KEY = 'sb_token'

export function getToken() {
  return localStorage.getItem(TOKEN_KEY)
}

export function setToken(token) {
  localStorage.setItem(TOKEN_KEY, token)
}

export function clearToken() {
  localStorage.removeItem(TOKEN_KEY)
}

export class ApiError extends Error {
  constructor(message, status, errors) {
    super(message)
    this.status = status
    this.errors = errors
  }
}

async function request(path, { method = 'GET', body, auth = true } = {}) {
  const headers = { 'Content-Type': 'application/json' }
  if (auth) {
    const token = getToken()
    if (token) headers.Authorization = `Bearer ${token}`
  }

  const response = await fetch(`${API_BASE_URL}/api${path}`, {
    method,
    headers,
    body: body !== undefined ? JSON.stringify(body) : undefined,
  })

  if (response.status === 204) return null

  let data = null
  try {
    data = await response.json()
  } catch {
    // No JSON body (e.g. network-level failure surfaced as empty response).
  }

  if (!response.ok) {
    if (response.status === 401) {
      clearToken()
      window.dispatchEvent(new Event('auth:unauthorized'))
    }
    const message = data?.detail || `Request failed (${response.status})`
    throw new ApiError(message, response.status, data?.errors)
  }

  return data
}

export const api = {
  register: (email, password) =>
    request('/auth/register', { method: 'POST', body: { email, password }, auth: false }),
  login: (email, password) =>
    request('/auth/login', { method: 'POST', body: { email, password }, auth: false }),
  me: () => request('/auth/me'),

  listDocuments: ({ q, type, page = 1, pageSize = 20 } = {}) => {
    const params = new URLSearchParams({ page: String(page), page_size: String(pageSize) })
    if (q) params.set('q', q)
    if (type) params.set('type', type)
    return request(`/documents?${params.toString()}`)
  },
  getDocument: (id) => request(`/documents/${id}`),
  createDocument: (payload) => request('/documents', { method: 'POST', body: payload }),
  updateDocument: (id, payload) => request(`/documents/${id}`, { method: 'PUT', body: payload }),
  deleteDocument: (id) => request(`/documents/${id}`, { method: 'DELETE' }),
}

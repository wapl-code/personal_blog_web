import { apiRequest } from './http.js'

function withQuery(path, params) {
  const search = new URLSearchParams()
  for (const [key, value] of Object.entries(params)) {
    if (value !== undefined && value !== null && value !== '') {
      search.set(key, String(value))
    }
  }
  const query = search.toString()
  return query ? `${path}?${query}` : path
}

export function listMoments({ page = 1, page_size = 10 } = {}) {
  return apiRequest(withQuery('/api/moments', { page, page_size }))
}

export function listAdminMoments({ page = 1, page_size = 10 } = {}) {
  return apiRequest(withQuery('/api/admin/moments', { page, page_size }))
}

export function getAdminMoment(momentId) {
  return apiRequest(`/api/admin/moments/${momentId}`)
}

export function createMoment(payload) {
  return apiRequest('/api/admin/moments', { method: 'POST', body: payload })
}

export function updateMoment(momentId, payload) {
  return apiRequest(`/api/admin/moments/${momentId}`, {
    method: 'PUT',
    body: payload
  })
}

export function deleteMoment(momentId) {
  return apiRequest(`/api/admin/moments/${momentId}`, { method: 'DELETE' })
}

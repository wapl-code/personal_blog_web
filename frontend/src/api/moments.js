import { apiRequest, withQuery } from './http.js'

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

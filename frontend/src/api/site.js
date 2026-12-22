import { apiRequest } from './http.js'

export function getSite() {
  return apiRequest('/api/site', { signal: AbortSignal.timeout(5000) })
}

export function getAdminSite() {
  return apiRequest('/api/admin/site')
}

export function updateAdminSite(payload) {
  return apiRequest('/api/admin/site', { method: 'PUT', body: payload })
}

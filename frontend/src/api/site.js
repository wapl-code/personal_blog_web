import { apiRequest } from './http.js'

export function getSite() {
  return apiRequest('/api/site', { signal: AbortSignal.timeout(5000) })
}

import { apiRequest } from './http.js'

export function getAdminOverview() {
  return apiRequest('/api/admin/overview')
}

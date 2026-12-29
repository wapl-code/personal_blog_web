import { apiRequest, withQuery } from './http.js'

export function listProjects({ page = 1, page_size = 10 } = {}) {
  return apiRequest(withQuery('/api/projects', { page, page_size }))
}

export function getProject(slug) {
  return apiRequest(`/api/projects/${encodeURIComponent(slug)}`)
}

export function listAdminProjects({ page = 1, page_size = 10 } = {}) {
  return apiRequest(withQuery('/api/admin/projects', { page, page_size }))
}

export function getAdminProject(projectId) {
  return apiRequest(`/api/admin/projects/${projectId}`)
}

export function createProject(payload) {
  return apiRequest('/api/admin/projects', { method: 'POST', body: payload })
}

export function updateProject(projectId, payload) {
  return apiRequest(`/api/admin/projects/${projectId}`, {
    method: 'PUT',
    body: payload
  })
}

export function deleteProject(projectId) {
  return apiRequest(`/api/admin/projects/${projectId}`, { method: 'DELETE' })
}

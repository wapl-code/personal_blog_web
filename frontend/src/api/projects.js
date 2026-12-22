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

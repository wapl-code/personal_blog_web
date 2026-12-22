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

export function listPosts({ page = 1, page_size = 10 } = {}) {
  return apiRequest(withQuery('/api/posts', { page, page_size }))
}

export function getPost(slug) {
  return apiRequest(`/api/posts/${encodeURIComponent(slug)}`)
}

export function listAdminPosts({ page = 1, page_size = 10 } = {}) {
  return apiRequest(withQuery('/api/admin/posts', { page, page_size }))
}

export function getAdminPost(postId) {
  return apiRequest(`/api/admin/posts/${postId}`)
}

export function createPost(payload) {
  return apiRequest('/api/admin/posts', { method: 'POST', body: payload })
}

export function updatePost(postId, payload) {
  return apiRequest(`/api/admin/posts/${postId}`, { method: 'PUT', body: payload })
}

export function deletePost(postId) {
  return apiRequest(`/api/admin/posts/${postId}`, { method: 'DELETE' })
}

import { apiRequest, withQuery } from './http.js'

export function listPosts({ page = 1, page_size = 10, q = '', tag = '' } = {}) {
  return apiRequest(withQuery('/api/posts', { page, page_size, q, tag }))
}

/** 已发布文章的标签与数量：{ items: [{ name, count }] } */
export function listTags() {
  return apiRequest('/api/tags')
}

export function getPost(slug) {
  return apiRequest(`/api/posts/${encodeURIComponent(slug)}`)
}

export function listAdminPosts({
  page = 1,
  page_size = 10,
  q = '',
  status = ''
} = {}) {
  return apiRequest(withQuery('/api/admin/posts', { page, page_size, q, status }))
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

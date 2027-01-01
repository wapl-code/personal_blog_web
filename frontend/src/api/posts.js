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

/** 最近被覆盖的版本，新的在前：{ items: [{ id, title, saved_at, length }] } */
export function listPostRevisions(postId) {
  return apiRequest(`/api/admin/posts/${postId}/revisions`)
}

export function getPostRevision(postId, revisionId) {
  return apiRequest(`/api/admin/posts/${postId}/revisions/${revisionId}`)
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

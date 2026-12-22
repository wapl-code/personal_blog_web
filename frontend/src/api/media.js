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

export function listMedia({ page = 1, page_size = 24 } = {}) {
  return apiRequest(withQuery('/api/admin/media', { page, page_size }))
}

export function uploadMedia(file) {
  const formData = new FormData()
  formData.append('file', file)
  return apiRequest('/api/admin/media', { method: 'POST', body: formData })
}

export function deleteMedia(mediaId) {
  return apiRequest(`/api/admin/media/${mediaId}`, { method: 'DELETE' })
}

export function listAdminHomeSlides() {
  return apiRequest('/api/admin/home-slides')
}

export function listPublicHomeSlides() {
  return apiRequest('/api/home-slides')
}

export function addHomeSlide(mediaId) {
  return apiRequest('/api/admin/home-slides', {
    method: 'POST',
    body: { media_id: mediaId }
  })
}

export function removeHomeSlide(slideId) {
  return apiRequest(`/api/admin/home-slides/${slideId}`, { method: 'DELETE' })
}

export function reorderHomeSlides(slideIds) {
  return apiRequest('/api/admin/home-slides/order', {
    method: 'PUT',
    body: { slide_ids: slideIds }
  })
}

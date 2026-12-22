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

export function listGuestbookMessages({ page = 1, page_size = 10 } = {}) {
  return apiRequest(withQuery('/api/guestbook', { page, page_size }))
}

export function createGuestbookMessage(content) {
  return apiRequest('/api/guestbook', {
    method: 'POST',
    body: { content }
  })
}

export function listAdminGuestbook({
  page = 1,
  page_size = 10,
  status = ''
} = {}) {
  return apiRequest(
    withQuery('/api/admin/guestbook', { page, page_size, status })
  )
}

export function updateGuestbookMessage(messageId, payload) {
  return apiRequest(`/api/admin/guestbook/${messageId}`, {
    method: 'PUT',
    body: payload
  })
}

export function deleteGuestbookMessage(messageId) {
  return apiRequest(`/api/admin/guestbook/${messageId}`, {
    method: 'DELETE'
  })
}

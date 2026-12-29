import { apiRequest, withQuery } from './http.js'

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

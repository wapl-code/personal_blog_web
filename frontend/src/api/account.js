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

export function updateAccountProfile(displayName) {
  return apiRequest('/api/account/profile', {
    method: 'PUT',
    body: { display_name: displayName }
  })
}

export function uploadAccountAvatar(file) {
  const formData = new FormData()
  formData.append('file', file)
  return apiRequest('/api/account/avatar', {
    method: 'POST',
    body: formData
  })
}

export function removeAccountAvatar() {
  return apiRequest('/api/account/avatar', { method: 'DELETE' })
}

export function changeAccountPassword(payload) {
  return apiRequest('/api/account/password', {
    method: 'POST',
    body: payload
  })
}

export function listOwnGuestbookMessages({ page = 1, page_size = 5 } = {}) {
  return apiRequest(
    withQuery('/api/account/guestbook', { page, page_size })
  )
}

export function updateOwnGuestbookMessage(messageId, content) {
  return apiRequest(`/api/account/guestbook/${messageId}`, {
    method: 'PUT',
    body: { content }
  })
}

export function deleteOwnGuestbookMessage(messageId) {
  return apiRequest(`/api/account/guestbook/${messageId}`, {
    method: 'DELETE'
  })
}

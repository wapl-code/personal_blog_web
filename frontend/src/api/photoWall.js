import { apiRequest } from './http.js'

export function listPhotoWall() {
  return apiRequest('/api/photo-wall')
}

export function listAdminPhotoWall() {
  return apiRequest('/api/admin/photo-wall')
}

export function savePhotoWall(mediaIds) {
  return apiRequest('/api/admin/photo-wall', {
    method: 'PUT',
    body: { media_ids: mediaIds }
  })
}

import { apiRequest } from './http.js'

export function listPhotoWall() {
  return apiRequest('/api/photo-wall')
}

export function listAdminPhotoWall() {
  return apiRequest('/api/admin/photo-wall')
}

/** expectedMediaIds 是修改前看到的列表，服务器发现不一致时返回 409。 */
export function savePhotoWall(mediaIds, expectedMediaIds) {
  return apiRequest('/api/admin/photo-wall', {
    method: 'PUT',
    body: { media_ids: mediaIds, expected_media_ids: expectedMediaIds }
  })
}

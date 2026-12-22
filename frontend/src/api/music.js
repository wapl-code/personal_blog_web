import { apiRequest } from './http.js'

export function getMusicPlaylist() {
  return apiRequest('/api/music')
}

import { apiRequest } from './http.js'

export function getSite() {
  return apiRequest('/api/site', { signal: AbortSignal.timeout(5000) })
}

/** 登录前也能读取的最小信息：标题、名称、登录页介绍、公开栏目、是否开放注册。 */
export function getPublicSite() {
  return apiRequest('/api/site/public', {
    signal: AbortSignal.timeout(5000),
    skipAuthRedirect: true
  })
}

export function getAdminSite() {
  return apiRequest('/api/admin/site')
}

export function updateAdminSite(payload) {
  return apiRequest('/api/admin/site', { method: 'PUT', body: payload })
}

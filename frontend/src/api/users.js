import { apiRequest, withQuery } from './http.js'

export function listUsers({ page = 1, page_size = 20, q = '', status = '' } = {}) {
  return apiRequest(withQuery('/api/admin/users', { page, page_size, q, status }))
}

/** 停用后对方的登录立即失效；管理员账号不能在这里停用。 */
export function setUserActive(userId, isActive) {
  return apiRequest(`/api/admin/users/${userId}`, {
    method: 'PUT',
    body: { is_active: isActive }
  })
}

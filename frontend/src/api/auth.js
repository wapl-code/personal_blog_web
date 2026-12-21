import { apiRequest } from './http.js'

function authRequest(path, options = {}) {
  return apiRequest(path, { ...options, skipAuthRedirect: true })
}

export const authApi = {
  me: () => authRequest('/api/auth/me'),
  loginWithPassword: (payload) =>
    authRequest('/api/auth/login/password', { method: 'POST', body: payload }),
  loginWithCode: (payload) =>
    authRequest('/api/auth/login/code', { method: 'POST', body: payload }),
  sendLoginCode: (email) =>
    authRequest('/api/auth/login/send-code', { method: 'POST', body: { email } }),
  register: (payload) =>
    authRequest('/api/auth/register', { method: 'POST', body: payload }),
  sendRegisterCode: (email) =>
    authRequest('/api/auth/register/send-code', { method: 'POST', body: { email } }),
  resetPassword: (payload) =>
    authRequest('/api/auth/password/reset', { method: 'POST', body: payload }),
  sendPasswordResetCode: (email) =>
    authRequest('/api/auth/password/send-code', { method: 'POST', body: { email } }),
  logout: () => authRequest('/api/auth/logout', { method: 'POST' })
}

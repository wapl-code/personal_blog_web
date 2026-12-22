export class ApiError extends Error {
  constructor(status, code, message) {
    super(message)
    this.name = 'ApiError'
    this.status = status
    this.code = code
  }
}

let unauthorizedHandler = null

export function setUnauthorizedHandler(handler) {
  unauthorizedHandler = handler
}

function extractError(data, fallbackMessage) {
  const detail = data?.detail
  if (typeof detail === 'string') {
    return { code: null, message: detail }
  }
  if (Array.isArray(detail)) {
    return { code: 'VALIDATION_ERROR', message: '提交内容格式不正确，请检查后重试' }
  }
  if (detail && typeof detail === 'object') {
    return {
      code: detail.code || null,
      message: detail.message || fallbackMessage
    }
  }
  return { code: null, message: fallbackMessage }
}

export async function apiRequest(path, options = {}) {
  const {
    method = 'GET',
    body,
    signal,
    skipAuthRedirect = false,
    headers: extraHeaders = {}
  } = options
  const verb = method.toUpperCase()
  const headers = { Accept: 'application/json', ...extraHeaders }
  if (!['GET', 'HEAD', 'OPTIONS'].includes(verb)) {
    headers['X-Requested-With'] = 'XMLHttpRequest'
  }

  let payload
  if (body !== undefined) {
    if (typeof FormData !== 'undefined' && body instanceof FormData) {
      payload = body
    } else {
      headers['Content-Type'] = 'application/json'
      payload = JSON.stringify(body)
    }
  }

  let response
  try {
    response = await fetch(path, {
      method: verb,
      headers,
      body: payload,
      credentials: 'same-origin',
      signal
    })
  } catch (error) {
    if (error?.name === 'AbortError') throw error
    throw new ApiError(0, 'NETWORK_ERROR', '无法连接服务器，请稍后再试')
  }

  if (response.status === 204) return null

  let data = null
  try {
    data = await response.json()
  } catch {
    data = null
  }

  if (!response.ok) {
    const fallbackMessage = response.statusText || '请求失败，请稍后再试'
    const { code, message } = extractError(data, fallbackMessage)
    if (response.status === 401 && !skipAuthRedirect) {
      unauthorizedHandler?.()
    }
    throw new ApiError(response.status, code, message)
  }

  return data
}

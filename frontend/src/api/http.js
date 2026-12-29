export class ApiError extends Error {
  constructor(status, code, message, { retryAfter = null } = {}) {
    super(message)
    this.name = 'ApiError'
    this.status = status
    this.code = code
    // 被限流时服务器建议等待的秒数，没有给出时为 null。
    this.retryAfter = retryAfter
  }
}

const STATUS_MESSAGES = {
  400: '请求内容有误，请检查后重试',
  401: '登录状态已失效，请重新登录',
  403: '没有权限执行这个操作',
  404: '请求的内容不存在',
  409: '内容已在别处更新，请刷新后重试',
  413: '文件过大，请压缩后重试',
  415: '不支持这种文件格式',
  422: '提交内容格式不正确，请检查后重试',
  429: '操作过于频繁，请稍后再试'
}

let unauthorizedHandler = null

export function setUnauthorizedHandler(handler) {
  unauthorizedHandler = handler
}

function statusMessage(status) {
  if (STATUS_MESSAGES[status]) return STATUS_MESSAGES[status]
  return status >= 500 ? '服务器暂时不可用，请稍后再试' : '请求失败，请稍后再试'
}

function extractError(data, status) {
  const fallback = statusMessage(status)
  const detail = data?.detail
  if (typeof detail === 'string') return { code: null, message: detail }
  if (Array.isArray(detail)) return { code: 'VALIDATION_ERROR', message: fallback }
  if (detail && typeof detail === 'object') {
    return { code: detail.code || null, message: detail.message || fallback }
  }
  return { code: null, message: fallback }
}

function parseRetryAfter(response) {
  const seconds = Number(response.headers?.get?.('Retry-After'))
  return Number.isFinite(seconds) && seconds > 0 ? Math.ceil(seconds) : null
}

/** 拼接查询参数，跳过 undefined、null 和空字符串。 */
export function withQuery(path, params = {}) {
  const search = new URLSearchParams()
  for (const [key, value] of Object.entries(params)) {
    if (value !== undefined && value !== null && value !== '') {
      search.set(key, String(value))
    }
  }
  const query = search.toString()
  return query ? `${path}?${query}` : path
}

/**
 * 给界面显示的错误文案。401 由全局处理跳转登录，主动取消的请求也无需提示，
 * 两种情况都返回空字符串。
 */
export function errorMessage(exception, fallback = '请求失败，请稍后再试') {
  if (exception?.status === 401 || exception?.name === 'AbortError') return ''
  return exception instanceof ApiError && exception.message
    ? exception.message
    : fallback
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
    if (error?.name === 'TimeoutError') {
      throw new ApiError(0, 'TIMEOUT', '服务器响应超时，请稍后再试')
    }
    throw new ApiError(0, 'NETWORK_ERROR', '无法连接服务器，请稍后再试')
  }

  if (response.status === 204) return null

  let data
  try {
    data = await response.json()
  } catch {
    data = null
  }

  if (!response.ok) {
    const { code, message } = extractError(data, response.status)
    if (response.status === 401 && !skipAuthRedirect) {
      unauthorizedHandler?.()
    }
    throw new ApiError(response.status, code, message, {
      retryAfter: parseRetryAfter(response)
    })
  }

  return data
}

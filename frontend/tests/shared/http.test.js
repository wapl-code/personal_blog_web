import { afterEach, describe, expect, it, vi } from 'vitest'
import {
  ApiError,
  apiRequest,
  errorMessage,
  setUnauthorizedHandler,
  withQuery
} from '../../src/api/http.js'
import { linkAttrs, safeHref } from '../../src/utils/links.js'

function respond(status, body, headers = {}) {
  const text = typeof body === 'string' ? body : JSON.stringify(body)
  vi.stubGlobal(
    'fetch',
    vi.fn(async () => new Response(status === 204 ? null : text, { status, headers }))
  )
}

afterEach(() => {
  vi.unstubAllGlobals()
  setUnauthorizedHandler(null)
})

describe('apiRequest', () => {
  it('写请求带上 CSRF 请求头，204 返回 null', async () => {
    respond(204)
    expect(await apiRequest('/api/x', { method: 'DELETE' })).toBeNull()
    expect(fetch.mock.calls[0][1].headers['X-Requested-With']).toBe('XMLHttpRequest')
  })

  it('网关返回 HTML 时显示中文提示而不是状态文本', async () => {
    respond(502, '<html>Bad Gateway</html>')
    await expect(apiRequest('/api/x')).rejects.toMatchObject({
      status: 502,
      message: '服务器暂时不可用，请稍后再试'
    })
  })

  it('保留服务器给出的错误码、文案和等待时间', async () => {
    respond(
      429,
      { detail: { code: 'RATE_LIMITED', message: '请 30 秒后再试' } },
      { 'Retry-After': '30' }
    )
    await expect(apiRequest('/api/x')).rejects.toMatchObject({
      code: 'RATE_LIMITED',
      message: '请 30 秒后再试',
      retryAfter: 30
    })
  })

  it('401 触发全局处理，认证接口可以跳过', async () => {
    const handler = vi.fn()
    setUnauthorizedHandler(handler)
    respond(401, {})
    await expect(apiRequest('/api/x')).rejects.toBeInstanceOf(ApiError)
    await expect(apiRequest('/api/x', { skipAuthRedirect: true })).rejects.toThrow()
    expect(handler).toHaveBeenCalledOnce()
  })
})

it('errorMessage 对 401 和主动取消保持安静', () => {
  expect(errorMessage(new ApiError(401, null, 'x'))).toBe('')
  expect(errorMessage(new DOMException('x', 'AbortError'))).toBe('')
  expect(errorMessage(new TypeError('x is undefined'), '保存失败')).toBe('保存失败')
  expect(errorMessage(new ApiError(409, null, '冲突'))).toBe('冲突')
})

it('withQuery 跳过空值但保留 0', () => {
  expect(withQuery('/a', { q: '', tag: null, page: 0, s: '中 文' })).toBe(
    '/a?page=0&s=%E4%B8%AD+%E6%96%87'
  )
  expect(withQuery('/a')).toBe('/a')
})

it('链接只放行安全协议', () => {
  expect(safeHref('javascript:alert(1)')).toBe('')
  expect(safeHref(' java\nscript:alert(1)')).toBe('')
  expect(safeHref('/posts')).toBe('/posts')
  expect(safeHref('mailto:a@b.c')).toBe('mailto:a@b.c')
  expect(linkAttrs('https://example.com')).toMatchObject({ target: '_blank' })
  expect(linkAttrs('javascript:1').href).toBeUndefined()
})

const SAFE_SCHEMES = ['http:', 'https:', 'mailto:', 'tel:', 'tencent:']

/** 只放行安全协议和站内地址，其余（例如 javascript:）返回空字符串。 */
export function safeHref(value) {
  const url = String(value ?? '').trim()
  if (!url) return ''
  try {
    return SAFE_SCHEMES.includes(new URL(url, window.location.origin).protocol) ? url : ''
  } catch {
    return ''
  }
}

export function isExternalUrl(value) {
  return /^https?:\/\//i.test(String(value ?? '').trim())
}

/** 外部链接在新标签页打开，避免中断站内播放的音乐。 */
export function linkAttrs(value) {
  const href = safeHref(value)
  return isExternalUrl(href)
    ? { href, target: '_blank', rel: 'noopener noreferrer' }
    : { href: href || undefined }
}

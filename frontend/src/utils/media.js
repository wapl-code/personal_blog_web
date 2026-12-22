export function mediaUrl(url, width) {
  if (!url || !width) return url
  const value = String(url)
  if (!value.startsWith('/api/media/')) return value
  const separator = value.includes('?') ? '&' : '?'
  return `${value}${separator}w=${Math.round(Number(width))}`
}

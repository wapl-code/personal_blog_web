const pad = (value) => String(value).padStart(2, '0')

/** 转成 datetime-local 输入框使用的本地时间，精确到秒。 */
export function toDateTimeLocal(value) {
  if (!value) return ''
  const date = new Date(value)
  if (Number.isNaN(date.getTime())) return ''
  return (
    `${date.getFullYear()}-${pad(date.getMonth() + 1)}-${pad(date.getDate())}` +
    `T${pad(date.getHours())}:${pad(date.getMinutes())}:${pad(date.getSeconds())}`
  )
}

/**
 * 输入框的时间没有改动或已清空时返回 null，服务器会保留原来的时间；
 * 改动过才返回 ISO 字符串。这样编辑正文不会丢掉秒以下的精度。
 */
export function changedDateTime(input, original) {
  if (!input) return null
  const date = new Date(input)
  if (Number.isNaN(date.getTime())) return null
  if (date.getTime() === new Date(toDateTimeLocal(original)).getTime()) return null
  return date.toISOString()
}

/** 已设为发布、但还没到发布时间。 */
export function isScheduled({ status, published_at }) {
  return status === 'published' && new Date(published_at).getTime() > Date.now()
}

/** 把“Vue, Python”这样的输入拆成去重后的列表，中英文逗号都可以。 */
export function parseList(value) {
  const names = value.split(/[,，]/).map((name) => name.trim())
  return [...new Set(names.filter(Boolean))]
}

export function clockTime(value) {
  const date = new Date(value)
  return Number.isNaN(date.getTime())
    ? ''
    : `${pad(date.getHours())}:${pad(date.getMinutes())}:${pad(date.getSeconds())}`
}

/** 删除前的确认。publicPath 只在内容已公开时传入。 */
export function confirmDelete(name, publicPath = '') {
  const lines = [`确定删除${name}吗？删除后不可恢复。`]
  if (publicPath) {
    lines.push(
      `公开链接 ${publicPath} 也会失效。如果只是暂时不想展示，可以在编辑页改为草稿。`
    )
  }
  return window.confirm(lines.join('\n\n'))
}

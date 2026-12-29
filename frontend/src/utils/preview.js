// 从列表点进详情时，先用列表里已有的标题和封面渲染页头，正文随后加载。
// 只保留最近一次点击，过期后不再使用，避免显示旧内容。
const MAX_AGE = 10000
let latest = null

export function rememberPreview(kind, item) {
  latest = item?.slug ? { kind, item, at: Date.now() } : null
}

export function readPreview(kind, slug) {
  if (!latest || latest.kind !== kind || latest.item.slug !== slug) return null
  return Date.now() - latest.at < MAX_AGE ? latest.item : null
}

/** 普通左键或回车打开链接；带修饰键时会在新标签页打开，当前页不会离开。 */
export function isPlainClick(event) {
  return !(
    event.button ||
    event.metaKey ||
    event.ctrlKey ||
    event.shiftKey ||
    event.altKey
  )
}

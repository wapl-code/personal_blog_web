// 后端实际生成的缩略图宽度，见 backend/app/services/media.py 的 THUMBNAIL_WIDTHS。
const WIDTHS = [160, 320, 400, 600, 800, 1000, 1280, 1600]

export function mediaUrl(url, width) {
  if (!url || !width) return url
  const value = String(url)
  if (!value.startsWith('/api/media/')) return value
  const separator = value.includes('?') ? '&' : '?'
  return `${value}${separator}w=${Math.round(Number(width))}`
}

/**
 * 让浏览器按屏幕挑选合适大小的图片，用法：<img v-bind="mediaImage(url, { desktop, phone })">。
 *
 * - desktop：电脑上图片的显示宽度（px）。
 * - phone：手机上图片占屏幕宽度的百分比，900px 以下使用。
 *
 * 只用于尺寸由样式决定的图片（外层有固定比例的框）；正文图片请用 mediaUrl。
 */
export function mediaImage(url, { desktop, phone = 100 }) {
  if (!url || !String(url).startsWith('/api/media/')) return { src: url }
  const src = mediaUrl(url, WIDTHS.find((width) => width >= desktop) || WIDTHS.at(-1))
  return {
    // sizes 和 srcset 要先于 src 设置，否则浏览器会先按 src 下载一次。
    sizes: [
      // 三倍屏按两倍取图，肉眼看不出差别，流量少一半。
      `(max-width: 900px) and (min-resolution: 2.5dppx) ${Math.round(phone * 0.67)}vw`,
      `(max-width: 900px) ${phone}vw`,
      `${desktop}px`
    ].join(', '),
    srcset: WIDTHS.map((width) => `${mediaUrl(url, width)} ${width}w`).join(', '),
    src
  }
}

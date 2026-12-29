/**
 * 复制文本，返回是否成功。navigator.clipboard 只在 HTTPS 或 localhost 下可用，
 * 通过公网 IP + HTTP 调试时退回到选区复制。
 */
export async function copyText(text) {
  try {
    if (navigator.clipboard?.writeText) {
      await navigator.clipboard.writeText(text)
      return true
    }
  } catch {
    // 权限被拒绝时继续尝试下面的方式。
  }
  const previous = document.activeElement
  const area = document.createElement('textarea')
  area.value = text
  area.setAttribute('readonly', '')
  area.style.cssText = 'position:fixed;top:0;left:0;opacity:0'
  document.body.appendChild(area)
  area.select()
  try {
    return Boolean(document.execCommand?.('copy'))
  } catch {
    return false
  } finally {
    area.remove()
    previous?.focus?.({ preventScroll: true })
  }
}

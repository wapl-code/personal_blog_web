import { shallowRef } from 'vue'

const VISIBLE_MS = 5000

/** 后台右下角的操作结果提示，由 AdminLayout 显示。 */
export const adminNotice = shallowRef(null)
let timer = null

/** link 可选：{ to, label }，在新标签页打开。 */
export function notify(message, { link = null } = {}) {
  clearTimeout(timer)
  adminNotice.value = { message, link }
  timer = setTimeout(dismissNotice, VISIBLE_MS)
}

export function dismissNotice() {
  clearTimeout(timer)
  adminNotice.value = null
}

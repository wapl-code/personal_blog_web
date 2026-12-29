import { ref } from 'vue'
import { errorMessage } from '../../api/http.js'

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

/**
 * 列表中单条内容的操作：记录正在处理的条目，失败时只显示提示，不影响列表。
 * run 返回操作是否成功。
 */
export function useRowAction() {
  const busyId = ref(null)
  const busyAction = ref('')
  const actionError = ref('')

  async function run(id, name, action, fallback) {
    if (busyId.value !== null) return false
    busyId.value = id
    busyAction.value = name
    actionError.value = ''
    try {
      await action()
      return true
    } catch (exception) {
      actionError.value = errorMessage(exception, fallback)
      return false
    } finally {
      busyId.value = null
      busyAction.value = ''
    }
  }

  const isBusy = (id, name) =>
    busyId.value === id && (!name || busyAction.value === name)

  return { busyId, actionError, run, isBusy }
}

// 登录状态变化的标记，写在 localStorage 中供其他标签页和后退恢复的旧页面比对。
// 内容只是随机值，不包含账号信息。
const KEY = 'wapl:session-changed'

function read() {
  try {
    return window.localStorage.getItem(KEY)
  } catch {
    return null
  }
}

let known = read()

/** 当前页面登录、退出或会话失效后调用。 */
export function announceSessionChange() {
  try {
    window.localStorage.setItem(KEY, `${Date.now()}-${Math.random()}`)
  } catch {
    // 存储不可用时，其他页面在下次请求时才会发现变化。
  }
  known = read()
}

export function acknowledgeSessionChange() {
  known = read()
}

export function sessionChangedElsewhere() {
  return read() !== known
}

export function isSessionEvent(event) {
  return event.key === KEY
}

import { computed, ref } from 'vue'

const STORAGE_KEY = 'wapl:motion'
const QUERY = '(prefers-reduced-motion: reduce)'

function readChoice() {
  try {
    const value = window.localStorage.getItem(STORAGE_KEY)
    return value === 'full' || value === 'reduce' ? value : ''
  } catch {
    return ''
  }
}

function systemReduces() {
  return Boolean(
    typeof window !== 'undefined' && window.matchMedia?.(QUERY).matches
  )
}

/** 访客自己的选择：'full' 开启、'reduce' 关闭、'' 跟随系统。 */
export const motionChoice = ref(readChoice())
const systemReduced = ref(systemReduces())

/** 当前是否减少动态效果（响应式）。 */
export const motionReduced = computed(() =>
  motionChoice.value ? motionChoice.value === 'reduce' : systemReduced.value
)

/** 不需要响应式时使用，每次调用都读取最新的系统设置。 */
export function prefersReducedMotion() {
  return motionChoice.value ? motionChoice.value === 'reduce' : systemReduces()
}

// 样式里的 prefers-reduced-motion 在构建时会改写成 [data-motion='reduce']，
// 见 vite.config.js，这样访客的选择能覆盖系统设置。
function applyMotion() {
  document.documentElement.dataset.motion = motionReduced.value ? 'reduce' : 'full'
}

export function setMotion(enabled) {
  motionChoice.value = enabled ? 'full' : 'reduce'
  applyMotion()
  try {
    window.localStorage.setItem(STORAGE_KEY, motionChoice.value)
  } catch {
    // 存储不可用时只在本次访问生效。
  }
}

export function installMotion() {
  applyMotion()
  window.matchMedia?.(QUERY).addEventListener?.('change', (event) => {
    systemReduced.value = event.matches
    applyMotion()
  })
}

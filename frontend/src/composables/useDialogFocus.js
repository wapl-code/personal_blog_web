import { nextTick, onBeforeUnmount, watch } from 'vue'

const FOCUSABLE = [
  'a[href]',
  'button:not([disabled])',
  'input:not([disabled]):not([type="hidden"])',
  'select:not([disabled])',
  'textarea:not([disabled])',
  '[tabindex]:not([tabindex="-1"])'
].join(',')

/**
 * 弹窗与抽屉的键盘行为：打开时移入焦点，Tab 在内部循环，Esc 关闭，
 * 关闭后焦点回到触发按钮。panel 元素需要设置 tabindex="-1"。
 */
export function useDialogFocus(isOpen, panel, { onClose } = {}) {
  let previousFocus = null
  let attached = false

  function focusable() {
    return [...(panel.value?.querySelectorAll(FOCUSABLE) || [])].filter(
      (element) => element.getClientRects().length > 0
    )
  }

  function onKeydown(event) {
    if (event.key === 'Escape') {
      event.preventDefault()
      event.stopPropagation()
      onClose?.()
      return
    }
    if (event.key !== 'Tab' || !panel.value) return
    const elements = focusable()
    if (!elements.length) {
      event.preventDefault()
      panel.value.focus()
      return
    }
    const first = elements[0]
    const last = elements[elements.length - 1]
    const active = document.activeElement
    const inside = panel.value.contains(active) && active !== panel.value
    if (event.shiftKey && (!inside || active === first)) {
      event.preventDefault()
      last.focus()
    } else if (!event.shiftKey && (!inside || active === last)) {
      event.preventDefault()
      first.focus()
    }
  }

  function release() {
    if (!attached) return
    attached = false
    document.removeEventListener('keydown', onKeydown, true)
    if (previousFocus?.isConnected) previousFocus.focus({ preventScroll: true })
    previousFocus = null
  }

  watch(
    isOpen,
    async (open) => {
      if (!open) {
        release()
        return
      }
      if (attached) return
      attached = true
      previousFocus = document.activeElement
      document.addEventListener('keydown', onKeydown, true)
      await nextTick()
      if (!attached || panel.value?.contains(document.activeElement)) return
      panel.value?.focus({ preventScroll: true })
    },
    { immediate: true, flush: 'post' }
  )

  onBeforeUnmount(release)
}

const DEFAULT_ANGLE = 14

export const tilt = {
  mounted(el, binding) {
    el.classList.add('liquid-tiltable')
    const state = {
      angle: Number(binding.value) || DEFAULT_ANGLE,
      onMove(event) {
        if (event.pointerType === 'touch') return
        const rect = el.getBoundingClientRect()
        const x = (event.clientX - rect.left) / rect.width - 0.5
        const y = (event.clientY - rect.top) / rect.height - 0.5
        el.style.setProperty(
          '--rotate-y',
          `${(x * state.angle).toFixed(2)}deg`
        )
        el.style.setProperty(
          '--rotate-x',
          `${(-y * state.angle).toFixed(2)}deg`
        )
      },
      onReset() {
        el.style.setProperty('--rotate-y', '0deg')
        el.style.setProperty('--rotate-x', '0deg')
      }
    }
    el.__liquidTilt = state
    el.addEventListener('pointermove', state.onMove)
    el.addEventListener('pointerleave', state.onReset)
    el.addEventListener('pointercancel', state.onReset)
  },
  updated(el, binding) {
    if (el.__liquidTilt) {
      el.__liquidTilt.angle = Number(binding.value) || DEFAULT_ANGLE
    }
  },
  unmounted(el) {
    const state = el.__liquidTilt
    if (!state) return
    el.removeEventListener('pointermove', state.onMove)
    el.removeEventListener('pointerleave', state.onReset)
    el.removeEventListener('pointercancel', state.onReset)
    delete el.__liquidTilt
  }
}

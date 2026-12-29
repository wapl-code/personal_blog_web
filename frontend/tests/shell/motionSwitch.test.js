import { afterEach, beforeEach, expect, it, vi } from 'vitest'

let motion
const originalMatchMedia = window.matchMedia
beforeEach(async () => {
  window.localStorage.clear()
  window.matchMedia = vi.fn(() => ({ matches: true, addEventListener() {} }))
  vi.resetModules()
  motion = await import('../../src/utils/motion.js')
  motion.installMotion()
})
afterEach(() => {
  window.matchMedia = originalMatchMedia
  window.localStorage.clear()
})

it('默认跟随系统，手动开启后覆盖系统设置并记住', async () => {
  expect(document.documentElement.dataset.motion).toBe('reduce')
  expect(motion.prefersReducedMotion()).toBe(true)

  motion.setMotion(true)
  expect(document.documentElement.dataset.motion).toBe('full')
  expect(motion.prefersReducedMotion()).toBe(false)
  expect(motion.motionReduced.value).toBe(false)

  vi.resetModules()
  const again = await import('../../src/utils/motion.js')
  expect(again.prefersReducedMotion()).toBe(false)
})

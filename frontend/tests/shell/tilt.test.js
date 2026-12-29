import { mount } from '@vue/test-utils'
import { afterEach, beforeEach, expect, it, vi } from 'vitest'
import { tilt } from '../../src/directives/tilt.js'

const originalMatchMedia = window.matchMedia
let frames
beforeEach(() => {
  frames = []
  window.matchMedia = vi.fn(() => ({ matches: false }))
  vi.stubGlobal('requestAnimationFrame', (callback) => frames.push(callback))
  vi.stubGlobal('cancelAnimationFrame', () => {})
})
afterEach(() => {
  window.matchMedia = originalMatchMedia
  vi.unstubAllGlobals()
})

function mountCard(value) {
  const wrapper = mount(
    { props: ['angle'], template: '<a v-tilt="angle">x</a>' },
    { props: { angle: value }, global: { directives: { tilt } } }
  )
  wrapper.element.getBoundingClientRect = () => ({ left: 0, top: 0, width: 200, height: 100 })
  return wrapper
}
const settle = () => {
  for (let i = 0; i < 200 && frames.length; i += 1) frames.shift()()
}
const move = (wrapper, pointerType = 'mouse') => {
  const event = new MouseEvent('pointermove', { clientX: 200, clientY: 0 })
  Object.defineProperty(event, 'pointerType', { value: pointerType })
  wrapper.element.dispatchEvent(event)
}

it('跟随鼠标倾斜，离开后恢复原状且不留下样式', () => {
  const wrapper = mountCard(8)
  move(wrapper)
  settle()
  const { style, dataset } = wrapper.element
  expect(dataset.tilt).toBe('on')
  expect(style.getPropertyValue('--tilt-angle')).toBe('8.00deg')
  expect(Number(style.getPropertyValue('--tilt-x'))).toBe(0.5)
  expect(Number(style.getPropertyValue('--tilt-y'))).toBe(-0.5)
  wrapper.element.dispatchEvent(new MouseEvent('pointerleave'))
  settle()
  expect(dataset.tilt).toBeUndefined()
  expect(wrapper.attributes('style') || '').toBe('')
})

it('0 只显示光斑；触屏和减少动效时不启用', () => {
  const light = mountCard(0)
  move(light)
  settle()
  expect(light.element.dataset.tilt).toBe('light')

  const touch = mountCard(8)
  move(touch, 'touch')
  expect(touch.element.dataset.tilt).toBeUndefined()

  window.matchMedia = vi.fn(() => ({ matches: true }))
  const reduced = mountCard(8)
  move(reduced)
  expect(reduced.element.dataset.tilt).toBeUndefined()
})

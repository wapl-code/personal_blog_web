import { mount } from '@vue/test-utils'
import { afterEach, beforeEach, expect, it, vi } from 'vitest'
import { dock } from '../../src/directives/dock.js'
import { fluid } from '../../src/directives/fluid.js'
import { tilt } from '../../src/directives/tilt.js'
import { installMagnet } from '../../src/utils/magnet.js'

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
  document.body.innerHTML = ''
})

const settle = () => {
  for (let i = 0; i < 400 && frames.length; i += 1) frames.shift()()
}
const pointer = (type, x = 0, y = 0, pointerType = 'mouse') => {
  const event = new MouseEvent(type, { clientX: x, clientY: y, bubbles: true })
  Object.defineProperty(event, 'pointerType', { value: pointerType })
  return event
}
const box = (left, top, width, height) => () => ({
  left, top, width, height, right: left + width, bottom: top + height
})

it('追光：鼠标在卡片旁边时边缘发亮但不倾斜，走远后清除', () => {
  const wrapper = mount({ template: '<a v-tilt>x</a>' }, {
    attachTo: document.body,
    global: { directives: { tilt } }
  })
  const card = wrapper.element
  card.getBoundingClientRect = box(100, 100, 200, 100)
  document.body.dispatchEvent(pointer('pointermove', 60, 150))
  settle()
  expect(card.dataset.tilt).toBe('near')
  expect(Number(card.style.getPropertyValue('--tilt-near'))).toBeGreaterThan(0.5)
  expect(Number(card.style.getPropertyValue('--tilt-x'))).toBe(0)
  document.body.dispatchEvent(pointer('pointermove', 900, 900))
  settle()
  expect(card.dataset.tilt).toBeUndefined()
  expect(card.getAttribute('style') || '').toBe('')
  wrapper.unmount()
})

it('磁吸：只移动最近的按钮，离开后归位；禁用按钮和触屏不动', () => {
  document.body.innerHTML =
    '<button class="btn">甲</button><button class="btn">乙</button><button class="btn" disabled>丙</button>'
  const [first, second, disabled] = document.querySelectorAll('button')
  first.getBoundingClientRect = box(0, 0, 40, 40)
  second.getBoundingClientRect = box(60, 0, 40, 40)
  disabled.getBoundingClientRect = box(120, 0, 40, 40)
  const uninstall = installMagnet()

  document.body.dispatchEvent(pointer('pointermove', 35, 20, 'touch'))
  settle()
  expect(first.dataset.magnet).toBeUndefined()

  document.body.dispatchEvent(pointer('pointermove', 35, 20))
  settle()
  expect(parseFloat(first.style.getPropertyValue('--magnet-x'))).toBeGreaterThan(2)
  expect(second.dataset.magnet).toBeUndefined()

  document.body.dispatchEvent(pointer('pointermove', 140, 20))
  settle()
  expect(first.dataset.magnet).toBeUndefined()
  expect(first.getAttribute('style') || '').toBe('')
  expect(disabled.dataset.magnet).toBeUndefined()
  uninstall()
})

it('流体高亮：停在鼠标所在的项上，离开后隐藏', () => {
  const wrapper = mount(
    { template: `<div v-fluid="'button'"><button>甲</button><button>乙</button></div>` },
    { global: { directives: { fluid } } }
  )
  const [first, second] = wrapper.findAll('button').map((item) => item.element)
  const place = (item, top) => {
    for (const [name, value] of Object.entries({ offsetTop: top, offsetLeft: 0, offsetWidth: 100, offsetHeight: 40 })) {
      Object.defineProperty(item, name, { value })
    }
  }
  place(first, 0)
  place(second, 50)
  const blob = wrapper.get('.fluid')
  first.dispatchEvent(pointer('pointerover'))
  second.dispatchEvent(pointer('pointerover'))
  settle()
  expect(blob.classes()).toContain('is-shown')
  expect(blob.element.style.translate).toBe('0.0px 50.0px')
  expect(blob.element.style.height).toBe('40px')
  wrapper.element.dispatchEvent(pointer('pointerleave'))
  expect(blob.classes()).not.toContain('is-shown')
})

it('流体高亮：有选中项时，离开后回到选中项，选中项变化时跟着走', async () => {
  const offsetTop = vi.spyOn(HTMLElement.prototype, 'offsetTop', 'get')
  offsetTop.mockImplementation(function () {
    return [...this.parentNode.children].indexOf(this) * 50
  })
  const wrapper = mount(
    {
      props: ['selected'],
      template: `<div v-fluid="{ items: 'button', rest: '.on' }">
        <button v-for="n in 3" :key="n" :class="{ on: n === selected }">{{ n }}</button></div>`
    },
    { props: { selected: 1 }, global: { directives: { fluid } } }
  )
  const top = () => wrapper.get('.fluid').element.style.translate
  expect(top()).toBe('0.0px 0.0px')
  wrapper.findAll('button')[2].element.dispatchEvent(pointer('pointerover'))
  settle()
  expect(top()).toBe('0.0px 100.0px')
  wrapper.element.dispatchEvent(pointer('pointerleave'))
  settle()
  expect(top()).toBe('0.0px 0.0px')
  await wrapper.setProps({ selected: 2 })
  settle()
  expect(top()).toBe('0.0px 50.0px')
})

it('横向停靠栏：换行后另一行不受影响', () => {
  const wrapper = mount(
    { template: `<div v-dock:x="'a'"><a>甲</a><a>乙</a><a>丙</a></div>` },
    { global: { directives: { dock } } }
  )
  const items = wrapper.findAll('a').map((item) => item.element)
  items[0].getBoundingClientRect = box(0, 0, 60, 34)
  items[1].getBoundingClientRect = box(64, 0, 60, 34)
  items[2].getBoundingClientRect = box(0, 38, 60, 34)
  wrapper.element.dispatchEvent(pointer('pointermove', 30, 10))
  settle()
  const [first, beside, below] = items.map((item) => Number(item.style.getPropertyValue('--dock')))
  expect(first).toBe(1)
  expect(beside).toBeGreaterThan(0.2)
  expect(Number(items[1].style.getPropertyValue('--dock-push'))).toBeGreaterThan(0)
  expect(below).toBeLessThan(0.05)
})

it('停靠栏：离鼠标最近的项最大，减少动效时不放大', () => {
  const mountDock = () => {
    const wrapper = mount(
      { template: `<div v-dock="'a'"><a>甲</a><a>乙</a><a>丙</a></div>` },
      { global: { directives: { dock } } }
    )
    const items = wrapper.findAll('a').map((item) => item.element)
    items.forEach((item, index) => {
      item.getBoundingClientRect = box(0, index * 40, 100, 40)
    })
    return { wrapper, items, sizes: () => items.map((item) => Number(item.style.getPropertyValue('--dock'))) }
  }
  const { wrapper, items, sizes } = mountDock()
  wrapper.element.dispatchEvent(pointer('pointermove', 10, 20))
  settle()
  expect(sizes()[0]).toBe(1)
  expect(sizes()[0]).toBeGreaterThan(sizes()[1])
  expect(sizes()[1]).toBeGreaterThan(sizes()[2])
  wrapper.element.dispatchEvent(pointer('pointerleave'))
  settle()
  expect(items[0].getAttribute('style') || '').toBe('')

  window.matchMedia = vi.fn(() => ({ matches: true }))
  const reduced = mountDock()
  reduced.wrapper.element.dispatchEvent(pointer('pointermove', 10, 20))
  settle()
  expect(reduced.sizes()).toEqual([0, 0, 0])
})

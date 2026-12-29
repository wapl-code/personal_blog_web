import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { mount } from '@vue/test-utils'
import { createMemoryHistory, createRouter } from 'vue-router'
import { reveal } from '../../src/directives/reveal.js'
import { tilt } from '../../src/directives/tilt.js'
import { installViewTransition, morphCover } from '../../src/router/viewTransition.js'

function setReducedMotion(matches) {
  window.matchMedia = vi.fn(() => ({ matches }))
}

const originalMatchMedia = window.matchMedia
beforeEach(() => setReducedMotion(false))
afterEach(() => {
  window.matchMedia = originalMatchMedia
  vi.unstubAllGlobals()
  delete document.startViewTransition
  morphCover(null)
})

describe('v-reveal', () => {
  let show
  beforeEach(() => {
    vi.stubGlobal(
      'IntersectionObserver',
      class {
        constructor(callback) {
          show = (target) => callback([{ isIntersecting: true, target }])
        }
        observe() {}
        unobserve() {}
      }
    )
  })
  const render = () =>
    mount({ template: '<p v-reveal="2">x</p>' }, { global: { directives: { reveal } } })

  it('进入视口后播放一次，结束后不留下任何标记', () => {
    const { element } = render()
    expect(element.dataset.reveal).toBe('wait')
    show(element)
    expect(element.dataset.reveal).toBe('in')
    const end = new Event('animationend')
    end.animationName = 'reveal-in'
    element.dispatchEvent(end)
    expect(element.dataset.reveal).toBeUndefined()
    expect(element.style.getPropertyValue('--reveal-delay')).toBe('')
  })

  it('减少动态效果时内容直接可见', () => {
    setReducedMotion(true)
    expect(render().element.dataset.reveal).toBeUndefined()
  })

  it('浏览器不支持 IntersectionObserver 时内容直接可见', () => {
    vi.stubGlobal('IntersectionObserver', undefined)
    expect(render().element.dataset.reveal).toBeUndefined()
  })
})

describe('v-tilt', () => {
  it('Vue 更新 class 后仍保留倾斜样式', async () => {
    const wrapper = mount(
      { props: ['name'], template: '<p v-tilt="8" :class="name">x</p>' },
      { props: { name: 'a' }, global: { directives: { tilt } } }
    )
    await wrapper.setProps({ name: 'b' })
    expect(wrapper.classes()).toEqual(expect.arrayContaining(['b', 'liquid-tiltable']))
  })
})

describe('页面转场', () => {
  async function createTestRouter() {
    const page = { template: '<div />' }
    const router = createRouter({
      history: createMemoryHistory(),
      routes: ['/', '/a', '/b'].map((path) => ({ path, component: page }))
    })
    installViewTransition(router)
    await router.push('/')
    return router
  }

  // 模拟浏览器：回调在下一轮任务执行，并记录它何时完成。
  function stubTransitions() {
    const finished = []
    document.startViewTransition = vi.fn((update) => {
      const done = new Promise((resolve) => setTimeout(resolve)).then(update)
      const index = finished.push(false) - 1
      done.then(() => (finished[index] = true))
      return { ready: done, updateCallbackDone: done, finished: done }
    })
    return finished
  }

  it('换页时播放，只改查询参数时不播放', async () => {
    const router = await createTestRouter()
    const finished = stubTransitions()
    await router.push('/a')
    expect(router.currentRoute.value.path).toBe('/a')
    await router.push('/a?page=2')
    expect(document.startViewTransition).toHaveBeenCalledTimes(1)
    await vi.waitFor(() => expect(finished).toEqual([true]))
  })

  it('连续点击时停在最后一个页面，且每次转场都会结束', async () => {
    const router = await createTestRouter()
    const finished = stubTransitions()
    await Promise.all([router.push('/a'), router.push('/b')])
    expect(router.currentRoute.value.path).toBe('/b')
    await vi.waitFor(() => expect(finished.every(Boolean)).toBe(true))
  })

  it('转场结束后清除封面图的名字', async () => {
    const router = await createTestRouter()
    stubTransitions()
    const cover = document.createElement('img')
    morphCover(cover)
    expect(cover.style.viewTransitionName).toBe('page-cover')
    await router.push('/a')
    await vi.waitFor(() => expect(cover.style.viewTransitionName).toBe(''))
  })

  it('减少动态效果时直接切换', async () => {
    const router = await createTestRouter()
    stubTransitions()
    setReducedMotion(true)
    await router.push('/a')
    expect(document.startViewTransition).not.toHaveBeenCalled()
  })
})

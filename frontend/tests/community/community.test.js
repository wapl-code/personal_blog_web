import { flushPromises, mount } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { createMemoryHistory, createRouter } from 'vue-router'

vi.mock('../../src/api/guestbook.js', () => ({
  createGuestbookMessage: vi.fn(),
  listGuestbookMessages: vi.fn(async () => ({ items: [], total: 0 }))
}))
vi.mock('../../src/api/moments.js', () => ({ listMoments: vi.fn() }))

import { createGuestbookMessage } from '../../src/api/guestbook.js'
import { listMoments } from '../../src/api/moments.js'
import PhotoViewer from '../../src/components/community/PhotoViewer.vue'
import GuestbookView from '../../src/views/site/GuestbookView.vue'
import MomentListView from '../../src/views/site/MomentListView.vue'

let wrapper = null

async function mountPage(component) {
  const router = createRouter({
    history: createMemoryHistory(),
    routes: [{ path: '/:any(.*)*', name: 'page', component }]
  })
  await router.push('/')
  wrapper = mount(component, {
    attachTo: document.body,
    global: { plugins: [router], directives: { tilt: {}, reveal: {} } }
  })
  await flushPromises()
  return wrapper
}

beforeEach(() => {
  setActivePinia(createPinia())
  window.sessionStorage.clear()
})
afterEach(() => {
  wrapper?.unmount()
  wrapper = null
})

describe('PhotoViewer', () => {
  const photos = [1, 2, 3].map((id) => ({ id, url: `/api/media/${id}` }))
  const find = (selector) => document.querySelector(selector)

  function mountViewer(index) {
    wrapper = mount(PhotoViewer, {
      attachTo: document.body,
      props: {
        photos,
        index,
        'onUpdate:index': (value) => wrapper.setProps({ index: value })
      }
    })
  }

  it('到头后从另一端继续，并支持方向键和 Esc', async () => {
    mountViewer(2)
    await flushPromises()
    find('.viewer-next').click()
    await flushPromises()
    expect(find('.viewer-count').textContent.trim()).toBe('1 / 3')
    find('.viewer').dispatchEvent(
      new KeyboardEvent('keydown', { key: 'ArrowLeft', bubbles: true })
    )
    await flushPromises()
    expect(find('.viewer-count').textContent.trim()).toBe('3 / 3')
    document.dispatchEvent(new KeyboardEvent('keydown', { key: 'Escape' }))
    await flushPromises()
    expect(wrapper.props('index')).toBe(-1)
  })

  it('加载失败后可以重试', async () => {
    mountViewer(0)
    await flushPromises()
    find('.viewer-image').dispatchEvent(new Event('error'))
    await flushPromises()
    expect(find('[role="alert"]').textContent).toContain('加载失败')
    find('[role="alert"] button').click()
    await flushPromises()
    expect(find('.viewer-image')).not.toBeNull()
    expect(find('[role="alert"]')).toBeNull()
  })
})

describe('GuestbookView', () => {
  it('提交失败时保留文字，成功后清空并提示', async () => {
    const page = await mountPage(GuestbookView)
    createGuestbookMessage.mockRejectedValueOnce(new Error('稍后再试'))
    await page.get('textarea').setValue('你好')
    await page.get('form').trigger('submit')
    await flushPromises()
    expect(page.get('textarea').element.value).toBe('你好')
    expect(page.find('[role="alert"]').exists()).toBe(true)

    createGuestbookMessage.mockResolvedValueOnce({})
    await page.get('form').trigger('submit')
    await flushPromises()
    expect(createGuestbookMessage).toHaveBeenLastCalledWith('你好')
    expect(page.get('textarea').element.value).toBe('')
    expect(page.get('.compose-submit').text()).toBe('已提交')
  })
})

describe('MomentListView', () => {
  it('同一天的动态归在一起，点图片在页面内打开', async () => {
    const image = { id: 9, url: '/api/media/9' }
    listMoments.mockResolvedValue({
      total: 3,
      items: [
        { id: 3, content: '晚', published_at: '2026-03-02T20:00:00', images: [image] },
        { id: 2, content: '早', published_at: '2026-03-02T08:00:00', images: [] },
        { id: 1, content: '前一天', published_at: '2026-03-01T08:00:00', images: [] }
      ]
    })
    const page = await mountPage(MomentListView)
    const days = page.findAll('.moment-day')
    expect(days.map((day) => day.findAll('article').length)).toEqual([2, 1])
    expect(days[0].get('.day-label').text()).toContain('02')

    await page.get('.moment-image').trigger('click')
    await flushPromises()
    expect(document.querySelector('.viewer-count').textContent.trim()).toBe('1 / 1')
  })
})

import { mount } from '@vue/test-utils'
import { afterEach, describe, expect, it, vi } from 'vitest'
import { defineComponent, h, nextTick, ref } from 'vue'
import HomeArticleBento from '../../src/components/HomeArticleBento.vue'
import LyricsDisplay from '../../src/components/LyricsDisplay.vue'
import { useCountUp } from '../../src/composables/useCountUp.js'
import { morphCover } from '../../src/router/viewTransition.js'

vi.mock('../../src/router/viewTransition.js', () => ({ morphCover: vi.fn() }))

const directives = { tilt: {}, reveal: {} }

function mountCounter(values) {
  let shown
  const Counter = defineComponent({
    setup() {
      shown = useCountUp(() => values.value)
      return () => h('i')
    }
  })
  return { wrapper: mount(Counter), shown: () => shown.value }
}

afterEach(() => {
  vi.unstubAllGlobals()
  vi.clearAllMocks()
})

describe('useCountUp', () => {
  it('逐步滚动到目标值，未知的值原样保留', async () => {
    let frame
    vi.stubGlobal('requestAnimationFrame', (callback) => ((frame = callback), 1))
    vi.stubGlobal('cancelAnimationFrame', () => {})
    const values = ref([13, null])
    const { shown } = mountCounter(values)
    expect(shown()).toEqual([0, null])
    frame(0)
    frame(300)
    expect(shown()[0]).toBeGreaterThan(0)
    expect(shown()[0]).toBeLessThan(13)
    frame(5000)
    expect(shown()).toEqual([13, null])
    values.value = [13, 4]
    await nextTick()
    frame(6000)
    frame(9000)
    expect(shown()).toEqual([13, 4])
  })

  it('减少动态效果时直接显示结果', () => {
    vi.stubGlobal('matchMedia', () => ({ matches: true }))
    expect(mountCounter(ref([36])).shown()).toEqual([36])
  })
})

describe('LyricsDisplay', () => {
  const lines = Array.from({ length: 30 }, (_, index) => `第 ${index} 句`)
  const mountLyrics = (props) =>
    mount(LyricsDisplay, { props, global: { directives } })

  it('只渲染当前句附近的歌词，并高亮当前句', async () => {
    const wrapper = mountLyrics({ lines, current: 12 })
    expect(wrapper.findAll('p')).toHaveLength(9)
    expect(wrapper.get('p.active').text()).toBe('第 12 句')
    await wrapper.setProps({ current: 0 })
    expect(wrapper.get('p.active').text()).toBe('第 0 句')
  })

  it('还没唱到第一句时不高亮；没有歌词时给出说明', async () => {
    const wrapper = mountLyrics({ lines, current: -1 })
    expect(wrapper.find('p.active').exists()).toBe(false)
    await wrapper.setProps({ lines: [] })
    expect(wrapper.text()).toBe('暂时没有歌词')
    await wrapper.setProps({ error: '歌词加载失败' })
    expect(wrapper.text()).toBe('歌词加载失败')
  })
})

describe('HomeArticleBento', () => {
  const articles = Array.from({ length: 7 }, (_, id) => ({
    id,
    slug: `post-${id}`,
    title: `文章 ${id}`,
    cover_url: `/cover-${id}.jpg`,
    published_at: '2026-12-01T00:00:00Z'
  }))
  const mountBento = (items) =>
    mount(HomeArticleBento, {
      props: { articles: items },
      global: {
        directives,
        stubs: { RouterLink: { template: '<a href="#" @click.prevent><slot /></a>' } }
      }
    })

  it('超过一组时显示翻页，点击后滚动到对应位置', async () => {
    expect(mountBento(articles.slice(0, 3)).find('.bento-pager').exists()).toBe(false)
    const wrapper = mountBento(articles)
    expect(wrapper.findAll('.pager-dot')).toHaveLength(3)
    const scrollTo = vi.fn()
    wrapper.get('.bento-track').element.scrollTo = scrollTo
    await wrapper.findAll('.pager-dot')[2].trigger('click')
    expect(scrollTo).toHaveBeenCalledOnce()
    expect(wrapper.get('[aria-label="上一组文章"]').attributes('disabled')).toBeDefined()
  })

  it('普通点击时封面参与转场，用新标签页打开时不参与', async () => {
    const wrapper = mountBento(articles)
    const card = wrapper.get('.bento-card')
    await card.trigger('click', { ctrlKey: true })
    expect(morphCover).not.toHaveBeenCalled()
    await card.trigger('click')
    expect(morphCover).toHaveBeenCalledWith(wrapper.get('.bento-cover').element)
  })
})

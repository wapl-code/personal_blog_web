import { config, mount } from '@vue/test-utils'
import { afterEach, describe, expect, it, vi } from 'vitest'
import HomeArticles from '../../src/components/HomeArticles.vue'
import LyricsDisplay from '../../src/components/LyricsDisplay.vue'
import ProfileCard from '../../src/components/ProfileCard.vue'
import { morphCover } from '../../src/router/viewTransition.js'

vi.mock('../../src/router/viewTransition.js', () => ({ morphCover: vi.fn() }))

config.global.directives = { tilt: {}, liquid: {}, fluid: {} }

afterEach(() => {
  vi.unstubAllGlobals()
  vi.clearAllMocks()
})

describe('LyricsDisplay', () => {
  const lines = Array.from({ length: 30 }, (_, index) => `第 ${index} 句`)
  const mountLyrics = (props) =>
    mount(LyricsDisplay, { props })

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

describe('HomeArticles', () => {
  const articles = Array.from({ length: 4 }, (_, id) => ({
    id,
    slug: `post-${id}`,
    title: `文章 ${id}`,
    cover_url: id === 1 ? null : `/cover-${id}.jpg`,
    published_at: '2026-12-01T00:00:00Z'
  }))
  const mountArticles = (items) =>
    mount(HomeArticles, {
      props: { articles: items },
      global: {
        stubs: { RouterLink: { template: '<a href="#" @click.prevent><slot /></a>' } }
      }
    })

  it('第一篇是头条，其余进列表；没有封面或封面失效时不留空框', async () => {
    const wrapper = mountArticles(articles)
    expect(wrapper.get('.lead h3').text()).toBe('文章 0')
    expect(wrapper.findAll('.row')).toHaveLength(3)
    expect(wrapper.findAll('.row-cover')).toHaveLength(2)
    await wrapper.get('.lead img').trigger('error')
    expect(wrapper.get('.lead .frame-fallback').text()).toBe('文')
    expect(mountArticles(articles.slice(0, 1)).find('.rows').exists()).toBe(false)
  })

  it('普通点击时封面参与转场，用新标签页打开时不参与', async () => {
    const wrapper = mountArticles(articles)
    const lead = wrapper.get('.lead')
    await lead.trigger('click', { ctrlKey: true })
    expect(morphCover).not.toHaveBeenCalled()
    await lead.trigger('click')
    expect(morphCover).toHaveBeenCalledWith(wrapper.get('.lead img').element)
  })
})

describe('ProfileCard', () => {
  const mountHero = (props) =>
    mount(ProfileCard, { props, global: { stubs: { RouterLink: { template: '<a><slot /></a>' } } } })

  it('简介、头像和统计为空时仍然完整', () => {
    const wrapper = mountHero({ displayName: 'wapl 的小站' })
    expect(wrapper.get('h1').text()).toBe('wapl 的小站')
    expect(wrapper.find('.hero-bio').exists()).toBe(false)
    expect(wrapper.find('.hero-stats').exists()).toBe(false)
    expect(wrapper.get('.hero-avatar').text()).toBe('W')
  })
})

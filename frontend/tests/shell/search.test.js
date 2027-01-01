import { flushPromises, mount } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { createMemoryHistory, createRouter } from 'vue-router'
import * as postsApi from '../../src/api/posts.js'
import * as projectsApi from '../../src/api/projects.js'
import SearchPalette from '../../src/components/SearchPalette.vue'
import SiteLayout from '../../src/layouts/SiteLayout.vue'
import { useAuthStore } from '../../src/stores/auth.js'
import { matchesAll, searchTerms, splitHits } from '../../src/utils/searchText.js'

const page = { template: '<i />' }
const post = (id, title) => ({ id, title, slug: `p${id}`, summary: '', cover_url: null })
const project = (id, title, tech_stack = []) => ({
  id,
  title,
  slug: `j${id}`,
  summary: '',
  cover_url: null,
  tech_stack
})

let wrapper
let router

async function mountWith(component, options = {}) {
  router = createRouter({
    history: createMemoryHistory(),
    routes: [
      { path: '/posts/:slug', name: 'post-detail', component: page },
      { path: '/projects/:slug', name: 'project-detail', component: page },
      { path: '/:any(.*)*', name: 'login', component: page }
    ]
  })
  await router.push('/')
  wrapper = mount(component, {
    attachTo: document.body,
    global: {
      plugins: [router],
      directives: { tilt: {}, liquid: {}, dock: {}, fluid: {} },
      ...options
    }
  })
  await flushPromises()
}

// 搜索框显示在 body 里，不在 wrapper 内。
const find = (selector) => document.querySelector(selector)
const titles = () =>
  [...document.querySelectorAll('.search-title')].map((item) => item.textContent.trim())
const selectedTitle = () => find('[aria-selected="true"] .search-title')?.textContent.trim()

async function type(value) {
  const input = find('.search-bar input')
  input.value = value
  input.dispatchEvent(new Event('input'))
  await flushPromises()
  vi.advanceTimersByTime(250)
  await flushPromises()
}

async function press(key, options = {}) {
  find('.search-bar input').dispatchEvent(
    new KeyboardEvent('keydown', { key, bubbles: true, cancelable: true, ...options })
  )
  await flushPromises()
}

beforeEach(() => {
  vi.useFakeTimers({ toFake: ['setTimeout', 'clearTimeout'] })
  setActivePinia(createPinia())
  useAuthStore().user = { id: 1, display_name: 'wapl', role: 'user' }
  vi.spyOn(postsApi, 'listPosts').mockResolvedValue({ items: [] })
  vi.spyOn(projectsApi, 'listProjects').mockResolvedValue({ items: [] })
})
afterEach(() => {
  wrapper?.unmount()
  vi.useRealTimers()
  vi.unstubAllGlobals()
})

describe('搜索文字处理', () => {
  it('按空格分词，不分大小写，每个词都要出现', () => {
    expect(searchTerms('  Vue   前端 ')).toEqual(['Vue', '前端'])
    expect(matchesAll(['vue', '前端'], '前端笔记', 'VUE 3')).toBe(true)
    expect(matchesAll(['vue', '后端'], '前端笔记', 'VUE 3')).toBe(false)
  })

  it('标出命中的部分，特殊字符按原样匹配', () => {
    expect(splitHits('C++ 入门', ['c++'])).toEqual([
      { text: 'C++', hit: true },
      { text: ' 入门', hit: false }
    ])
    expect(splitHits('<b>x</b>', [])).toEqual([{ text: '<b>x</b>', hit: false }])
  })
})

describe('全站搜索', () => {
  it('没输入时列出页面；输入后列出文章、项目和页面', async () => {
    postsApi.listPosts.mockResolvedValue({ items: [post(1, 'Vue 笔记')] })
    projectsApi.listProjects.mockResolvedValue({
      items: [project(1, '小工具', ['Vue']), project(2, '别的')]
    })
    await mountWith(SearchPalette)
    expect(titles()).toContain('音乐')
    await type('vue')
    expect(postsApi.listPosts).toHaveBeenCalledWith({ q: 'vue', page_size: 6 })
    expect(titles()).toEqual(['Vue 笔记', '小工具'])
    await type('音乐')
    expect(titles()).toContain('音乐')
  })

  it('方向键选择，回车打开并关闭搜索框', async () => {
    postsApi.listPosts.mockResolvedValue({ items: [post(1, '甲'), post(2, '乙')] })
    await mountWith(SearchPalette)
    await type('x')
    expect(selectedTitle()).toBe('甲')
    await press('ArrowDown')
    expect(selectedTitle()).toBe('乙')
    await press('ArrowDown')
    expect(selectedTitle()).toBe('甲')
    await press('ArrowUp')
    await press('Enter')
    expect(router.currentRoute.value.fullPath).toBe('/posts/p2')
    expect(wrapper.emitted('close')).toBeTruthy()
  })

  it('输入法组词时的回车不会打开结果', async () => {
    postsApi.listPosts.mockResolvedValue({ items: [post(1, '甲')] })
    await mountWith(SearchPalette)
    await type('x')
    await press('Enter', { isComposing: true })
    expect(router.currentRoute.value.fullPath).toBe('/')
  })

  it('先发出的请求后返回时，不覆盖新结果', async () => {
    let finishOld
    postsApi.listPosts
      .mockReturnValueOnce(new Promise((resolve) => (finishOld = resolve)))
      .mockResolvedValue({ items: [post(2, '新结果')] })
    await mountWith(SearchPalette)
    await type('旧')
    await type('新')
    finishOld({ items: [post(1, '旧结果')] })
    await flushPromises()
    expect(titles()).toEqual(['新结果'])
  })

  it('没有结果和搜索失败分别说明', async () => {
    await mountWith(SearchPalette)
    await type('zzz')
    expect(find('.search-empty').textContent).toContain('没有找到')
    postsApi.listPosts.mockRejectedValue(new Error('x'))
    await type('yyy')
    expect(find('.search-empty')).toBeNull()
    expect(find('.search-error').textContent).toContain('文章搜索失败')
  })
})

describe('搜索入口', () => {
  async function settle() {
    await vi.dynamicImportSettled()
    await flushPromises()
  }

  async function pressCtrlK() {
    window.dispatchEvent(
      new KeyboardEvent('keydown', { key: 'k', ctrlKey: true, cancelable: true })
    )
    await flushPromises()
    await settle()
  }

  async function mountLayout(narrow) {
    vi.stubGlobal('matchMedia', () => ({
      matches: narrow,
      addEventListener() {},
      removeEventListener() {}
    }))
    vi.stubGlobal(
      'fetch',
      vi.fn(
        async () =>
          new Response('{"tracks":[]}', { headers: { 'content-type': 'application/json' } })
      )
    )
    await mountWith(SiteLayout)
  }

  it('Ctrl+K 打开，再按一次关闭', async () => {
    await mountLayout(false)
    expect(find('.search-palette')).toBeNull()
    await pressCtrlK()
    expect(find('.search-palette')).not.toBeNull()
    await pressCtrlK()
    expect(find('.search-palette')).toBeNull()
  })

  it.each([
    [false, '.sidebar [aria-label="搜索"]'],
    [true, '.mobile-topbar [aria-label="搜索"]']
  ])('点按钮打开（窄屏：%s）', async (narrow, selector) => {
    await mountLayout(narrow)
    await wrapper.get(selector).trigger('click')
    await settle()
    expect(find('.search-palette')).not.toBeNull()
  })
})

import { flushPromises, mount } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { defineComponent, h, nextTick, ref } from 'vue'
import { createMemoryHistory, createRouter, RouterView } from 'vue-router'
import { useDialogFocus } from '../../src/composables/useDialogFocus.js'
import { useEditorDraft } from '../../src/composables/useEditorDraft.js'
import { usePagedList } from '../../src/composables/usePagedList.js'
import { useAuthStore } from '../../src/stores/auth.js'

const Blank = { render: () => h('div') }

async function mountAt(path, component) {
  const router = createRouter({
    history: createMemoryHistory(),
    routes: [
      { path: '/list', name: 'list', component },
      { path: '/other', name: 'other', component: Blank },
      { path: '/login', name: 'login', component: Blank }
    ]
  })
  await router.push(path)
  const wrapper = mount(
    { render: () => h(RouterView) },
    { global: { plugins: [router] }, attachTo: document.body }
  )
  await flushPromises()
  return { router, wrapper }
}

function deferred() {
  let resolve, reject
  const promise = new Promise((a, b) => ([resolve, reject] = [a, b]))
  return { promise, resolve, reject }
}

afterEach(() => {
  document.body.innerHTML = ''
  window.localStorage.clear()
})

describe('usePagedList', () => {
  let list
  const host = (fetchPage, options) =>
    defineComponent({
      setup() {
        list = usePagedList(fetchPage, options)
        return () => h('div')
      }
    })

  it('从地址读取页码和筛选条件，翻页写回地址', async () => {
    const fetchPage = vi.fn(async () => ({ items: [1], total: 35 }))
    const { router } = await mountAt(
      '/list?page=2&tag=vue',
      host(fetchPage, { filterKeys: ['tag'] })
    )
    expect(fetchPage).toHaveBeenLastCalledWith({ page: 2, page_size: 10, tag: 'vue' })
    expect(list.totalPages.value).toBe(4)

    list.goToPage(3)
    await flushPromises()
    expect(router.currentRoute.value.query).toEqual({ page: '3', tag: 'vue' })

    await list.setFilters({ tag: '' })
    await flushPromises()
    expect(router.currentRoute.value.query).toEqual({})
    expect(fetchPage).toHaveBeenLastCalledWith({ page: 1, page_size: 10, tag: '' })
  })

  it('丢弃较晚返回的旧响应', async () => {
    const slow = deferred()
    const fetchPage = vi
      .fn()
      .mockReturnValueOnce(slow.promise)
      .mockResolvedValue({ items: ['new'], total: 30 })
    const { router } = await mountAt('/list', host(fetchPage))
    await router.push('/list?page=2')
    await flushPromises()
    slow.resolve({ items: ['old'], total: 30 })
    await flushPromises()
    expect(list.items.value).toEqual(['new'])
    expect(list.loading.value).toBe(false)
  })

  it('当前页被删空时退回最后一页', async () => {
    const fetchPage = vi.fn(async ({ page }) => ({
      items: page === 1 ? ['a'] : [],
      total: 10
    }))
    const { router } = await mountAt('/list?page=2', host(fetchPage))
    await flushPromises()
    expect(router.currentRoute.value.query.page).toBeUndefined()
    expect(list.items.value).toEqual(['a'])
  })

  it('离开页面时不会再发请求；失败后可以重试', async () => {
    const fetchPage = vi
      .fn()
      .mockRejectedValueOnce(new Error('boom'))
      .mockResolvedValue({ items: ['ok'], total: 1 })
    const { router } = await mountAt('/list?page=1', host(fetchPage))
    expect(list.error.value).toBe('加载失败，请稍后再试')
    await list.reload()
    expect(list.items.value).toEqual(['ok'])
    await router.push('/other?page=4')
    await flushPromises()
    expect(fetchPage).toHaveBeenCalledTimes(2)
  })

  it('urlState 为 false 时只在内存中翻页', async () => {
    const fetchPage = vi.fn(async () => ({ items: [1], total: 30 }))
    const { router } = await mountAt('/list', host(fetchPage, { urlState: false }))
    list.goToPage(2)
    await flushPromises()
    expect(list.page.value).toBe(2)
    expect(router.currentRoute.value.query).toEqual({})
  })
})

describe('useEditorDraft', () => {
  let draft
  let text
  let auth
  const Editor = defineComponent({
    setup() {
      text = ref('')
      draft = useEditorDraft({
        key: () => 'post:1',
        snapshot: () => ({ text: text.value }),
        apply: (data) => (text.value = data.text)
      })
      text.value = '服务器版本'
      draft.begin('v1')
      return () => h('div')
    }
  })

  beforeEach(() => {
    setActivePinia(createPinia())
    auth = useAuthStore()
    auth.setUser({ id: 7, role: 'admin' })
  })

  it('登录过期时直接离开并保留草稿，回来后可以恢复', async () => {
    const confirm = vi.spyOn(window, 'confirm').mockReturnValue(false)
    const { router } = await mountAt('/list', Editor)
    text.value = '写了很久的内容'
    await nextTick()
    auth.clearSession()
    await router.push('/login')
    expect(router.currentRoute.value.name).toBe('login')
    expect(confirm).not.toHaveBeenCalled()

    auth.setUser({ id: 7, role: 'admin' })
    await router.push('/list')
    await flushPromises()
    expect(draft.pendingDraft.value.isStale).toBe(false)
    draft.restoreDraft()
    expect(text.value).toBe('写了很久的内容')
  })

  it('有未保存内容时离开需要确认', async () => {
    const confirm = vi.spyOn(window, 'confirm').mockReturnValue(false)
    const { router } = await mountAt('/list', Editor)
    text.value = '改动'
    await nextTick()
    await router.push('/other')
    expect(confirm).toHaveBeenCalledOnce()
    expect(router.currentRoute.value.name).toBe('list')
  })

  it('保存期间继续输入的内容仍然是未保存状态', async () => {
    await mountAt('/list', Editor)
    text.value = '提交的内容'
    const submitted = { text: text.value }
    text.value = '提交的内容，又写了一句'
    draft.markSaved('v2', submitted)
    expect(draft.isDirty.value).toBe(true)
    draft.markSaved('v3')
    expect(draft.isDirty.value).toBe(false)
    expect(window.localStorage.length).toBe(0)
  })

  it('其他账号看不到草稿', async () => {
    const { router } = await mountAt('/list', Editor)
    text.value = '私有内容'
    await nextTick()
    auth.clearSession()
    await router.push('/login')
    auth.setUser({ id: 8, role: 'admin' })
    await router.push('/list')
    await flushPromises()
    expect(draft.pendingDraft.value).toBeNull()
  })
})

describe('useDialogFocus', () => {
  it('移入焦点，Esc 关闭，并把焦点还给触发按钮', async () => {
    const open = ref(false)
    const panel = ref(null)
    const onClose = vi.fn(() => (open.value = false))
    mount(
      defineComponent({
        setup() {
          useDialogFocus(open, panel, { onClose })
          return () => [
            h('button', { id: 'trigger' }),
            open.value ? h('div', { ref: panel, tabindex: -1, id: 'panel' }) : null
          ]
        }
      }),
      { attachTo: document.body }
    )
    const trigger = document.getElementById('trigger')
    trigger.focus()
    open.value = true
    await flushPromises()
    expect(document.activeElement.id).toBe('panel')
    document.dispatchEvent(new KeyboardEvent('keydown', { key: 'Escape' }))
    await flushPromises()
    expect(onClose).toHaveBeenCalledOnce()
    expect(document.activeElement).toBe(trigger)
  })
})

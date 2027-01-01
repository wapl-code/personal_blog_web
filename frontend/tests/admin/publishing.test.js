import { flushPromises, mount } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { createMemoryHistory, createRouter } from 'vue-router'
import * as postsApi from '../../src/api/posts.js'
import * as usersApi from '../../src/api/users.js'
import AdminPostEditorView from '../../src/views/admin/AdminPostEditorView.vue'
import AdminPostsView from '../../src/views/admin/AdminPostsView.vue'
import AdminUsersView from '../../src/views/admin/AdminUsersView.vue'
import { isScheduled } from '../../src/views/admin/helpers.js'

const PAST = '2026-01-02T03:04:05Z'
const FUTURE = '2099-01-02T03:04:05Z'
const post = (changes = {}) => ({
  id: 7,
  title: '现在的标题',
  slug: 'first',
  summary: '',
  content_md: '现在的正文',
  cover_url: null,
  tags: [],
  status: 'published',
  published_at: PAST,
  updated_at: 'v1',
  ...changes
})

let wrapper
async function open(component, path = '/list') {
  const page = { template: '<div />' }
  const router = createRouter({
    history: createMemoryHistory(),
    routes: [
      { path: '/admin/posts/:id/edit', name: 'admin-post-edit', component },
      { path: '/list', name: 'list', component },
      { path: '/new', name: 'admin-post-new', component: page },
      { path: '/posts', name: 'admin-posts', component: page },
      { path: '/:rest(.*)', component: page }
    ]
  })
  await router.push(path)
  wrapper = mount(
    { template: '<RouterView />' },
    { attachTo: document.body, global: { plugins: [router] } }
  )
  await flushPromises()
}
const button = (text, root = document) =>
  [...root.querySelectorAll('button')].find((item) => item.textContent.trim() === text)

beforeEach(() => {
  localStorage.clear()
  setActivePinia(createPinia())
})
afterEach(() => wrapper?.unmount())

describe('定时发布', () => {
  it('只有设为发布且时间在以后才算定时', () => {
    expect(isScheduled({ status: 'published', published_at: FUTURE })).toBe(true)
    expect(isScheduled({ status: 'draft', published_at: FUTURE })).toBe(false)
    expect(isScheduled({ status: 'published', published_at: PAST })).toBe(false)
    expect(isScheduled({ status: 'published', published_at: '' })).toBe(false)
    expect(isScheduled({ status: 'published', published_at: null })).toBe(false)
  })

  it('编辑页给出说明，并且不显示打不开的“查看”', async () => {
    vi.spyOn(postsApi, 'getAdminPost').mockResolvedValue(post())
    await open(AdminPostEditorView, '/admin/posts/7/edit')
    expect(wrapper.find('.editor-view').exists()).toBe(true)
    await wrapper.get('#post-published').setValue('2099-01-02T03:04:05')
    expect(wrapper.text()).toContain('定时发布：')
    wrapper.unmount()

    postsApi.getAdminPost.mockResolvedValue(post({ published_at: FUTURE }))
    await open(AdminPostEditorView, '/admin/posts/7/edit')
    expect(wrapper.find('.editor-view').exists()).toBe(false)
  })

  it('列表标出定时发布', async () => {
    vi.spyOn(postsApi, 'listAdminPosts').mockResolvedValue({
      items: [post(), post({ id: 8, published_at: FUTURE })],
      total: 2
    })
    await open(AdminPostsView)
    const badges = wrapper.findAll('.admin-row .badge').map((item) => item.text())
    expect(badges).toEqual(['已发布', '定时发布'])
  })
})

describe('历史版本', () => {
  const items = [
    { id: 2, title: '第二版', saved_at: PAST, length: 2 },
    { id: 1, title: '第一版', saved_at: PAST, length: 2 }
  ]

  it('选一版放进编辑器，不会自动保存', async () => {
    vi.spyOn(postsApi, 'getAdminPost').mockResolvedValue(post())
    vi.spyOn(postsApi, 'listPostRevisions').mockResolvedValue({ items })
    vi.spyOn(postsApi, 'getPostRevision').mockImplementation(async (_post, id) => ({
      ...items.find((item) => item.id === id),
      summary: '旧摘要',
      content_md: `正文${id}`
    }))
    const update = vi.spyOn(postsApi, 'updatePost')
    await open(AdminPostEditorView, '/admin/posts/7/edit')
    button('历史版本').click()
    await flushPromises()
    expect(document.querySelector('.revisions-preview pre').textContent).toBe('正文2')
    document.querySelectorAll('.revisions-list button')[1].click()
    await flushPromises()
    button('用这一版').click()
    await flushPromises()

    expect(document.querySelector('.revisions')).toBeNull()
    expect(wrapper.get('#post-title').element.value).toBe('第一版')
    expect(wrapper.get('#post-content').element.value).toBe('正文1')
    expect(update).not.toHaveBeenCalled()
  })
})

describe('用户管理', () => {
  const user = (changes) => ({
    id: 1,
    email: 'a@example.com',
    display_name: '甲',
    avatar_url: null,
    role: 'user',
    is_active: true,
    created_at: PAST,
    message_count: 0,
    ...changes
  })

  it('停用前确认；管理员没有停用按钮', async () => {
    const list = vi.spyOn(usersApi, 'listUsers').mockResolvedValue({
      items: [user(), user({ id: 2, email: 'boss@example.com', role: 'admin' })],
      total: 2
    })
    const setActive = vi.spyOn(usersApi, 'setUserActive').mockResolvedValue({})
    const confirm = vi.spyOn(window, 'confirm').mockReturnValue(false)
    await open(AdminUsersView)
    const rows = wrapper.findAll('.admin-row')
    expect(rows[1].find('button').exists()).toBe(false)

    await rows[0].get('button').trigger('click')
    expect(setActive).not.toHaveBeenCalled()
    confirm.mockReturnValue(true)
    await rows[0].get('button').trigger('click')
    await flushPromises()
    expect(setActive).toHaveBeenCalledWith(1, false)
    expect(list).toHaveBeenCalledTimes(2)
  })

  it('操作失败时保留列表并说明原因', async () => {
    vi.spyOn(usersApi, 'listUsers').mockResolvedValue({
      items: [user({ is_active: false })],
      total: 1
    })
    vi.spyOn(usersApi, 'setUserActive').mockRejectedValue(new Error('网络断了'))
    await open(AdminUsersView)
    await wrapper.get('.admin-row button').trigger('click')
    await flushPromises()
    expect(wrapper.find('.admin-row').exists()).toBe(true)
    expect(wrapper.text()).toMatch(/操作失败|网络断了/)
  })
})

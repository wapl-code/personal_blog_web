import { flushPromises, mount } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { createMemoryHistory, createRouter } from 'vue-router'
import * as mediaApi from '../../src/api/media.js'
import * as postsApi from '../../src/api/posts.js'
import * as projectsApi from '../../src/api/projects.js'
import * as siteApi from '../../src/api/site.js'
import { useMediaUpload } from '../../src/composables/useMediaUpload.js'
import AdminPostEditorView from '../../src/views/admin/AdminPostEditorView.vue'
import AdminProjectEditorView from '../../src/views/admin/AdminProjectEditorView.vue'
import AdminSettingsView from '../../src/views/admin/AdminSettingsView.vue'
import { changedDateTime, parseList, toDateTimeLocal } from '../../src/views/admin/helpers.js'

const PUBLISHED = '2026-01-02T03:04:05.678Z'
const post = (changes = {}) => ({
  id: 7,
  title: '标题',
  slug: 'first',
  summary: '',
  content_md: '正文',
  cover_url: null,
  tags: ['Vue'],
  status: 'published',
  published_at: PUBLISHED,
  updated_at: 'v1',
  ...changes
})

let wrapper
async function open(component, path) {
  const page = { template: '<div />' }
  const router = createRouter({
    history: createMemoryHistory(),
    routes: [
      { path: '/admin/posts/new', name: 'admin-post-new', component },
      { path: '/admin/posts/:id/edit', name: 'admin-post-edit', component },
      { path: '/admin/projects/new', name: 'admin-project-new', component },
      { path: '/admin/projects/:id/edit', name: 'admin-project-edit', component },
      { path: '/admin/settings', name: 'admin-settings', component },
      { path: '/:rest(.*)', name: 'other', component: page },
      { path: '/p', name: 'admin-posts', component: page },
      { path: '/q', name: 'admin-projects', component: page }
    ]
  })
  await router.push(path)
  wrapper = mount({ template: '<RouterView />' }, { global: { plugins: [router] } })
  await flushPromises()
  return router
}
const submit = async () => {
  await wrapper.get('form').trigger('submit')
  await flushPromises()
}

beforeEach(() => {
  window.localStorage.clear()
  setActivePinia(createPinia())
})
afterEach(() => wrapper?.unmount())

describe('文章编辑', () => {
  it('提交读到的版本；没改过的发布时间不重新提交', async () => {
    vi.spyOn(postsApi, 'getAdminPost').mockResolvedValue(post())
    const update = vi.spyOn(postsApi, 'updatePost').mockResolvedValue(post({ updated_at: 'v2' }))
    await open(AdminPostEditorView, '/admin/posts/7/edit')
    await wrapper.get('#post-title').setValue('新标题')
    await submit()
    expect(update).toHaveBeenCalledWith(
      '7',
      expect.objectContaining({ title: '新标题', published_at: null, expected_updated_at: 'v1' })
    )
  })

  it('别处更新过时保留自己的内容，选择覆盖后以看过的版本为准', async () => {
    vi.spyOn(postsApi, 'getAdminPost')
      .mockResolvedValueOnce(post())
      .mockResolvedValue(post({ title: '别处的标题', updated_at: 'v5' }))
    const update = vi
      .spyOn(postsApi, 'updatePost')
      .mockRejectedValueOnce(Object.assign(new Error('已更新'), { status: 409, code: 'POST_STALE' }))
      .mockResolvedValue(post({ title: '我的标题', updated_at: 'v6' }))
    await open(AdminPostEditorView, '/admin/posts/7/edit')
    await wrapper.get('#post-title').setValue('我的标题')
    await submit()
    const button = (text) => wrapper.findAll('button').find((item) => item.text() === text)
    await button('看看改了什么').trigger('click')
    await flushPromises()
    expect(wrapper.get('.editor-changes').text()).toContain('别处的标题')
    expect(wrapper.get('#post-title').element.value).toBe('我的标题')
    await button('用我的内容覆盖').trigger('click')
    await flushPromises()
    expect(update.mock.lastCall[1].expected_updated_at).toBe('v5')
    expect(wrapper.find('.editor-changes').exists()).toBe(false)
  })

  it('新建保存后留在编辑页', async () => {
    vi.spyOn(postsApi, 'createPost').mockResolvedValue(post())
    const router = await open(AdminPostEditorView, '/admin/posts/new')
    await wrapper.get('#post-title').setValue('Hello C++')
    expect(wrapper.get('#post-slug').element.value).toBe('hello-cpp')
    await submit()
    expect(router.currentRoute.value.fullPath).toBe('/admin/posts/7/edit')
  })
})

describe('项目编辑', () => {
  it('提交角色、时间和技术栈，并检查技术栈长度', async () => {
    const create = vi.spyOn(projectsApi, 'createProject').mockResolvedValue({
      ...post(),
      description_md: '',
      demo_url: null,
      repo_url: null,
      tech_stack: ['Vue 3'],
      role: '后端',
      period: '',
      sort_order: 0
    })
    await open(AdminProjectEditorView, '/admin/projects/new')
    await wrapper.get('#project-title').setValue('Tool')
    await wrapper.get('#project-role').setValue(' 后端 ')
    await wrapper.get('#project-tech').setValue('x'.repeat(31))
    await submit()
    expect(create).not.toHaveBeenCalled()
    expect(wrapper.get('[role="alert"]').text()).toContain('超过 30 个字符')
    await wrapper.get('#project-tech').setValue('Vue 3，FastAPI, Vue 3')
    await submit()
    expect(create).toHaveBeenCalledWith(
      expect.objectContaining({ role: '后端', period: '', tech_stack: ['Vue 3', 'FastAPI'] })
    )
  })
})

describe('站点设置', () => {
  const settings = {
    title: '小站',
    subtitle: '',
    display_name: 'wapl',
    bio: '',
    avatar_url: '',
    started_at: PUBLISHED,
    social_links: [],
    footer_links: [],
    status_badges: [],
    about_markdown: '',
    login_intro: '',
    public_sections: [],
    version: 'a'
  }

  it('公开栏目前需要确认，取消就不保存', async () => {
    vi.spyOn(siteApi, 'getAdminSite').mockResolvedValue(settings)
    vi.spyOn(siteApi, 'getPublicSite').mockResolvedValue({})
    const update = vi
      .spyOn(siteApi, 'updateAdminSite')
      .mockResolvedValue({ ...settings, public_sections: ['posts'], version: 'b' })
    const confirm = vi.spyOn(window, 'confirm').mockReturnValue(false)
    await open(AdminSettingsView, '/admin/settings')
    await wrapper.get('.public-sections input[value="posts"]').setValue(true)
    await submit()
    expect(confirm.mock.lastCall[0]).toContain('文章')
    expect(update).not.toHaveBeenCalled()
    confirm.mockReturnValue(true)
    await submit()
    expect(update).toHaveBeenCalledWith(
      expect.objectContaining({ public_sections: ['posts'], expected_version: 'a' })
    )
  })
})

describe('辅助函数', () => {
  it('时间没有改动时返回 null，改动后返回 ISO 时间', () => {
    const local = toDateTimeLocal(PUBLISHED)
    expect(changedDateTime(local, PUBLISHED)).toBeNull()
    expect(changedDateTime('', PUBLISHED)).toBeNull()
    expect(changedDateTime('2026-05-06T07:08:09', PUBLISHED)).toBe(
      new Date('2026-05-06T07:08:09').toISOString()
    )
  })

  it('标签支持中英文逗号并去重', () => {
    expect(parseList(' Vue，Python, ,Vue')).toEqual(['Vue', 'Python'])
  })

  it('单张上传失败不影响其余图片，只重试可以重试的', async () => {
    const file = (name, type = 'image/png') => new File(['x'], name, { type })
    const send = vi
      .spyOn(mediaApi, 'uploadMedia')
      .mockRejectedValueOnce(new Error('网络异常'))
      .mockImplementation((item) => Promise.resolve({ id: item.name }))
    const uploads = useMediaUpload()
    const done = await uploads.upload([file('a.txt', 'text/plain'), file('b.png'), file('c.png')])
    expect(done).toEqual([{ id: 'c.png' }])
    expect(uploads.failures.value.map((item) => item.name)).toEqual(['a.txt', 'b.png'])
    expect(await uploads.retry()).toEqual([{ id: 'b.png' }])
    expect(uploads.failures.value.map((item) => item.name)).toEqual(['a.txt'])
    expect(send).toHaveBeenCalledTimes(3)
  })
})

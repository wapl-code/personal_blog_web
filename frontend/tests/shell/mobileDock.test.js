import { mount } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import { beforeEach, describe, expect, it } from 'vitest'
import { createMemoryHistory, createRouter } from 'vue-router'
import MobileDock from '../../src/components/MobileDock.vue'
import { useAuthStore } from '../../src/stores/auth.js'
import { useSiteStore } from '../../src/stores/site.js'

const page = { template: '<i />' }

describe('手机底部停靠栏', () => {
  beforeEach(() => setActivePinia(createPinia()))

  async function mountAt(path) {
    const router = createRouter({
      history: createMemoryHistory(),
      routes: [{ path: '/:any(.*)*', component: page }]
    })
    await router.push(path)
    return mount(MobileDock, {
      global: { plugins: [router], directives: { dock: {}, liquid: {} } }
    })
  }
  const labels = (wrapper) => wrapper.findAll('.dock-item').map((item) => item.text())
  const pillIndex = (wrapper) =>
    wrapper.get('.dock-pill').element.style.getPropertyValue('--active-index')

  it('登录后显示常用四项和“更多”，高亮停在当前栏目', async () => {
    useAuthStore().user = { id: 1, display_name: 'wapl', role: 'member' }
    const wrapper = await mountAt('/posts/some-post')
    expect(labels(wrapper)).toEqual(['首页', '文章', '音乐', '照片墙', '更多'])
    expect(wrapper.get('[aria-current="page"]').text()).toBe('文章')
    expect(pillIndex(wrapper)).toBe('1')
  })

  it('当前页不在四项里时高亮“更多”，点击后打开完整导航', async () => {
    useAuthStore().user = { id: 1, display_name: 'wapl', role: 'member' }
    const wrapper = await mountAt('/guestbook')
    expect(wrapper.find('[aria-current="page"]').exists()).toBe(false)
    expect(pillIndex(wrapper)).toBe('4')
    await wrapper.get('button').trigger('click')
    expect(wrapper.emitted('more')).toHaveLength(1)
  })

  it('未登录时只显示公开的栏目', async () => {
    useSiteStore().publicInfo.public_sections = ['posts', 'about']
    const wrapper = await mountAt('/')
    expect(labels(wrapper)).toEqual(['首页', '文章', '关于', '更多'])
  })
})

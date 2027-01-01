import { mount } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import { beforeEach, describe, expect, it } from 'vitest'
import { createMemoryHistory, createRouter } from 'vue-router'
import Sidebar from '../../src/components/Sidebar.vue'
import { useAuthStore } from '../../src/stores/auth.js'

const page = { template: '<i />' }

describe('Sidebar', () => {
  beforeEach(() => setActivePinia(createPinia()))

  async function mountAt(path) {
    useAuthStore().user = { id: 1, display_name: 'wapl', role: 'member' }
    const router = createRouter({
      history: createMemoryHistory(),
      routes: [{ path: '/:any(.*)*', name: 'login', component: page }]
    })
    await router.push(path)
    const wrapper = mount(Sidebar, {
      global: { plugins: [router], directives: { tilt: {}, liquid: {}, dock: {}, fluid: {} } }
    })
    return { router, wrapper }
  }
  const pillIndex = (wrapper) =>
    Number(wrapper.get('.nav-list').element.style.getPropertyValue('--active-index'))
  const activeIndex = (wrapper) =>
    wrapper.findAll('.nav-item').findIndex((item) => item.classes('active'))

  it('玻璃片跟着当前页移动，详情页仍停在所属栏目', async () => {
    const { router, wrapper } = await mountAt('/')
    expect(pillIndex(wrapper)).toBe(0)
    await router.push('/posts/post-1')
    expect(wrapper.get('.nav-item.active').text()).toBe('文章')
    expect(pillIndex(wrapper)).toBe(activeIndex(wrapper))
  })

  it('记住收起状态，下次打开仍然收起', async () => {
    const { wrapper } = await mountAt('/')
    expect(wrapper.get('.sidebar-wrap').classes()).not.toContain('collapsed')
    await wrapper.get('.toggle').trigger('click')
    wrapper.unmount()
    const again = await mountAt('/')
    expect(again.wrapper.get('.sidebar-wrap').classes()).toContain('collapsed')
    localStorage.clear()
  })

  it('当前页不在导航里时不显示玻璃片', async () => {
    const { wrapper } = await mountAt('/nope')
    expect(wrapper.find('.nav-pill').exists()).toBe(false)
    expect(activeIndex(wrapper)).toBe(-1)
  })
})

import { flushPromises, mount } from '@vue/test-utils'
import { afterEach, describe, expect, it, vi } from 'vitest'
import ArticleBody from '../../src/components/ArticleBody.vue'
import { renderMarkdownWithToc } from '../../src/utils/markdown.js'
import { mediaImage } from '../../src/utils/media.js'

vi.mock('vue-router', () => ({ useRoute: () => ({}), useRouter: () => ({}) }))

afterEach(() => {
  document.body.innerHTML = ''
})

describe('mediaImage', () => {
  it('图库图片给出多种宽度，默认地址满足电脑上的显示宽度', () => {
    const image = mediaImage('/api/media/7', { desktop: 560, phone: 92 })
    expect(image.src).toBe('/api/media/7?w=600')
    expect(image.srcset).toContain('/api/media/7?w=400 400w')
    expect(image.sizes).toContain('(max-width: 900px) 92vw, 560px')
    // src 要最后设置，避免多下载一次。
    expect(Object.keys(image).at(-1)).toBe('src')
  })

  it('外部图片原样使用', () => {
    expect(mediaImage('https://a.example/b.png', { desktop: 560 })).toEqual({ src: 'https://a.example/b.png' })
    expect(mediaImage(null, { desktop: 560 })).toEqual({ src: null })
  })
})

describe('正文图片放大', () => {
  const markdown = [
    '![第一张](/api/media/1)',
    '[![带链接](/api/media/2)](https://a.example)',
    '![外部](https://a.example/c.png)'
  ].join('\n\n')

  function mountBody() {
    return mount(ArticleBody, {
      props: { html: renderMarkdownWithToc(markdown).html },
      attachTo: document.body,
      global: { directives: { liquid: {} } }
    })
  }

  it('点击打开大图，可以在本文图片间切换；带链接的图片不参与', async () => {
    const wrapper = mountBody()
    const images = wrapper.findAll('.markdown-body img')
    expect(images.map((image) => image.attributes('role'))).toEqual(['button', undefined, 'button'])
    await images[2].trigger('click')
    await vi.waitFor(() => expect(document.querySelector('.viewer')).not.toBeNull())
    expect(document.querySelector('.viewer-count').textContent).toBe('2 / 2')
    expect(document.querySelector('.viewer-image').getAttribute('src')).toBe('https://a.example/c.png')
    document.querySelector('.viewer-prev').click()
    await flushPromises()
    expect(document.querySelector('.viewer-image').getAttribute('src')).toBe('/api/media/1?w=1600')
    wrapper.unmount()
  })

  it('键盘回车也能打开', async () => {
    const wrapper = mountBody()
    await wrapper.get('.markdown-body img').trigger('keydown', { key: 'Enter' })
    await vi.waitFor(() => expect(document.querySelector('.viewer')).not.toBeNull())
    wrapper.unmount()
  })
})

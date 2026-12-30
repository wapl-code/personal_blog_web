import { mount } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import LyricsCarousel from '../../src/components/LyricsCarousel.vue'
import { useMusicStore } from '../../src/stores/music.js'

// 每句高 50，可视区高 200；第 n 句居中时滚动位置是 n * 50。
const LINE = 50
const HEIGHT = 200

describe('歌词轮播', () => {
  let music
  let wrapper
  let list

  beforeEach(() => {
    vi.useFakeTimers()
    setActivePinia(createPinia())
    music = useMusicStore()
    music.lyricLines = Array.from({ length: 8 }, (_, index) => ({ time: index * 10, text: `第 ${index} 句` }))
    music.duration = 60
    music.currentLyricIndex = 2
    vi.spyOn(music, 'seekTo').mockImplementation(() => {})
    // jsdom 不排版，按固定行高提供位置。
    vi.spyOn(HTMLElement.prototype, 'offsetHeight', 'get').mockReturnValue(LINE)
    vi.spyOn(HTMLElement.prototype, 'clientHeight', 'get').mockReturnValue(HEIGHT)
    vi.spyOn(HTMLElement.prototype, 'offsetTop', 'get').mockImplementation(function () {
      return HEIGHT / 2 - LINE / 2 + [...this.parentNode.children].indexOf(this) * LINE
    })
    Element.prototype.scrollTo = vi.fn(function ({ top }) {
      this.scrollTop = top
    })
    wrapper = mount(LyricsCarousel)
    list = wrapper.get('.lyrics-list')
  })
  afterEach(() => {
    wrapper.unmount()
    delete Element.prototype.scrollTo
    vi.useRealTimers()
  })

  async function flipTo(index) {
    await list.trigger('wheel', { deltaY: 100 })
    list.element.scrollTop = index * LINE
    await list.trigger('scroll')
  }

  it('当前句停在中间并高亮，换句时跟着滚动', async () => {
    expect(list.element.scrollTop).toBe(2 * LINE)
    expect(wrapper.get('.active').text()).toBe('第 2 句')
    music.currentLyricIndex = 3
    await wrapper.vm.$nextTick()
    expect(list.element.scrollTop).toBe(3 * LINE)
    expect(wrapper.get('.active').text()).toBe('第 3 句')
  })

  it('翻到别的句子：先高亮并提示时间，停下后才跳转', async () => {
    await flipTo(5)
    expect(wrapper.get('.active').text()).toBe('第 5 句')
    expect(wrapper.get('.jump-hint').text()).toBe('跳到 00:50')
    expect(music.seekTo).not.toHaveBeenCalled()
    // 翻动期间歌曲继续唱，不会把歌词拉回去。
    music.currentLyricIndex = 3
    await wrapper.vm.$nextTick()
    expect(list.element.scrollTop).toBe(5 * LINE)
    vi.advanceTimersByTime(600)
    expect(music.seekTo).toHaveBeenCalledExactlyOnceWith(50)
  })

  it('只碰了一下没有翻到别的句子，不跳转', async () => {
    await list.trigger('wheel', { deltaY: 10 })
    music.currentLyricIndex = 3
    vi.advanceTimersByTime(600)
    expect(music.seekTo).not.toHaveBeenCalled()
    expect(list.element.scrollTop).toBe(3 * LINE)
  })

  it('手指没有离开屏幕时不跳转', async () => {
    await list.trigger('touchstart')
    await list.trigger('touchmove')
    list.element.scrollTop = 4 * LINE
    await list.trigger('scroll')
    vi.advanceTimersByTime(2000)
    expect(music.seekTo).not.toHaveBeenCalled()
    await list.trigger('touchend', { touches: [] })
    vi.advanceTimersByTime(600)
    expect(music.seekTo).toHaveBeenCalledExactlyOnceWith(40)
  })

  it('试听片段以外的歌词不能跳，回到正在唱的一句', async () => {
    await flipTo(7)
    expect(wrapper.get('.jump-hint').text()).toBe('试听片段里没有这一句')
    vi.advanceTimersByTime(600)
    expect(music.seekTo).not.toHaveBeenCalled()
    expect(list.element.scrollTop).toBe(2 * LINE)
  })

  it('点击和上下键直接跳转', async () => {
    await wrapper.findAll('.lyric-line')[4].trigger('click')
    expect(music.seekTo).toHaveBeenLastCalledWith(40)
    await list.trigger('keydown', { key: 'ArrowDown' })
    expect(music.seekTo).toHaveBeenLastCalledWith(30)
  })
})

import { flushPromises, mount } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import TrackVideo from '../../src/components/TrackVideo.vue'
import { useMusicStore } from '../../src/stores/music.js'

let audio

class FakeAudio extends EventTarget {
  paused = true
  ended = false
  currentTime = 0
  duration = NaN
  constructor() {
    super()
    audio = this
  }
  load() {}
  removeAttribute() {}
  async play() {
    this.paused = false
    this.dispatchEvent(new Event('play'))
  }
  pause() {
    this.paused = true
    this.dispatchEvent(new Event('pause'))
  }
}

const TRACK = {
  id: '1',
  title: '答案',
  artist: '歌手',
  cover_url: '',
  audio_url: 'https://m.example/1.mp3',
  lyric_url: 'https://m.example/1.lrc',
  video_id: 'BV1V9dABuEQ4'
}

function stubNetwork(lyrics) {
  vi.stubGlobal(
    'fetch',
    vi.fn(async (url) =>
      String(url).includes('/api/music')
        ? new Response(JSON.stringify({ tracks: [TRACK] }), {
            headers: { 'content-type': 'application/json' }
          })
        : new Response(lyrics)
    )
  )
}

function setDuration(seconds) {
  audio.duration = seconds
  audio.dispatchEvent(new Event('loadedmetadata'))
}

beforeEach(() => {
  vi.stubGlobal('Audio', FakeAudio)
  setActivePinia(createPinia())
})

afterEach(() => {
  vi.unstubAllGlobals()
  localStorage.clear()
  document.body.innerHTML = ''
})

describe('试听片段', () => {
  it('歌词远比音频长时标记为试听', async () => {
    stubNetwork('[00:10.00]第一句\n[02:57.00]最后一句')
    const music = useMusicStore()
    await music.initialize()
    await flushPromises()
    expect(music.isPreview(music.currentTrack)).toBe(false)
    setDuration(30)
    expect(music.isPreview(music.currentTrack)).toBe(true)
  })

  it('时长先于歌词到达时也能判断；完整歌曲不标记', async () => {
    stubNetwork('[00:10.00]第一句\n[02:57.00]最后一句')
    const music = useMusicStore()
    await music.initialize()
    setDuration(30)
    await flushPromises()
    expect(music.isPreview(music.currentTrack)).toBe(true)

    setActivePinia(createPinia())
    const full = useMusicStore()
    await full.initialize()
    await flushPromises()
    setDuration(181)
    expect(full.isPreview(full.currentTrack)).toBe(false)
  })

  it('没有歌词时用接口给出的完整时长判断', async () => {
    stubNetwork('')
    const music = useMusicStore()
    await music.initialize()
    await flushPromises()
    music.tracks[0].duration = 180
    setDuration(30)
    expect(music.isPreview(music.currentTrack)).toBe(true)
  })
})

describe('播放失败', () => {
  it('播放地址过期时从断开处继续，同一处再失败才换歌', async () => {
    stubNetwork('')
    const music = useMusicStore()
    await music.initialize()
    await flushPromises()
    await music.togglePlay()
    const load = vi.spyOn(audio, 'load')
    setDuration(200)
    const listenTo = (seconds) => {
      audio.currentTime = seconds
      audio.dispatchEvent(new Event('timeupdate'))
    }
    listenTo(90)
    audio.dispatchEvent(new Event('error'))
    await flushPromises()
    expect(load).toHaveBeenCalledTimes(1)
    expect(music.isTrackAvailable(music.currentTrack)).toBe(true)
    setDuration(200)
    expect(audio.currentTime).toBe(90)

    audio.dispatchEvent(new Event('error'))
    await flushPromises()
    expect(load).toHaveBeenCalledTimes(1)
    expect(music.failedTrackIds.has('1')).toBe(true)
  })
})

describe('完整版视频', () => {
  it('打开时停下音乐，Esc 关闭，不记成访客主动暂停', async () => {
    stubNetwork('')
    const music = useMusicStore()
    await music.initialize()
    await flushPromises()
    await music.togglePlay()
    expect(music.isPlaying).toBe(true)

    music.openVideo(music.currentTrack)
    expect(music.isPlaying).toBe(false)
    expect(JSON.parse(localStorage.getItem('wapl:music')).paused).toBe(false)

    const wrapper = mount(TrackVideo)
    await flushPromises()
    const frame = document.querySelector('iframe')
    expect(frame.src).toContain('https://player.bilibili.com/player.html?bvid=BV1V9dABuEQ4')
    document.dispatchEvent(new KeyboardEvent('keydown', { key: 'Escape' }))
    expect(music.videoTrack).toBe(null)
    wrapper.unmount()
  })

  it('没有配置视频的歌曲不会打开弹窗', () => {
    const music = useMusicStore()
    music.openVideo({ ...TRACK, video_id: '' })
    expect(music.videoTrack).toBe(null)
  })
})

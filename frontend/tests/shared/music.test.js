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

function stubNetwork(lyrics, tracks = [TRACK]) {
  vi.stubGlobal(
    'fetch',
    vi.fn(async (url) =>
      String(url).includes('/api/music')
        ? new Response(JSON.stringify({ tracks }), {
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
  // 旧 store 还监听着 window，清空后不会影响后面的用例。
  useMusicStore().reset()
  vi.restoreAllMocks()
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

describe('记住上次的歌和位置', () => {
  const TRACKS = ['1', '2', '3'].map((id) => ({
    ...TRACK,
    id,
    audio_url: `https://m.example/${id}.mp3`
  }))
  const LYRICS = '[00:10.00]第一句\n[01:20.00]第二句\n[02:57.00]最后一句'

  function remember(last, others = {}) {
    localStorage.setItem('wapl:music', JSON.stringify({ ...others, last }))
  }

  function saved() {
    return JSON.parse(localStorage.getItem('wapl:music'))?.last
  }

  function listenTo(seconds) {
    audio.currentTime = seconds
    audio.dispatchEvent(new Event('timeupdate'))
  }

  async function open() {
    stubNetwork(LYRICS, TRACKS)
    const music = useMusicStore()
    await music.initialize()
    await flushPromises()
    return music
  }

  it('选中上次的歌，时长晚到时再跳到位置，保持暂停', async () => {
    remember({ id: '2', position: 90 })
    const music = await open()
    expect(music.currentTrackId).toBe('2')
    expect(music.currentTime).toBe(0)

    // 时长没到之前关闭页面，记录不能变成 0。
    window.dispatchEvent(new Event('pagehide'))
    expect(saved()).toEqual({ id: '2', position: 90 })

    setDuration(200)
    expect(audio.currentTime).toBe(90)
    expect(music.currentTime).toBe(90)
    expect(music.lyricTexts[music.currentLyricIndex]).toBe('第二句')
    expect(audio.paused).toBe(true)
    expect(music.isPlaying).toBe(false)
  })

  it('开启自动播放时从上次的位置播放', async () => {
    remember({ id: '2', position: 90 }, { autoplay: true })
    const music = await open()
    setDuration(200)
    expect(music.isPlaying).toBe(true)
    expect(audio.currentTime).toBe(90)
  })

  it('播放中隔 5 秒记一次，暂停和关闭页面时也记', async () => {
    const now = vi.spyOn(Date, 'now').mockReturnValue(100000)
    const music = await open()
    await music.togglePlay()
    setDuration(200)
    listenTo(1)
    expect(saved()).toEqual({ id: '1', position: 1 })
    now.mockReturnValue(104000)
    listenTo(5)
    expect(saved().position).toBe(1)
    now.mockReturnValue(105000)
    listenTo(6)
    expect(saved().position).toBe(6)

    listenTo(7)
    window.dispatchEvent(new Event('pagehide'))
    expect(saved().position).toBe(7)
    listenTo(8)
    await music.togglePlay()
    expect(saved().position).toBe(8)
    expect(JSON.parse(localStorage.getItem('wapl:music')).paused).toBe(true)
  })

  it('快播完时记为 0，播完后记住下一首', async () => {
    const music = await open()
    await music.togglePlay()
    setDuration(200)
    listenTo(190)
    expect(saved()).toEqual({ id: '1', position: 190 })
    listenTo(191)
    window.dispatchEvent(new Event('pagehide'))
    expect(saved()).toEqual({ id: '1', position: 0 })

    audio.dispatchEvent(new Event('ended'))
    await flushPromises()
    expect(music.currentTrackId).toBe('2')
    setDuration(180)
    listenTo(1)
    expect(saved()).toEqual({ id: '2', position: 1 })
  })

  it('歌单里没有上次的歌或记录损坏时，从第一首开头准备', async () => {
    const broken = [
      { id: '9', position: 90 },
      { id: '1', position: '90' },
      { id: '1', position: -5 },
      { id: '1', position: 9999 },
      { id: { a: 1 }, position: null },
      'x',
      null
    ]
    for (const last of broken) {
      remember(last)
      setActivePinia(createPinia())
      const music = await open()
      setDuration(200)
      expect(music.currentTrackId).toBe('1')
      expect(audio.currentTime).toBe(0)
    }
    localStorage.setItem('wapl:music', '{坏的')
    setActivePinia(createPinia())
    expect((await open()).currentTrackId).toBe('1')
  })

  it('重置、换歌和加载失败不会用 0 覆盖记录', async () => {
    remember({ id: '2', position: 90 })
    const music = await open()
    setDuration(200)
    await music.togglePlay()
    listenTo(100)
    listenTo(103)
    music.reset()
    expect(saved()).toEqual({ id: '2', position: 103 })

    await music.initialize()
    audio.dispatchEvent(new Event('error'))
    await flushPromises()
    expect(music.currentTrackId).toBe('3')
    setDuration(200)
    window.dispatchEvent(new Event('pagehide'))
    music.reset()
    expect(saved()).toEqual({ id: '2', position: 103 })
  })

  it('时长到达前断网，重试后仍跳到上次的位置', async () => {
    remember({ id: '2', position: 90 })
    const music = await open()
    const onLine = vi.spyOn(navigator, 'onLine', 'get').mockReturnValue(false)
    audio.dispatchEvent(new Event('error'))
    expect(music.networkError).toBe(true)
    onLine.mockReturnValue(true)
    window.dispatchEvent(new Event('online'))
    await flushPromises()
    setDuration(200)
    expect(music.currentTrackId).toBe('2')
    expect(audio.currentTime).toBe(90)
    expect(audio.paused).toBe(true)
  })

  it('随机播放时上次的歌排第一，其余歌曲都在', async () => {
    remember({ id: '3', position: 90 }, { shuffle: true })
    const music = await open()
    expect(music.currentTrackId).toBe('3')
    expect(music.queue[0]).toBe('3')
    expect([...music.queue].sort()).toEqual(['1', '2', '3'])
  })

  it('localStorage 抛错时照常播放', async () => {
    const blocked = () => {
      throw new Error('blocked')
    }
    vi.stubGlobal('localStorage', { getItem: blocked, setItem: blocked, clear() {} })
    const music = await open()
    await music.togglePlay()
    setDuration(200)
    listenTo(30)
    window.dispatchEvent(new Event('pagehide'))
    expect(music.isPlaying).toBe(true)
    expect(music.currentTime).toBe(30)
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

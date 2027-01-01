import { computed, reactive, ref } from 'vue'
import { defineStore } from 'pinia'
import { errorMessage } from '../api/http.js'
import { getMusicPlaylist } from '../api/music.js'
import { findLyricIndex, parseLrc } from '../utils/lrc.js'

const PREFERENCES_KEY = 'wapl:music'
const MAX_CONSECUTIVE_FAILURES = 3
const FAILURE_TTL = 10 * 60 * 1000
// 完整时长（或歌词）比音频长出这么多秒，说明上游只给了试听片段。
const PREVIEW_GAP = 20
// 播放中每隔这么久记一次位置（毫秒）。
const SAVE_INTERVAL = 5000
// 剩下不到这么多秒就算听完，下次从头开始。
const NEAR_END = 10
const NETWORK_ERROR = '网络异常，点击重试'
const INTERACTIVE =
  'a, button, input, textarea, select, label, summary, [contenteditable]'

// 隐私模式下 localStorage 会抛错，读不到偏好时按默认值处理。
function readPreferences() {
  try {
    return JSON.parse(window.localStorage.getItem(PREFERENCES_KEY)) || {}
  } catch {
    return {}
  }
}

function savePreferences(changes) {
  try {
    window.localStorage.setItem(
      PREFERENCES_KEY,
      JSON.stringify({ ...readPreferences(), ...changes })
    )
  } catch {
    // 存不下时本次访问内仍然有效。
  }
}

// 上次听的歌和位置；存储内容可能被改坏，位置不正常就从头开始。
function readLastPlayed() {
  const { last } = readPreferences()
  const position = Number.isFinite(last?.position) ? last.position : 0
  return { id: last?.id, position: Math.max(0, position) }
}

function isOffline() {
  return typeof navigator !== 'undefined' && navigator.onLine === false
}

function shuffleArray(items) {
  const result = [...items]
  for (let index = result.length - 1; index > 0; index -= 1) {
    const random = Math.floor(Math.random() * (index + 1))
    ;[result[index], result[random]] = [result[random], result[index]]
  }
  return result
}

export const useMusicStore = defineStore('music', () => {
  const tracks = ref([])
  const queue = ref([])
  const currentTrackId = ref(null)
  const isPlaying = ref(false)
  const isLoading = ref(false)
  const initialized = ref(false)
  const error = ref('')
  // 断网或连续失败后停在当前歌曲，等访客重试或网络恢复。
  const networkError = ref(false)
  const shuffleEnabled = ref(readPreferences().shuffle === true)
  // 自动播放由访客自己开启，默认关闭；上次主动暂停过也不再自动开始。
  const autoplayEnabled = ref(readPreferences().autoplay === true)
  const autoplayBlocked = ref(false)
  const currentTime = ref(0)
  const duration = ref(0)
  const lyricLines = ref([])
  const currentLyricIndex = ref(-1)
  const lyricState = ref('idle')
  const lyricError = ref('')
  const failedTrackIds = reactive(new Set())
  const previewTrackIds = reactive(new Set())
  // 正在弹窗里看的视频所属的歌曲。
  const videoTrack = ref(null)

  const audio = typeof Audio !== 'undefined' ? new Audio() : null
  const failureTimers = new Map()
  let interactionListenerAttached = false
  let lyricRequestId = 0
  let playlistRequestId = 0
  // 每次换歌加一，迟到的失败信号据此识别，不会算到下一首头上。
  let loadId = 0
  let loadFailed = false
  let consecutiveFailures = 0
  // 访客是否希望正在播放；加载失败换歌时沿用，暂停状态不会突然出声。
  let playRequested = false
  let pendingSeek = 0
  // 上次因播放地址失效而续播的位置，同一处再失败就不再重试。
  let resumedAt = -1
  // 这次加载后真正播放或拖动过才记位置，换歌、重置造成的 0 不会覆盖旧记录。
  let positionKnown = false
  let savedAt = 0
  let stopped = false

  const currentTrack = computed(
    () => tracks.value.find((track) => track.id === currentTrackId.value) || null
  )
  const playableTracks = computed(() =>
    tracks.value.filter(
      (track) => Boolean(track.audio_url) && !failedTrackIds.has(track.id)
    )
  )
  const progress = computed(() => {
    if (!duration.value) return 0
    return Math.min(100, Math.max(0, (currentTime.value / duration.value) * 100))
  })
  const lyricTexts = computed(() => lyricLines.value.map((line) => line.text))

  function trackById(trackId) {
    return tracks.value.find((track) => track.id === trackId) || null
  }

  function isTrackAvailable(track) {
    return Boolean(track?.audio_url) && !failedTrackIds.has(track?.id)
  }

  function isPreview(track) {
    return Boolean(track) && previewTrackIds.has(track.id)
  }

  // 接口没有给完整时长时，用最后一句歌词的时间代替；时长和歌词先后到达。
  function detectPreview() {
    const fullLength = currentTrack.value?.duration || lyricLines.value.at(-1)?.time
    if (!duration.value || !fullLength) return
    if (fullLength - duration.value > PREVIEW_GAP) {
      previewTrackIds.add(currentTrackId.value)
    }
  }

  function updateLyricIndex() {
    currentLyricIndex.value = findLyricIndex(
      lyricLines.value,
      currentTime.value
    )
  }

  function setPlayRequested(value, { remember = false } = {}) {
    playRequested = value
    if (remember) savePreferences({ paused: !value })
  }

  function savePosition() {
    if (!positionKnown || !currentTrackId.value || !duration.value) return
    savedAt = Date.now()
    const nearEnd = duration.value - currentTime.value < NEAR_END
    savePreferences({
      last: { id: currentTrackId.value, position: nearEnd ? 0 : currentTime.value }
    })
  }

  function forgetFailure(trackId) {
    failedTrackIds.delete(trackId)
    clearTimeout(failureTimers.get(trackId))
    failureTimers.delete(trackId)
  }

  // 外部链接经常只是暂时失效，过一段时间重新允许播放。
  function markFailed(trackId) {
    forgetFailure(trackId)
    failedTrackIds.add(trackId)
    failureTimers.set(
      trackId,
      setTimeout(() => forgetFailure(trackId), FAILURE_TTL)
    )
  }

  function clearFailures() {
    for (const timer of failureTimers.values()) clearTimeout(timer)
    failureTimers.clear()
    failedTrackIds.clear()
    consecutiveFailures = 0
    networkError.value = false
  }

  // 仅在访客开启自动播放又被浏览器拦下时监听：点空白处开始，点链接和按钮不触发。
  function handleFirstInteraction(event) {
    if (!autoplayBlocked.value) return
    if (event.target?.closest?.(INTERACTIVE)) return
    if (window.location.pathname.startsWith('/admin')) return
    disarmAutoplay()
    void attemptPlay()
  }

  function disarmAutoplay() {
    autoplayBlocked.value = false
    removeInteractionListener()
  }

  function addInteractionListener() {
    if (
      !audio ||
      interactionListenerAttached ||
      typeof document === 'undefined'
    ) {
      return
    }
    document.addEventListener('click', handleFirstInteraction)
    interactionListenerAttached = true
  }

  function removeInteractionListener() {
    if (!interactionListenerAttached || typeof document === 'undefined') {
      return
    }
    document.removeEventListener('click', handleFirstInteraction)
    interactionListenerAttached = false
  }

  async function attemptPlay({ autoplay = false } = {}) {
    if (!audio || !currentTrack.value) return
    const attemptedLoad = loadId
    setPlayRequested(true)
    try {
      await audio.play()
    } catch (playError) {
      if (attemptedLoad !== loadId || playError?.name === 'AbortError') return
      if (playError?.name === 'NotAllowedError') {
        setPlayRequested(false)
        isPlaying.value = false
        if (autoplay && autoplayEnabled.value) {
          autoplayBlocked.value = true
          addInteractionListener()
        }
        return
      }
      handlePlaybackFailure(attemptedLoad)
    }
  }

  function handlePlay() {
    isPlaying.value = true
    disarmAutoplay()
    error.value = ''
  }

  function handlePause() {
    isPlaying.value = false
    savePosition()
    // 播完时浏览器也会先触发 pause；其余情况（例如耳机按键）按访客暂停处理。
    if (playRequested && !audio.ended) {
      setPlayRequested(false, { remember: true })
    }
  }

  function handleTimeUpdate() {
    if (!audio) return
    currentTime.value = audio.currentTime || 0
    updateLyricIndex()
    if (audio.paused || !duration.value) return
    // 刚开始播的歌马上记下，之后隔几秒记一次。
    const due = !positionKnown || Date.now() - savedAt >= SAVE_INTERVAL
    positionKnown = true
    if (due) savePosition()
  }

  function handleLoadedMetadata() {
    if (!audio) return
    duration.value = Number.isFinite(audio.duration) ? audio.duration : 0
    if (duration.value) {
      consecutiveFailures = 0
      if (pendingSeek) {
        // 位置超出时长（音源变短或记录有误）时从头开始，免得一播就结束。
        audio.currentTime = pendingSeek < duration.value ? pendingSeek : 0
        currentTime.value = audio.currentTime
        pendingSeek = 0
      }
    }
    detectPreview()
    updateLyricIndex()
  }

  function handleEnded() {
    if (!currentTrack.value) return
    void advance(1, { auto: true })
  }

  function handleAudioError() {
    handlePlaybackFailure(loadId)
  }

  // 同一首歌失败时 error 事件和 play() 的拒绝会先后到达，每次加载只处理一次。
  function handlePlaybackFailure(failedLoad) {
    const track = currentTrack.value
    if (!track || failedLoad !== loadId || loadFailed) return
    loadFailed = true
    if (isOffline()) {
      waitForNetwork()
      return
    }
    // 播放地址有时效，听到一半或暂停很久后会失效：重新取地址，从断开处继续。
    const position = currentTime.value
    if (duration.value && Math.abs(position - resumedAt) > 1) {
      void switchToTrack(track.id, { playAfter: playRequested, startAt: position })
      resumedAt = position
      return
    }
    markFailed(track.id)
    // 会员歌曲没有音源属于正常情况，不算网络问题。
    if (!track.vip) consecutiveFailures += 1
    if (
      consecutiveFailures >= MAX_CONSECUTIVE_FAILURES ||
      !playableTracks.value.length
    ) {
      waitForNetwork()
      return
    }
    void advance(1)
  }

  function waitForNetwork() {
    networkError.value = true
    error.value = NETWORK_ERROR
    isPlaying.value = false
    // 还没跳到的位置要留着，此时 currentTime 仍是 0。
    pendingSeek = pendingSeek || currentTime.value
    disarmAutoplay()
  }

  async function retry({ playAfter = true } = {}) {
    const track = currentTrack.value
    const startAt = pendingSeek
    clearFailures()
    if (!track) {
      await reload()
      return
    }
    await switchToTrack(track.id, { playAfter, startAt })
  }

  function handleOnline() {
    if (networkError.value) {
      void retry({ playAfter: playRequested })
      return
    }
    clearFailures()
    if (initialized.value && !tracks.value.length && error.value) void reload()
  }

  function showNoPlayableError() {
    error.value = '歌单中没有可播放的歌曲'
    currentTrackId.value = null
    isPlaying.value = false
    setPlayRequested(false)
    disarmAutoplay()
    lyricLines.value = []
    currentLyricIndex.value = -1
    lyricState.value = 'idle'
    lyricError.value = ''
  }

  async function loadLyrics(track) {
    const requestId = (lyricRequestId += 1)
    lyricLines.value = []
    currentLyricIndex.value = -1
    lyricError.value = ''
    if (!track.lyric_url) {
      lyricState.value = 'empty'
      return
    }
    lyricState.value = 'loading'
    const controller = new AbortController()
    const timeout = window.setTimeout(() => controller.abort(), 10000)
    try {
      const response = await fetch(track.lyric_url, { signal: controller.signal })
      if (!response.ok) throw new Error(`HTTP ${response.status}`)
      const text = await response.text()
      if (requestId !== lyricRequestId) return
      const lines = parseLrc(text)
      lyricLines.value = lines
      lyricState.value = lines.length ? 'ready' : 'empty'
      detectPreview()
      updateLyricIndex()
    } catch {
      if (requestId !== lyricRequestId) return
      lyricLines.value = []
      currentLyricIndex.value = -1
      lyricState.value = 'error'
      lyricError.value = '歌词加载失败'
    } finally {
      window.clearTimeout(timeout)
    }
  }

  function chooseNextTrackId(direction) {
    const ids = queue.value
    if (!ids.length) return null
    const currentIndex = currentTrackId.value
      ? ids.indexOf(currentTrackId.value)
      : -1
    const isPlayableId = (trackId) => isTrackAvailable(trackById(trackId))
    const buildFreshShuffleRound = () => {
      const fresh = shuffleArray(playableTracks.value.map((track) => track.id))
      if (
        fresh.length > 1 &&
        fresh[0] === currentTrackId.value
      ) {
        ;[fresh[0], fresh[1]] = [fresh[1], fresh[0]]
      }
      return fresh
    }

    if (direction > 0) {
      if (
        shuffleEnabled.value &&
        (currentIndex < 0 || currentIndex >= ids.length - 1)
      ) {
        const fresh = buildFreshShuffleRound()
        if (!fresh.length) return null
        queue.value = fresh
        return fresh[0]
      }

      const candidates = currentIndex < 0 ? [...ids] : ids.slice(currentIndex + 1)
      for (const trackId of candidates) {
        if (isPlayableId(trackId)) return trackId
      }
      if (shuffleEnabled.value) {
        const fresh = buildFreshShuffleRound()
        if (!fresh.length) return null
        queue.value = fresh
        return fresh[0]
      }
      for (const trackId of ids) {
        if (isPlayableId(trackId)) return trackId
      }
      return null
    }

    const candidates = []
    if (currentIndex < 0) {
      for (let index = ids.length - 1; index >= 0; index -= 1) {
        candidates.push(ids[index])
      }
    } else {
      for (let index = currentIndex - 1; index >= 0; index -= 1) {
        candidates.push(ids[index])
      }
    }
    for (const trackId of candidates) {
      if (isPlayableId(trackId)) return trackId
    }
    for (let index = ids.length - 1; index >= 0; index -= 1) {
      if (isPlayableId(ids[index])) return ids[index]
    }
    return null
  }

  async function switchToTrack(
    trackId,
    { playAfter = false, autoplay = false, startAt = 0 } = {}
  ) {
    const track = trackById(trackId)
    if (!isTrackAvailable(track)) return false
    loadId += 1
    loadFailed = false
    resumedAt = -1
    positionKnown = false
    networkError.value = false
    pendingSeek = startAt
    currentTrackId.value = trackId
    currentTime.value = 0
    duration.value = 0
    error.value = ''
    if (!playAfter) isPlaying.value = false
    void loadLyrics(track)
    if (audio) {
      audio.src = track.audio_url
      audio.load()
    }
    if (playAfter) await attemptPlay({ autoplay })
    return true
  }

  async function advance(direction = 1, { auto = false } = {}) {
    const shouldPlay = auto || playRequested
    const nextId = chooseNextTrackId(direction)
    if (!nextId) {
      showNoPlayableError()
      return
    }
    await switchToTrack(nextId, { playAfter: shouldPlay })
  }

  function resetAudioState() {
    lyricRequestId += 1
    loadId += 1
    pendingSeek = 0
    positionKnown = false
    setPlayRequested(false)
    disarmAutoplay()
    isPlaying.value = false
    currentTime.value = 0
    duration.value = 0
    lyricLines.value = []
    currentLyricIndex.value = -1
    lyricState.value = 'idle'
    lyricError.value = ''
    if (audio) {
      audio.pause()
      audio.removeAttribute('src')
      audio.load()
    }
  }

  async function loadPlaylist() {
    if (isLoading.value) return
    const requestId = (playlistRequestId += 1)
    isLoading.value = true
    stopped = false
    error.value = ''
    try {
      const data = await getMusicPlaylist()
      if (requestId !== playlistRequestId) return
      if (!Array.isArray(data?.tracks)) {
        throw new Error('音乐接口返回格式不正确')
      }
      tracks.value = data.tracks
      clearFailures()
      queue.value = []
      currentTrackId.value = null
      resetAudioState()

      if (!tracks.value.length) {
        error.value = '歌单里暂时没有歌曲'
        return
      }
      if (!playableTracks.value.length) {
        error.value = '歌单里暂时没有可播放的歌曲'
        return
      }
      const playableIds = playableTracks.value.map((track) => track.id)
      const last = readLastPlayed()
      const resuming = playableIds.includes(last.id)
      // 随机播放时上次的歌排在最前，其余打乱。
      queue.value = shuffleEnabled.value
        ? [
            ...(resuming ? [last.id] : []),
            ...shuffleArray(playableIds.filter((trackId) => trackId !== last.id))
          ]
        : playableIds
      // 默认只准备好上次的歌（没有就第一首），等访客自己点播放。
      const autoplay =
        autoplayEnabled.value && !stopped && readPreferences().paused !== true
      void switchToTrack(resuming ? last.id : queue.value[0], {
        playAfter: autoplay,
        autoplay,
        startAt: resuming ? last.position : 0
      })
    } catch (loadError) {
      if (requestId !== playlistRequestId) return
      error.value = errorMessage(loadError, '音乐歌单加载失败，请稍后再试')
    } finally {
      if (requestId === playlistRequestId) {
        initialized.value = true
        isLoading.value = false
      }
    }
  }

  async function initialize() {
    if (initialized.value || isLoading.value) return
    await loadPlaylist()
  }

  /** 停止播放并取消待触发的自动播放，歌单和当前歌曲保留。 */
  function stop() {
    stopped = true
    setPlayRequested(false)
    disarmAutoplay()
    isPlaying.value = false
    audio?.pause()
  }

  /** 看视频时先停下音乐，避免两边同时出声。 */
  function openVideo(track) {
    if (!track?.video_id) return
    stop()
    videoTrack.value = track
  }

  function closeVideo() {
    videoTrack.value = null
  }

  /** 清空全部播放状态，登录状态变化时调用；进行中的歌单请求作废。 */
  function reset() {
    // 浏览器的 pause 事件来得晚，那时歌曲已清空，所以先记下位置。
    savePosition()
    stop()
    closeVideo()
    previewTrackIds.clear()
    playlistRequestId += 1
    isLoading.value = false
    tracks.value = []
    queue.value = []
    currentTrackId.value = null
    clearFailures()
    error.value = ''
    resetAudioState()
    initialized.value = false
  }

  async function reload() {
    if (isLoading.value) return
    reset()
    await loadPlaylist()
  }

  async function togglePlay() {
    if (!audio || !currentTrack.value) return
    disarmAutoplay()
    if (networkError.value) {
      setPlayRequested(true, { remember: true })
      await retry()
    } else if (audio.paused) {
      setPlayRequested(true, { remember: true })
      await attemptPlay()
    } else {
      setPlayRequested(false, { remember: true })
      audio.pause()
    }
  }

  function skip(direction) {
    // 手动切歌重新计数；如果全都失败过，再给它们一次机会。
    consecutiveFailures = 0
    if (!playableTracks.value.length) clearFailures()
    return advance(direction)
  }

  function playNext() {
    return skip(1)
  }

  function playPrevious() {
    return skip(-1)
  }

  function setAutoplay(enabled) {
    autoplayEnabled.value = Boolean(enabled)
    savePreferences({ autoplay: autoplayEnabled.value, paused: false })
    if (!autoplayEnabled.value) disarmAutoplay()
  }

  function toggleShuffle() {
    shuffleEnabled.value = !shuffleEnabled.value
    savePreferences({ shuffle: shuffleEnabled.value })
    const playableIds = playableTracks.value.map((track) => track.id)
    if (shuffleEnabled.value) {
      const current = currentTrackId.value
      queue.value =
        current && playableIds.includes(current)
          ? [
              current,
              ...shuffleArray(playableIds.filter((trackId) => trackId !== current))
            ]
          : shuffleArray(playableIds)
    } else {
      queue.value = playableIds
    }
  }

  async function playTrack(trackId) {
    const track = trackById(trackId)
    if (!track?.audio_url) return
    if (currentTrackId.value === trackId) {
      if (networkError.value || audio?.paused) await togglePlay()
      return
    }
    // 点选之前失败过的歌曲等于重试。
    forgetFailure(trackId)
    consecutiveFailures = 0
    if (shuffleEnabled.value) {
      const rest = playableTracks.value
        .map((item) => item.id)
        .filter((id) => id !== trackId)
      queue.value = [trackId, ...shuffleArray(rest)]
    } else {
      queue.value = playableTracks.value.map((item) => item.id)
    }
    disarmAutoplay()
    setPlayRequested(true, { remember: true })
    await switchToTrack(trackId, { playAfter: true })
  }

  function seekTo(seconds) {
    if (!audio || !duration.value) return
    audio.currentTime = Math.min(duration.value, Math.max(0, seconds))
    currentTime.value = audio.currentTime
    positionKnown = true
    updateLyricIndex()
  }

  function seek(percent) {
    seekTo(((Number(percent) || 0) / 100) * duration.value)
  }

  function seekBy(seconds) {
    seekTo(currentTime.value + seconds)
  }

  if (audio) {
    // 只取时长等信息，真正点播放时才下载音频。
    audio.preload = 'metadata'
    audio.addEventListener('play', handlePlay)
    audio.addEventListener('pause', handlePause)
    audio.addEventListener('timeupdate', handleTimeUpdate)
    audio.addEventListener('loadedmetadata', handleLoadedMetadata)
    audio.addEventListener('durationchange', handleLoadedMetadata)
    audio.addEventListener('ended', handleEnded)
    audio.addEventListener('error', handleAudioError)
    window.addEventListener('online', handleOnline)
    window.addEventListener('pagehide', savePosition)
  }

  return {
    tracks,
    queue,
    currentTrackId,
    currentTrack,
    playableTracks,
    isPlaying,
    isLoading,
    initialized,
    error,
    networkError,
    shuffleEnabled,
    autoplayEnabled,
    autoplayBlocked,
    currentTime,
    duration,
    progress,
    lyricLines,
    lyricTexts,
    currentLyricIndex,
    lyricState,
    lyricError,
    failedTrackIds,
    videoTrack,
    initialize,
    reload,
    retry,
    stop,
    reset,
    togglePlay,
    playNext,
    playPrevious,
    toggleShuffle,
    setAutoplay,
    playTrack,
    seek,
    seekTo,
    seekBy,
    isTrackAvailable,
    isPreview,
    openVideo,
    closeVideo
  }
})

import { computed, reactive, ref } from 'vue'
import { defineStore } from 'pinia'
import { getMusicPlaylist } from '../api/music.js'
import { findLyricIndex, parseLrc } from '../utils/lrc.js'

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
  const shuffleEnabled = ref(false)
  const autoplayBlocked = ref(false)
  const currentTime = ref(0)
  const duration = ref(0)
  const lyricLines = ref([])
  const currentLyricIndex = ref(-1)
  const lyricState = ref('idle')
  const lyricError = ref('')
  const failedTrackIds = reactive(new Set())

  const audio = typeof Audio !== 'undefined' ? new Audio() : null
  let interactionListenerAttached = false
  let lyricRequestId = 0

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

  function updateLyricIndex() {
    currentLyricIndex.value = findLyricIndex(
      lyricLines.value,
      currentTime.value
    )
  }

  function handleFirstInteraction() {
    if (!autoplayBlocked.value) return
    removeInteractionListener()
    autoplayBlocked.value = false
    void attemptPlay()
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

  async function attemptPlay() {
    if (!audio || !currentTrack.value) return
    try {
      await audio.play()
    } catch (playError) {
      if (playError?.name === 'AbortError') return
      if (playError?.name === 'NotAllowedError') {
        autoplayBlocked.value = true
        addInteractionListener()
        return
      }
      handlePlaybackFailure()
    }
  }

  function handlePlay() {
    isPlaying.value = true
    autoplayBlocked.value = false
    removeInteractionListener()
    error.value = ''
  }

  function handlePause() {
    isPlaying.value = false
  }

  function handleTimeUpdate() {
    if (!audio) return
    currentTime.value = audio.currentTime || 0
    updateLyricIndex()
  }

  function handleLoadedMetadata() {
    if (!audio) return
    duration.value = Number.isFinite(audio.duration) ? audio.duration : 0
    updateLyricIndex()
  }

  function handleEnded() {
    if (!currentTrack.value) return
    void advance(1, { auto: true })
  }

  function handleAudioError() {
    handlePlaybackFailure()
  }

  function handlePlaybackFailure() {
    const track = currentTrack.value
    if (!track || failedTrackIds.has(track.id)) return
    failedTrackIds.add(track.id)
    if (!playableTracks.value.length) {
      showNoPlayableError()
      return
    }
    void advance(1, { forcePlay: true })
  }

  function showNoPlayableError() {
    error.value = '歌单中没有可播放的歌曲'
    currentTrackId.value = null
    isPlaying.value = false
    autoplayBlocked.value = false
    removeInteractionListener()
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

  async function switchToTrack(trackId, { playAfter = false } = {}) {
    const track = trackById(trackId)
    if (!isTrackAvailable(track)) return false
    currentTrackId.value = trackId
    currentTime.value = 0
    duration.value = 0
    error.value = ''
    void loadLyrics(track)
    if (audio) {
      audio.src = track.audio_url
      audio.load()
    }
    if (playAfter) await attemptPlay()
    return true
  }

  async function advance(direction = 1, { auto = false, forcePlay = null } = {}) {
    const shouldPlay = forcePlay === null ? auto || isPlaying.value : forcePlay
    const nextId = chooseNextTrackId(direction)
    if (!nextId) {
      showNoPlayableError()
      return
    }
    await switchToTrack(nextId, { playAfter: shouldPlay })
  }

  function resetAudioState() {
    lyricRequestId += 1
    autoplayBlocked.value = false
    removeInteractionListener()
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
    isLoading.value = true
    error.value = ''
    try {
      const data = await getMusicPlaylist()
      if (!Array.isArray(data?.tracks)) {
        throw new Error('音乐接口返回格式不正确')
      }
      tracks.value = data.tracks
      failedTrackIds.clear()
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
      queue.value = playableTracks.value.map((track) => track.id)
      await switchToTrack(playableTracks.value[0].id, { playAfter: true })
    } catch (loadError) {
      if (loadError?.status !== 401) {
        error.value = loadError?.message || '音乐歌单加载失败，请稍后再试'
      }
    } finally {
      initialized.value = true
      isLoading.value = false
    }
  }

  async function initialize() {
    if (initialized.value || isLoading.value) return
    await loadPlaylist()
  }

  function stop() {
    tracks.value = []
    queue.value = []
    currentTrackId.value = null
    failedTrackIds.clear()
    error.value = ''
    resetAudioState()
    initialized.value = false
  }

  async function reload() {
    if (isLoading.value) return
    stop()
    await loadPlaylist()
  }

  async function togglePlay() {
    if (!audio || !currentTrack.value) return
    autoplayBlocked.value = false
    removeInteractionListener()
    if (audio.paused) {
      await attemptPlay()
    } else {
      audio.pause()
    }
  }

  function playNext() {
    return advance(1, { forcePlay: isPlaying.value })
  }

  function playPrevious() {
    return advance(-1, { forcePlay: isPlaying.value })
  }

  function toggleShuffle() {
    shuffleEnabled.value = !shuffleEnabled.value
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
    if (!isTrackAvailable(track)) return
    if (currentTrackId.value === trackId) {
      if (audio?.paused) {
        autoplayBlocked.value = false
        removeInteractionListener()
        await attemptPlay()
      }
      return
    }
    if (shuffleEnabled.value) {
      const rest = playableTracks.value
        .map((item) => item.id)
        .filter((id) => id !== trackId)
      queue.value = [trackId, ...shuffleArray(rest)]
    } else {
      queue.value = playableTracks.value.map((item) => item.id)
    }
    autoplayBlocked.value = false
    removeInteractionListener()
    await switchToTrack(trackId, { playAfter: true })
  }

  function seek(percent) {
    if (!audio || !duration.value) return
    const value = Math.min(100, Math.max(0, Number(percent) || 0))
    audio.currentTime = (value / 100) * duration.value
    currentTime.value = audio.currentTime
    updateLyricIndex()
  }

  if (audio) {
    audio.preload = 'auto'
    audio.addEventListener('play', handlePlay)
    audio.addEventListener('pause', handlePause)
    audio.addEventListener('timeupdate', handleTimeUpdate)
    audio.addEventListener('loadedmetadata', handleLoadedMetadata)
    audio.addEventListener('durationchange', handleLoadedMetadata)
    audio.addEventListener('ended', handleEnded)
    audio.addEventListener('error', handleAudioError)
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
    shuffleEnabled,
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
    initialize,
    reload,
    stop,
    togglePlay,
    playNext,
    playPrevious,
    toggleShuffle,
    playTrack,
    seek,
    isTrackAvailable
  }
})

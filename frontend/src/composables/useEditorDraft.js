import { computed, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { onBeforeRouteLeave } from 'vue-router'
import { useAuthStore } from '../stores/auth.js'

const PREFIX = 'wapl:draft:'
const WRITE_DELAY = 800

// 隐私模式或存储已满时 localStorage 会抛错；草稿只是保险，不能影响编辑。
function readStorage(key) {
  try {
    return JSON.parse(window.localStorage.getItem(key))
  } catch {
    return null
  }
}

function writeStorage(key, value) {
  try {
    if (value === null) window.localStorage.removeItem(key)
    else window.localStorage.setItem(key, JSON.stringify(value))
    return true
  } catch {
    return false
  }
}

/**
 * 编辑器的本地草稿与离开保护。
 *
 * - key：返回草稿标识的函数，例如 () => `post:${id ?? 'new'}`。
 * - snapshot：返回可序列化表单内容的函数。
 * - apply：把草稿内容写回表单。
 *
 * 数据加载完成后调用 begin(version)，保存成功后调用 markSaved(version)。
 */
export function useEditorDraft({ key, snapshot, apply }) {
  const authStore = useAuthStore()
  const ownerId = authStore.user?.id ?? 'unknown'
  const baseline = ref(null)
  const baseVersion = ref(null)
  const pendingDraft = ref(null)
  const draftSavedAt = ref(null)
  let timer = null
  let leaving = false

  const current = computed(() => JSON.stringify(snapshot()))
  const isDirty = computed(
    () => baseline.value !== null && current.value !== baseline.value
  )

  // 草稿按账号区分，换账号登录不会看到别人的内容。
  const storageKey = () => `${PREFIX}${ownerId}:${key()}`

  function cancelWrite() {
    if (timer) clearTimeout(timer)
    timer = null
  }

  function flush() {
    cancelWrite()
    if (!isDirty.value) return
    const savedAt = new Date().toISOString()
    const ok = writeStorage(storageKey(), {
      savedAt,
      baseVersion: baseVersion.value,
      data: JSON.parse(current.value)
    })
    if (ok) draftSavedAt.value = savedAt
  }

  function begin(version = null) {
    cancelWrite()
    baseline.value = current.value
    baseVersion.value = version
    draftSavedAt.value = null
    const stored = readStorage(storageKey())
    const differs = stored?.data && JSON.stringify(stored.data) !== current.value
    pendingDraft.value = differs
      ? { ...stored, isStale: stored.baseVersion !== version }
      : null
  }

  /** submitted 传入请求发出时的 snapshot()，保存期间继续输入的内容仍算未保存。 */
  function markSaved(version = null, submitted = snapshot()) {
    cancelWrite()
    writeStorage(storageKey(), null)
    baseline.value = JSON.stringify(submitted)
    baseVersion.value = version
    pendingDraft.value = null
    draftSavedAt.value = null
    if (isDirty.value) flush()
  }

  function restoreDraft() {
    if (!pendingDraft.value) return
    apply(pendingDraft.value.data)
    pendingDraft.value = null
  }

  function discardDraft() {
    writeStorage(storageKey(), null)
    pendingDraft.value = null
  }

  watch(current, () => {
    // 用户还没决定是否恢复旧草稿时，不要用新输入覆盖它。
    if (baseline.value === null || pendingDraft.value) return
    cancelWrite()
    if (isDirty.value) timer = setTimeout(flush, WRITE_DELAY)
    else {
      writeStorage(storageKey(), null)
      draftSavedAt.value = null
    }
  })

  function onBeforeUnload(event) {
    if (!isDirty.value || leaving) return
    if (!pendingDraft.value) flush()
    event.preventDefault()
    event.returnValue = ''
  }

  onMounted(() => window.addEventListener('beforeunload', onBeforeUnload))
  onBeforeUnmount(() => {
    window.removeEventListener('beforeunload', onBeforeUnload)
    cancelWrite()
  })

  onBeforeRouteLeave(() => {
    if (!isDirty.value) return true
    if (!pendingDraft.value) flush()
    // 登录过期时直接放行去登录页，草稿已经留在本地。
    if (!authStore.isAuthenticated) return true
    leaving = window.confirm(
      '有尚未保存的修改。离开后可以在这台设备上恢复草稿，确定离开吗？'
    )
    return leaving
  })

  return {
    isDirty,
    baseVersion,
    pendingDraft,
    draftSavedAt,
    begin,
    markSaved,
    restoreDraft,
    discardDraft
  }
}

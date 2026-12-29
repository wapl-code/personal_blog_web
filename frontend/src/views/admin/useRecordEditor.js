import { computed, onBeforeUnmount, onMounted, reactive, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { errorMessage } from '../../api/http.js'
import { useEditorDraft } from '../../composables/useEditorDraft.js'
import { notify } from './notice.js'

const copy = (value) => JSON.parse(JSON.stringify(value))

/**
 * 文章、项目、动态和站点设置编辑器共用的流程：
 * 读取、本地草稿、保存后留在原页、Ctrl+S，以及别处已更新时的冲突处理。
 *
 * - kind：草稿标识；noun：提示文案中的名称。
 * - routes：{ create, edit } 路由名；站点设置只有一份，不需要传。
 * - blank()：空表单；toForm(record)：把服务器数据转成表单。
 * - toPayload(form, record)：返回 { error } 或 { payload }。
 * - load(id)、save(id, payload)：id 为 null 表示新建。
 * - version：{ field, expected, code }，分别是版本字段、提交字段和冲突错误码。
 * - fields：[{ key, label, format }]，冲突时用来列出不同的字段。
 * - confirmSave(record)：返回 false 时取消保存。
 * - onSaved(record)、onError(exception)：可选回调。
 */
export function useRecordEditor({
  kind,
  noun,
  routes = null,
  blank,
  toForm,
  toPayload,
  load,
  save: persist,
  version,
  fields,
  confirmSave,
  onSaved,
  onError
}) {
  const route = useRoute()
  const router = useRouter()
  const routeId = () => (routes ? (route.params.id ?? null) : null)

  const recordId = ref(routeId())
  const record = ref(null)
  const form = reactive(blank())
  const initializing = ref(true)
  const loadError = ref('')
  const saving = ref(false)
  const formError = ref('')
  const savedAt = ref(null)
  const conflict = ref(null)
  const loadingLatest = ref(false)
  let alive = true
  let requestId = 0

  const isNew = computed(() => Boolean(routes) && recordId.value === null)
  const snapshot = () => copy(form)
  const versionOf = (data) => data?.[version.field] ?? null

  const draft = useEditorDraft({
    key: () => (routes ? `${kind}:${recordId.value ?? 'new'}` : kind),
    snapshot,
    apply: (data) => Object.assign(form, copy(data))
  })

  async function start() {
    requestId += 1
    const current = requestId
    loadError.value = ''
    formError.value = ''
    conflict.value = null
    savedAt.value = null
    record.value = null
    if (isNew.value) {
      Object.assign(form, blank())
      initializing.value = false
      draft.begin(null)
      return
    }
    initializing.value = true
    try {
      const data = await load(recordId.value)
      if (current !== requestId) return
      record.value = data
      Object.assign(form, toForm(data))
      draft.begin(versionOf(data))
    } catch (exception) {
      if (current !== requestId) return
      loadError.value = errorMessage(exception, `${noun}加载失败，请稍后再试`)
    } finally {
      if (current === requestId) initializing.value = false
    }
  }

  async function save({ overwrite = false } = {}) {
    if (saving.value || initializing.value || loadError.value) return
    formError.value = ''
    const { error, payload } = toPayload(form, record.value)
    if (error) {
      formError.value = error
      return
    }
    if (confirmSave && !confirmSave(record.value)) return

    const creating = isNew.value
    const submitted = snapshot()
    // 选择“仍然覆盖”时，以刚看过的最新版本为准；没有看过就不再比较。
    const expected = overwrite ? conflict.value?.version : draft.baseVersion.value
    if (!creating && expected) payload[version.expected] = expected

    saving.value = true
    try {
      const saved = await persist(recordId.value, payload)
      const savedVersion = versionOf(saved)
      conflict.value = null
      if (!alive) {
        // 等待期间已经离开页面，只清理草稿，不再跳转。
        draft.markSaved(savedVersion, submitted)
        onSaved?.(saved)
        notify(`${noun}已保存`)
        return
      }
      if (creating && routes) {
        // 先清掉“新建”的草稿，再切换到编辑地址，之后刷新页面仍是这份内容。
        draft.markSaved(null)
        recordId.value = String(saved.id)
        await router.replace({
          name: routes.edit,
          params: { id: saved.id },
          state: { keepScroll: true }
        })
      }
      record.value = saved
      if (JSON.stringify(form) === JSON.stringify(submitted)) {
        Object.assign(form, toForm(saved))
        draft.markSaved(savedVersion)
      } else {
        draft.markSaved(savedVersion, submitted)
      }
      savedAt.value = new Date().toISOString()
      onSaved?.(saved)
    } catch (exception) {
      if (exception?.code === version.code) {
        conflict.value = { version: null, changes: null }
      } else {
        formError.value = errorMessage(exception, '保存失败，请稍后再试')
        onError?.(exception)
      }
    } finally {
      saving.value = false
    }
  }

  function describeChanges(latestForm) {
    return fields
      .filter(({ key }) => JSON.stringify(form[key]) !== JSON.stringify(latestForm[key]))
      .map(({ key, label, format = String }) => ({
        label,
        value: format(latestForm[key]) || '（空）'
      }))
  }

  /** 读取服务器上的最新版本用于对照，不改动正在编辑的内容。 */
  async function showLatest() {
    if (loadingLatest.value || !conflict.value) return
    loadingLatest.value = true
    formError.value = ''
    try {
      const latest = await load(recordId.value)
      conflict.value = {
        version: versionOf(latest),
        latest,
        changes: describeChanges(toForm(latest))
      }
    } catch (exception) {
      formError.value = errorMessage(exception, '最新版本读取失败，请稍后再试')
    } finally {
      loadingLatest.value = false
    }
  }

  /** 换成最新版本。原来的修改作为草稿保留，可以再恢复。 */
  function useLatest() {
    const latest = conflict.value?.latest
    if (!latest) return
    const mine = snapshot()
    record.value = latest
    Object.assign(form, toForm(latest))
    draft.begin(versionOf(latest))
    draft.pendingDraft.value = {
      data: mine,
      savedAt: new Date().toISOString(),
      isStale: true
    }
    conflict.value = null
  }

  function onKeydown(event) {
    if (!(event.ctrlKey || event.metaKey) || event.altKey || event.shiftKey) return
    if (event.key.toLowerCase() !== 's') return
    event.preventDefault()
    if (event.repeat || document.querySelector('[aria-modal="true"]')) return
    if (draft.isDirty.value) save()
  }

  /** 单行输入框里的回车不提交表单，避免把没写完的内容发出去。 */
  function blockEnterSubmit(event) {
    if (event.target.tagName === 'INPUT') event.preventDefault()
  }

  watch(
    () => route.params.id,
    () => {
      if (!routes || ![routes.create, routes.edit].includes(route.name)) return
      const next = routeId()
      if (next === recordId.value) return
      recordId.value = next
      start()
    }
  )

  onMounted(() => {
    window.addEventListener('keydown', onKeydown)
    start()
  })
  onBeforeUnmount(() => {
    alive = false
    requestId += 1
    window.removeEventListener('keydown', onKeydown)
  })

  // reactive 让模板里可以直接写 editor.saving，不必逐个解构。
  return reactive({
    form,
    record,
    isNew,
    initializing,
    loadError,
    saving,
    formError,
    savedAt,
    conflict,
    loadingLatest,
    isDirty: draft.isDirty,
    pendingDraft: draft.pendingDraft,
    draftSavedAt: draft.draftSavedAt,
    restoreDraft: draft.restoreDraft,
    discardDraft: draft.discardDraft,
    start,
    save,
    showLatest,
    useLatest,
    blockEnterSubmit
  })
}

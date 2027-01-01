<template>
  <Teleport to="body">
    <div class="dialog-scrim" @click.self="emit('close')">
      <section
        ref="panel"
        class="dialog revisions"
        role="dialog"
        aria-modal="true"
        aria-labelledby="revisions-title"
        tabindex="-1"
      >
        <header class="revisions-head">
          <h2 id="revisions-title">历史版本</h2>
          <button type="button" class="icon-btn" aria-label="关闭历史版本" @click="emit('close')">
            <AppIcon name="close" />
          </button>
        </header>

        <LoadError v-if="error" :message="error" :busy="loading" @retry="load" />
        <p v-else-if="loading" class="revisions-note" role="status">正在读取历史版本……</p>
        <p v-else-if="!items.length" class="revisions-note">
          还没有历史版本。修改标题、摘要或正文并保存后，旧的内容会留在这里。
        </p>
        <div v-else class="revisions-body">
          <ul class="revisions-list">
            <li v-for="item in items" :key="item.id">
              <button
                type="button"
                :aria-pressed="item.id === selectedId"
                @click="select(item.id)"
              >
                <strong>{{ formatDateTime(item.saved_at) }}</strong>
                <span class="clamp-1">{{ item.title }}</span>
                <span>{{ item.length }} 字</span>
              </button>
            </li>
          </ul>
          <div class="revisions-preview">
            <p v-if="detailError" class="notice is-error" role="alert">{{ detailError }}</p>
            <p v-else-if="!detail" class="revisions-note" role="status">正在读取……</p>
            <template v-else>
              <h3>{{ detail.title }}</h3>
              <p v-if="detail.summary" class="revisions-summary">{{ detail.summary }}</p>
              <pre>{{ detail.content_md || '（没有正文）' }}</pre>
            </template>
          </div>
        </div>

        <footer v-if="items.length" class="revisions-foot">
          <p>只会放进编辑器，保存后才生效。</p>
          <button
            type="button"
            class="btn btn-primary"
            :disabled="!detail"
            @click="emit('use', detail)"
          >
            用这一版
          </button>
        </footer>
      </section>
    </div>
  </Teleport>
</template>

<script setup>
import { onMounted, ref } from 'vue'
import { errorMessage } from '../../api/http.js'
import { getPostRevision, listPostRevisions } from '../../api/posts.js'
import LoadError from '../../components/LoadError.vue'
import AppIcon from '../../components/ui/AppIcon.vue'
import { useDialogFocus } from '../../composables/useDialogFocus.js'
import { formatDateTime } from '../../utils/date.js'

const props = defineProps({
  postId: { type: [String, Number], required: true }
})
// use 带上选中的版本：{ title, summary, content_md }
const emit = defineEmits(['close', 'use'])

const panel = ref(null)
const items = ref([])
const loading = ref(true)
const error = ref('')
const selectedId = ref(null)
const detail = ref(null)
const detailError = ref('')

async function load() {
  loading.value = true
  error.value = ''
  try {
    items.value = (await listPostRevisions(props.postId)).items
    if (items.value.length) void select(items.value[0].id)
  } catch (exception) {
    error.value = errorMessage(exception, '历史版本读取失败，请稍后再试')
  } finally {
    loading.value = false
  }
}

async function select(id) {
  selectedId.value = id
  detail.value = null
  detailError.value = ''
  try {
    const data = await getPostRevision(props.postId, id)
    // 连续点几个版本时，只显示最后点的那个。
    if (selectedId.value === id) detail.value = data
  } catch (exception) {
    if (selectedId.value === id) {
      detailError.value = errorMessage(exception, '这个版本读取失败，请稍后再试')
    }
  }
}

useDialogFocus(ref(true), panel, { onClose: () => emit('close') })
onMounted(load)
</script>

<style scoped>
.revisions {
  display: flex;
  flex-direction: column;
  gap: var(--sp-4);
  width: min(100%, 960px);
  height: min(720px, 100%);
}
.revisions-head,
.revisions-foot {
  display: flex;
  flex: none;
  align-items: center;
  justify-content: space-between;
  gap: var(--sp-3);
}
.revisions-head h2 {
  font-size: var(--fs-lg);
}
.revisions-note,
.revisions-foot p,
.revisions-summary {
  color: var(--text-2);
  font-size: var(--fs-sm);
}
.revisions-body {
  display: grid;
  flex: 1;
  grid-template-columns: 240px minmax(0, 1fr);
  gap: var(--sp-4);
  min-height: 0;
}
.revisions-list {
  margin: 0;
  padding: 2px;
  overflow-y: auto;
  list-style: none;
}
.revisions-list button {
  display: grid;
  width: 100%;
  padding: var(--sp-2) var(--sp-3);
  border: none;
  border-radius: var(--r-md);
  background: none;
  color: var(--text-3);
  font-size: var(--fs-xs);
  line-height: 1.6;
  text-align: left;
}
.revisions-list strong {
  color: var(--text-1);
  font-size: var(--fs-sm);
  font-weight: var(--fw-medium);
  font-variant-numeric: tabular-nums;
}
.revisions-list button:hover {
  background: var(--surface-1);
}
.revisions-list button[aria-pressed='true'] {
  background: var(--accent-soft);
}
.revisions-preview {
  min-width: 0;
  padding: var(--sp-4);
  overflow-y: auto;
  border: 1px solid var(--line);
  border-radius: var(--r-md);
}
.revisions-preview h3 {
  font-size: var(--fs-md);
}
.revisions-preview pre {
  margin: var(--sp-3) 0 0;
  font-family: var(--font-mono);
  font-size: var(--fs-sm);
  overflow-wrap: anywhere;
  white-space: pre-wrap;
}
@media (max-width: 700px) {
  .revisions-body {
    grid-template-rows: 150px minmax(0, 1fr);
    grid-template-columns: minmax(0, 1fr);
  }
}
</style>

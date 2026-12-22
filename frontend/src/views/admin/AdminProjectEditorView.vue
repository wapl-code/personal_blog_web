<template>
  <div class="project-editor">
    <RouterLink class="back-link" :to="{ name: 'admin-projects' }">
      ← 返回项目列表
    </RouterLink>

    <p v-if="initializing" class="editor-message">正在读取项目……</p>
    <div v-else-if="loadError" class="editor-message editor-message-error">
      <p>{{ loadError }}</p>
      <RouterLink :to="{ name: 'admin-projects' }">返回项目列表</RouterLink>
    </div>

    <form v-else class="editor-form" novalidate @submit.prevent="save">
      <div class="editor-field">
        <label for="project-title">项目名称</label>
        <input
          id="project-title"
          v-model="title"
          type="text"
          maxlength="200"
          placeholder="输入项目名称"
          :disabled="saving"
          @input="onTitleInput"
        />
      </div>

      <div class="editor-row">
        <div class="editor-field">
          <label for="project-slug">项目地址（slug）</label>
          <input
            id="project-slug"
            v-model="slug"
            type="text"
            maxlength="200"
            placeholder="my-project"
            :disabled="saving"
            @input="slugTouched = true"
          />
          <p class="editor-hint">只支持文字、数字、连字符和下划线。</p>
        </div>
        <div class="editor-field">
          <label for="project-status">状态</label>
          <select id="project-status" v-model="status" :disabled="saving">
            <option value="draft">草稿</option>
            <option value="published">已发布</option>
          </select>
        </div>
      </div>

      <div class="editor-field">
        <label for="project-summary">摘要</label>
        <textarea
          id="project-summary"
          v-model="summary"
          rows="2"
          maxlength="500"
          placeholder="用几句话介绍这个项目"
          :disabled="saving"
        ></textarea>
      </div>

      <div class="editor-row editor-row-even">
        <div class="editor-field">
          <label for="project-cover">封面地址（可选）</label>
          <div class="cover-input-row">
            <input
              id="project-cover"
              v-model="coverUrl"
              type="text"
              maxlength="500"
              placeholder="/earth.jpg 或 https://..."
              :disabled="saving"
            />
            <button
              type="button"
              class="picker-button"
              :disabled="saving"
              @click="coverPickerOpen = true"
            >
              从图库选择
            </button>
          </div>
          <div v-if="coverUrl && !coverPreviewFailed" class="cover-preview">
            <img :src="coverUrl" alt="" @error="coverPreviewFailed = true" />
            <button
              type="button"
              class="cover-preview-clear"
              @click="coverUrl = ''"
            >
              清除封面
            </button>
          </div>
          <p v-else-if="coverUrl" class="cover-preview-error">
            封面无法预览，请检查地址。
          </p>
        </div>
        <div class="editor-field">
          <label for="project-sort">排序（数字越小越靠前）</label>
          <input
            id="project-sort"
            v-model.number="sortOrder"
            type="number"
            min="0"
            max="9999"
            step="1"
            :disabled="saving"
          />
        </div>
      </div>

      <div class="editor-row editor-row-even">
        <div class="editor-field">
          <label for="project-demo">在线访问地址（可选）</label>
          <input
            id="project-demo"
            v-model="demoUrl"
            type="text"
            maxlength="500"
            placeholder="https://..."
            :disabled="saving"
          />
        </div>
        <div class="editor-field">
          <label for="project-repo">代码仓库地址（可选）</label>
          <input
            id="project-repo"
            v-model="repoUrl"
            type="text"
            maxlength="500"
            placeholder="https://github.com/..."
            :disabled="saving"
          />
        </div>
      </div>

      <div class="editor-content-grid">
        <div class="editor-pane">
          <div class="pane-heading">
            <label for="project-description">项目说明（Markdown）</label>
            <button
              type="button"
              class="picker-button"
              :disabled="saving"
              title="选择图片并插入到当前光标位置"
              @click="openContentPicker"
            >
              插入图片
            </button>
          </div>
          <textarea
            ref="descriptionInput"
            id="project-description"
            v-model="descriptionMd"
            class="content-input"
            spellcheck="false"
            placeholder="在这里写项目说明，支持 Markdown。"
            :disabled="saving"
            @focus="contentCursorKnown = true"
          ></textarea>
        </div>
        <div class="preview-pane">
          <span class="preview-label">预览</span>
          <div
            v-if="descriptionMd.trim()"
            class="markdown-body"
            v-html="previewHtml"
          ></div>
          <p v-else class="preview-empty">在左侧输入 Markdown，这里会实时预览。</p>
        </div>
      </div>

      <p v-if="formError" class="editor-message editor-message-error" role="alert">
        {{ formError }}
      </p>

      <div class="editor-actions">
        <RouterLink class="secondary-button" :to="{ name: 'admin-projects' }">
          取消
        </RouterLink>
        <button class="primary-button" type="submit" :disabled="saving">
          {{ saving ? '保存中……' : '保存项目' }}
        </button>
      </div>
    </form>

    <MediaPicker
      :open="coverPickerOpen"
      title="选择项目封面"
      :selected-url="coverUrl"
      @update:open="coverPickerOpen = $event"
      @select="handleCoverSelected"
    />
    <MediaPicker
      :open="contentPickerOpen"
      title="插入项目说明图片"
      @update:open="contentPickerOpen = $event"
      @select="handleContentSelected"
    />
  </div>
</template>

<script setup>
import { computed, nextTick, onMounted, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import {
  createProject,
  getAdminProject,
  updateProject
} from '../../api/projects.js'
import MediaPicker from '../../components/MediaPicker.vue'
import { renderMarkdown } from '../../utils/markdown.js'
import { slugifyText } from '../../utils/slug.js'

const route = useRoute()
const router = useRouter()
const isEditing = computed(() => route.params.id !== undefined)

const title = ref('')
const slug = ref('')
const summary = ref('')
const coverUrl = ref('')
const coverPickerOpen = ref(false)
const coverPreviewFailed = ref(false)
const demoUrl = ref('')
const repoUrl = ref('')
const sortOrder = ref(0)
const descriptionMd = ref('')
const descriptionInput = ref(null)
const contentPickerOpen = ref(false)
const contentCursorKnown = ref(false)
let contentInsertStart = 0
let contentInsertEnd = 0
const status = ref('draft')
const slugTouched = ref(false)
const initializing = ref(Boolean(route.params.id))
const saving = ref(false)
const loadError = ref('')
const formError = ref('')

const slugPattern = /^[\p{L}\p{N}_-]+$/u
const previewHtml = computed(() => renderMarkdown(descriptionMd.value))

watch(coverUrl, () => {
  coverPreviewFailed.value = false
})

function handleCoverSelected(media) {
  coverUrl.value = media.url
  coverPickerOpen.value = false
}

function openContentPicker() {
  const input = descriptionInput.value
  const length = descriptionMd.value.length
  if (input && contentCursorKnown.value) {
    contentInsertStart = Math.min(input.selectionStart ?? length, length)
    contentInsertEnd = Math.min(
      input.selectionEnd ?? contentInsertStart,
      length
    )
  } else {
    contentInsertStart = length
    contentInsertEnd = length
  }
  contentPickerOpen.value = true
}

function handleContentSelected(media) {
  const baseName = (media.original_name || '图片').replace(/\.[^.]+$/, '')
  const alt = baseName.replace(/[\[\]\\]/g, '').trim() || '图片'
  const snippet = `![${alt}](${media.url})`
  const length = descriptionMd.value.length
  const start = Math.min(contentInsertStart, length)
  const end = Math.min(Math.max(contentInsertEnd, start), length)
  descriptionMd.value = `${descriptionMd.value.slice(0, start)}${snippet}${descriptionMd.value.slice(end)}`
  contentPickerOpen.value = false
  nextTick(() => {
    const input = descriptionInput.value
    if (!input) return
    const position = start + snippet.length
    input.focus()
    input.setSelectionRange(position, position)
  })
}

function onTitleInput(event) {
  if (slugTouched.value) return
  slug.value = slugifyText(event.target.value)
}

async function loadProject() {
  if (!isEditing.value) return
  initializing.value = true
  loadError.value = ''
  try {
    const project = await getAdminProject(route.params.id)
    title.value = project.title
    slug.value = project.slug
    summary.value = project.summary
    coverUrl.value = project.cover_url || ''
    demoUrl.value = project.demo_url || ''
    repoUrl.value = project.repo_url || ''
    sortOrder.value = project.sort_order
    descriptionMd.value = project.description_md
    status.value = project.status
    slugTouched.value = true
  } catch (exception) {
    if (exception?.status !== 401) {
      loadError.value = exception?.message || '项目加载失败，请稍后再试'
    }
  } finally {
    initializing.value = false
  }
}

async function save() {
  if (saving.value) return
  formError.value = ''
  if (!title.value.trim()) {
    formError.value = '请输入项目名称。'
    return
  }
  const normalizedSlug = slug.value.trim().toLowerCase()
  if (!normalizedSlug) {
    formError.value = '请输入项目地址。'
    return
  }
  if (!slugPattern.test(normalizedSlug)) {
    formError.value = '项目地址只能包含文字、数字、连字符和下划线。'
    return
  }
  const order = Number(sortOrder.value)
  if (!Number.isInteger(order) || order < 0 || order > 9999) {
    formError.value = '排序需要是 0 到 9999 的整数。'
    return
  }

  const payload = {
    title: title.value.trim(),
    slug: normalizedSlug,
    summary: summary.value.trim(),
    description_md: descriptionMd.value,
    cover_url: coverUrl.value.trim() || null,
    demo_url: demoUrl.value.trim() || null,
    repo_url: repoUrl.value.trim() || null,
    status: status.value,
    sort_order: order
  }

  saving.value = true
  try {
    if (isEditing.value) {
      await updateProject(route.params.id, payload)
    } else {
      await createProject(payload)
    }
    await router.replace({ name: 'admin-projects' })
  } catch (exception) {
    if (exception?.status !== 401) {
      formError.value = exception?.message || '保存失败，请稍后再试'
    }
  } finally {
    saving.value = false
  }
}

onMounted(loadProject)
</script>

<style scoped>
.project-editor {
  display: flex;
  flex-direction: column;
  gap: 16px;
}
.back-link {
  color: #6b86a6;
  font-size: 13px;
  text-decoration: none;
}
.back-link:hover {
  color: #2563eb;
  text-decoration: underline;
}
.editor-message {
  margin: 0;
  padding: 20px 22px;
  border: 1px solid #dbe5f1;
  border-radius: 16px;
  background: #fff;
  color: #53677e;
  font-size: 14px;
  line-height: 1.8;
}
.editor-message-error {
  border-color: #fecaca;
  background: #fff1f2;
  color: #b91c1c;
}
.editor-message p {
  margin: 0 0 10px;
}
.editor-message a {
  color: inherit;
}
.editor-form {
  display: flex;
  flex-direction: column;
  gap: 18px;
  padding: 28px;
  border: 1px solid #dbe5f1;
  border-radius: 18px;
  background: #fff;
  box-shadow: 0 10px 30px rgba(30, 58, 95, 0.07);
}
.editor-row {
  display: grid;
  grid-template-columns: 1.5fr 0.5fr;
  gap: 16px;
}
.editor-row-even {
  grid-template-columns: 1fr 1fr;
}
.editor-field label,
.editor-pane label {
  display: block;
  margin-bottom: 7px;
  color: #53677e;
  font-size: 12px;
  letter-spacing: 1px;
}
.editor-field input,
.editor-field select,
.editor-field textarea {
  width: 100%;
  box-sizing: border-box;
  padding: 10px 12px;
  border: 1px solid #cbd9e9;
  border-radius: 9px;
  outline: none;
  background: #fff;
  color: #172b46;
  font: inherit;
  font-size: 14px;
}
.editor-field textarea {
  resize: vertical;
  line-height: 1.7;
}
.editor-field input:focus,
.editor-field select:focus,
.editor-field textarea:focus,
.content-input:focus {
  border-color: #60a5fa;
  box-shadow: 0 0 0 3px rgba(96, 165, 250, 0.16);
}
.editor-hint {
  margin: 6px 0 0;
  color: #8aa0ba;
  font-size: 11px;
  line-height: 1.6;
}
.pane-heading {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 10px;
  margin-bottom: 7px;
}
.pane-heading label {
  margin-bottom: 0;
}
.cover-input-row {
  display: flex;
  align-items: stretch;
  gap: 8px;
}
.cover-input-row input {
  flex: 1;
  min-width: 0;
  width: auto;
}
.picker-button {
  flex: none;
  padding: 0 12px;
  border: 1px solid #bfd4ea;
  border-radius: 9px;
  background: #f4f9ff;
  color: #1d4ed8;
  font: inherit;
  font-size: 12px;
  white-space: nowrap;
  cursor: pointer;
}
.picker-button:hover:not(:disabled) {
  background: #e8f3ff;
}
.picker-button:disabled {
  opacity: 0.55;
  cursor: not-allowed;
}
.cover-preview {
  position: relative;
  width: 100%;
  max-width: 260px;
  aspect-ratio: 16 / 9;
  margin-top: 10px;
  overflow: hidden;
  border: 1px solid #e4ecf6;
  border-radius: 10px;
  background: #eef3fa;
}
.cover-preview img {
  display: block;
  width: 100%;
  height: 100%;
  object-fit: cover;
}
.cover-preview-clear {
  position: absolute;
  top: 7px;
  right: 7px;
  padding: 4px 8px;
  border: 1px solid rgba(255, 255, 255, 0.5);
  border-radius: 7px;
  background: rgba(4, 16, 36, 0.58);
  color: #fff;
  font: inherit;
  font-size: 11px;
  cursor: pointer;
  -webkit-backdrop-filter: blur(4px);
  backdrop-filter: blur(4px);
}
.cover-preview-error {
  margin: 8px 0 0;
  color: #b91c1c;
  font-size: 11px;
  line-height: 1.6;
}
.editor-content-grid {
  display: grid;
  grid-template-columns: minmax(0, 1.05fr) minmax(0, 0.95fr);
  gap: 16px;
}
.editor-pane,
.preview-pane {
  min-width: 0;
}
.content-input {
  width: 100%;
  box-sizing: border-box;
  min-height: 460px;
  padding: 14px;
  border: 1px solid #cbd9e9;
  border-radius: 10px;
  outline: none;
  background: #fbfdff;
  color: #172b46;
  font-family: var(--font-mono);
  font-size: 13px;
  line-height: 1.75;
  resize: vertical;
}
.preview-pane {
  min-height: 460px;
  padding: 14px 18px;
  overflow-y: auto;
  border: 1px solid #e4ecf6;
  border-radius: 10px;
  background: #f8fafc;
}
.preview-label {
  display: block;
  margin-bottom: 10px;
  color: #7a91b2;
  font-size: 11px;
  letter-spacing: 2px;
}
.preview-empty {
  margin: 0;
  color: #8aa0ba;
  font-size: 13px;
  line-height: 1.8;
}
.preview-pane .markdown-body {
  font-size: 14px;
}
.editor-actions {
  display: flex;
  justify-content: flex-end;
  gap: 10px;
}
.primary-button,
.secondary-button {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  padding: 9px 16px;
  border: 1px solid transparent;
  border-radius: 9px;
  font: inherit;
  font-size: 13px;
  text-decoration: none;
  cursor: pointer;
}
.primary-button {
  background: #2563eb;
  color: #fff;
  box-shadow: 0 8px 20px rgba(37, 99, 235, 0.22);
}
.primary-button:hover:not(:disabled) {
  background: #1d4ed8;
}
.primary-button:disabled {
  opacity: 0.55;
  cursor: wait;
}
.secondary-button {
  border-color: #cbd9e9;
  background: #fff;
  color: #1e3450;
}
.secondary-button:hover {
  background: #f4f8fd;
}
@media (max-width: 900px) {
  .editor-form {
    padding: 20px;
  }
  .editor-row,
  .editor-content-grid {
    grid-template-columns: 1fr;
  }
  .preview-pane {
    min-height: 240px;
  }
}
</style>

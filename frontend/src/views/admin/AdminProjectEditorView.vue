<template>
  <div class="admin-page editor-page">
    <div v-if="initializing || loadError">
      <div class="editor-bar">
        <div class="editor-bar-row">
          <RouterLink class="text-link is-back" :to="{ name: 'admin-projects' }">
            <AppIcon name="arrow-left" :size="16" />
            返回项目列表
          </RouterLink>
        </div>
      </div>
      <LoadError v-if="loadError" :message="loadError" @retry="loadProject" />
      <div v-else class="editor-layout" role="status">
        <span class="visually-hidden">正在读取项目……</span>
        <div class="editor-main">
          <span class="skeleton sk-title"></span>
          <span class="skeleton sk-body"></span>
        </div>
        <div class="editor-side">
          <span v-for="n in 4" :key="n" class="skeleton sk-field"></span>
        </div>
      </div>
    </div>

    <form v-else novalidate @submit.prevent="save">
      <div class="editor-bar">
        <div class="editor-bar-row">
          <RouterLink class="text-link is-back" :to="{ name: 'admin-projects' }">
            <AppIcon name="arrow-left" :size="16" />
            返回项目列表
          </RouterLink>
          <button class="btn btn-primary" type="submit" :disabled="saving">
            {{ saving ? '保存中……' : '保存项目' }}
          </button>
        </div>
        <p v-if="formError" class="notice is-error" role="alert">{{ formError }}</p>
      </div>

      <div class="editor-layout">
        <div class="editor-main">
          <div>
            <label class="visually-hidden" for="project-title">项目名称</label>
            <input
              id="project-title"
              v-model="title"
              class="editor-title"
              type="text"
              maxlength="200"
              placeholder="输入项目名称"
              :disabled="saving"
              @input="onTitleInput"
            />
          </div>

          <div class="field">
            <label class="field-label" for="project-summary">摘要</label>
            <textarea
              id="project-summary"
              v-model="summary"
              class="input editor-summary"
              rows="2"
              maxlength="500"
              placeholder="用几句话介绍这个项目"
              :disabled="saving"
            ></textarea>
          </div>

          <div class="split">
            <div class="split-pane">
              <div class="split-head">
                <label class="field-label" for="project-description">项目说明（Markdown）</label>
                <button
                  type="button"
                  class="btn btn-ghost btn-sm"
                  :disabled="saving"
                  title="选择图片并插入到当前光标位置"
                  @click="openContentPicker"
                >
                  <AppIcon name="photo" :size="16" />
                  插入图片
                </button>
              </div>
              <textarea
                id="project-description"
                ref="descriptionInput"
                v-model="descriptionMd"
                class="split-input"
                spellcheck="false"
                placeholder="在这里写项目说明，支持 Markdown。"
                :disabled="saving"
                @focus="contentCursorKnown = true"
              ></textarea>
            </div>
            <div class="split-pane split-preview">
              <div class="split-head">
                <span class="field-label">预览</span>
              </div>
              <div class="split-scroll">
                <div v-if="descriptionMd.trim()" class="markdown-body" v-html="previewHtml"></div>
                <p v-else class="split-empty">输入 Markdown 后，这里会实时预览。</p>
              </div>
            </div>
          </div>
        </div>

        <div class="editor-side">
          <div class="field">
            <span id="project-status-label" class="field-label">状态</span>
            <div
              class="segmented status-switch"
              role="group"
              aria-labelledby="project-status-label"
            >
              <button
                type="button"
                :aria-pressed="status === 'draft'"
                :disabled="saving"
                @click="status = 'draft'"
              >
                草稿
              </button>
              <button
                type="button"
                :aria-pressed="status === 'published'"
                :disabled="saving"
                @click="status = 'published'"
              >
                已发布
              </button>
            </div>
          </div>

          <div class="field">
            <label class="field-label" for="project-slug">项目地址（slug）</label>
            <input
              id="project-slug"
              v-model="slug"
              class="input"
              type="text"
              maxlength="200"
              placeholder="my-project"
              :disabled="saving"
              @input="slugTouched = true"
            />
            <p class="field-hint">只支持文字、数字、连字符和下划线。</p>
          </div>

          <div class="field">
            <label class="field-label" for="project-sort">排序（数字越小越靠前）</label>
            <input
              id="project-sort"
              v-model.number="sortOrder"
              class="input"
              type="number"
              min="0"
              max="9999"
              step="1"
              :disabled="saving"
            />
          </div>

          <div class="field">
            <label class="field-label" for="project-demo">在线访问地址（可选）</label>
            <input
              id="project-demo"
              v-model="demoUrl"
              class="input"
              type="text"
              maxlength="500"
              placeholder="https://..."
              :disabled="saving"
            />
          </div>

          <div class="field">
            <label class="field-label" for="project-repo">代码仓库地址（可选）</label>
            <input
              id="project-repo"
              v-model="repoUrl"
              class="input"
              type="text"
              maxlength="500"
              placeholder="https://github.com/..."
              :disabled="saving"
            />
          </div>

          <div class="field">
            <label class="field-label" for="project-cover">封面地址（可选）</label>
            <div v-if="coverUrl && !coverPreviewFailed" class="frame cover-preview">
              <img :src="coverUrl" alt="" @error="coverPreviewFailed = true" />
              <button
                type="button"
                class="icon-btn is-overlay is-sm"
                aria-label="清除封面"
                title="清除封面"
                :disabled="saving"
                @click="coverUrl = ''"
              >
                <AppIcon name="close" :size="16" />
              </button>
            </div>
            <input
              id="project-cover"
              v-model="coverUrl"
              class="input"
              type="text"
              maxlength="500"
              placeholder="/earth.jpg 或 https://..."
              :disabled="saving"
            />
            <p v-if="coverUrl && coverPreviewFailed" class="field-error">
              封面无法预览，请检查地址。
            </p>
            <button
              type="button"
              class="btn btn-secondary btn-sm"
              :disabled="saving"
              @click="coverPickerOpen = true"
            >
              从图库选择
            </button>
          </div>
        </div>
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
import LoadError from '../../components/LoadError.vue'
import MediaPicker from '../../components/MediaPicker.vue'
import AppIcon from '../../components/ui/AppIcon.vue'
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
  const alt = baseName.replace(/[[\]\\]/g, '').trim() || '图片'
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

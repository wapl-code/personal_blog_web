<template>
  <div class="admin-page editor-page">
    <div v-if="initializing || loadError">
      <div class="editor-bar">
        <div class="editor-bar-row">
          <RouterLink class="text-link is-back" :to="{ name: 'admin-posts' }">
            <AppIcon name="arrow-left" :size="16" />
            返回文章列表
          </RouterLink>
        </div>
      </div>
      <LoadError v-if="loadError" :message="loadError" @retry="loadPost" />
      <div v-else class="editor-layout" role="status">
        <span class="visually-hidden">正在读取文章……</span>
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
          <RouterLink class="text-link is-back" :to="{ name: 'admin-posts' }">
            <AppIcon name="arrow-left" :size="16" />
            返回文章列表
          </RouterLink>
          <button class="btn btn-primary" type="submit" :disabled="saving">
            {{ saving ? '保存中……' : '保存文章' }}
          </button>
        </div>
        <p v-if="formError" class="notice is-error" role="alert">{{ formError }}</p>
      </div>

      <div class="editor-layout">
        <div class="editor-main">
          <div>
            <label class="visually-hidden" for="post-title">标题</label>
            <input
              id="post-title"
              v-model="title"
              class="editor-title"
              type="text"
              maxlength="200"
              placeholder="输入文章标题"
              :disabled="saving"
              @input="onTitleInput"
            />
          </div>

          <div class="field">
            <label class="field-label" for="post-summary">摘要</label>
            <textarea
              id="post-summary"
              v-model="summary"
              class="input editor-summary"
              rows="2"
              maxlength="500"
              placeholder="用几句话介绍这篇文章"
              :disabled="saving"
            ></textarea>
          </div>

          <div class="split">
            <div class="split-pane">
              <div class="split-head">
                <label class="field-label" for="post-content">正文（Markdown）</label>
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
                id="post-content"
                ref="contentInput"
                v-model="contentMd"
                class="split-input"
                spellcheck="false"
                placeholder="在这里写正文，支持 Markdown。"
                :disabled="saving"
                @focus="contentCursorKnown = true"
              ></textarea>
            </div>
            <div class="split-pane split-preview">
              <div class="split-head">
                <span class="field-label">预览</span>
              </div>
              <div class="split-scroll">
                <div v-if="contentMd.trim()" class="markdown-body" v-html="previewHtml"></div>
                <p v-else class="split-empty">输入 Markdown 后，这里会实时预览。</p>
              </div>
            </div>
          </div>
        </div>

        <div class="editor-side">
          <div class="field">
            <span id="post-status-label" class="field-label">状态</span>
            <div
              class="segmented status-switch"
              role="group"
              aria-labelledby="post-status-label"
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
            <label class="field-label" for="post-slug">文章地址（slug）</label>
            <input
              id="post-slug"
              v-model="slug"
              class="input"
              type="text"
              maxlength="200"
              placeholder="first-post"
              :disabled="saving"
              @input="slugTouched = true"
            />
            <p class="field-hint">只支持文字、数字、连字符和下划线，也是文章 URL 的一部分。</p>
          </div>

          <div class="field">
            <label class="field-label" for="post-tags">标签（用逗号分隔）</label>
            <input
              id="post-tags"
              v-model="tagsInput"
              class="input"
              type="text"
              placeholder="Vue, Python"
              :disabled="saving"
            />
          </div>

          <div class="field">
            <label class="field-label" for="post-cover">封面地址（可选）</label>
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
              id="post-cover"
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
      title="选择文章封面"
      :selected-url="coverUrl"
      @update:open="coverPickerOpen = $event"
      @select="handleCoverSelected"
    />
    <MediaPicker
      :open="contentPickerOpen"
      title="插入文章正文图片"
      @update:open="contentPickerOpen = $event"
      @select="handleContentSelected"
    />
  </div>
</template>

<script setup>
import { computed, nextTick, onMounted, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { createPost, getAdminPost, updatePost } from '../../api/posts.js'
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
const tagsInput = ref('')
const contentMd = ref('')
const contentInput = ref(null)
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
const previewHtml = computed(() => renderMarkdown(contentMd.value))

watch(coverUrl, () => {
  coverPreviewFailed.value = false
})

function handleCoverSelected(media) {
  coverUrl.value = media.url
  coverPickerOpen.value = false
}

function openContentPicker() {
  const input = contentInput.value
  const length = contentMd.value.length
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
  const length = contentMd.value.length
  const start = Math.min(contentInsertStart, length)
  const end = Math.min(Math.max(contentInsertEnd, start), length)
  contentMd.value = `${contentMd.value.slice(0, start)}${snippet}${contentMd.value.slice(end)}`
  contentPickerOpen.value = false
  nextTick(() => {
    const input = contentInput.value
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

function parseTags(value) {
  return [
    ...new Set(
      value
        .split(/[,，]/)
        .map((tag) => tag.trim())
        .filter(Boolean)
    )
  ]
}

async function loadPost() {
  if (!isEditing.value) return
  initializing.value = true
  loadError.value = ''
  try {
    const post = await getAdminPost(route.params.id)
    title.value = post.title
    slug.value = post.slug
    summary.value = post.summary
    coverUrl.value = post.cover_url || ''
    tagsInput.value = post.tags.join(', ')
    contentMd.value = post.content_md
    status.value = post.status
    slugTouched.value = true
  } catch (exception) {
    if (exception?.status !== 401) {
      loadError.value = exception?.message || '文章加载失败，请稍后再试'
    }
  } finally {
    initializing.value = false
  }
}

async function save() {
  if (saving.value) return
  formError.value = ''
  if (!title.value.trim()) {
    formError.value = '请输入文章标题。'
    return
  }
  const normalizedSlug = slug.value.trim().toLowerCase()
  if (!normalizedSlug) {
    formError.value = '请输入文章地址。'
    return
  }
  if (!slugPattern.test(normalizedSlug)) {
    formError.value = '文章地址只能包含文字、数字、连字符和下划线。'
    return
  }

  const payload = {
    title: title.value.trim(),
    slug: normalizedSlug,
    summary: summary.value.trim(),
    content_md: contentMd.value,
    cover_url: coverUrl.value.trim() || null,
    tags: parseTags(tagsInput.value),
    status: status.value
  }

  saving.value = true
  try {
    if (isEditing.value) {
      await updatePost(route.params.id, payload)
    } else {
      await createPost(payload)
    }
    await router.replace({ name: 'admin-posts' })
  } catch (exception) {
    if (exception?.status !== 401) {
      formError.value = exception?.message || '保存失败，请稍后再试'
    }
  } finally {
    saving.value = false
  }
}

onMounted(loadPost)
</script>

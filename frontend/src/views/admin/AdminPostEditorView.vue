<template>
  <form
    class="admin-page editor-page"
    novalidate
    @submit.prevent="editor.save()"
    @keydown.enter="editor.blockEnterSubmit"
  >
    <EditorBar
      :editor="editor"
      :back="{ name: 'admin-posts' }"
      back-label="返回文章列表"
      save-label="保存文章"
      :view-path="viewPath"
    />
    <EditorLoading v-if="editor.initializing || editor.loadError" :editor="editor" noun="文章" />

    <div v-else class="editor-layout">
      <div class="editor-main">
        <div>
          <label class="visually-hidden" for="post-title">标题</label>
          <input
            id="post-title"
            v-model="form.title"
            class="editor-title"
            type="text"
            maxlength="200"
            placeholder="输入文章标题"
            :disabled="editor.saving"
          />
        </div>

        <div class="field">
          <label class="field-label" for="post-summary">摘要</label>
          <textarea
            id="post-summary"
            v-model="form.summary"
            class="input editor-summary"
            rows="2"
            maxlength="500"
            placeholder="用几句话介绍这篇文章"
            :disabled="editor.saving"
          ></textarea>
        </div>

        <MarkdownEditor
          id="post-content"
          v-model="form.content_md"
          label="正文（Markdown）"
          placeholder="在这里写正文，支持 Markdown。"
          picker-title="插入文章正文图片"
          :disabled="editor.saving"
        />
      </div>

      <div class="editor-side">
        <StatusField v-model="form.status" :disabled="editor.saving" />

        <div class="field">
          <label class="field-label" for="post-published">发布时间</label>
          <input
            id="post-published"
            v-model="form.published_at"
            class="input"
            type="datetime-local"
            step="1"
            :disabled="editor.saving"
          />
          <p class="field-hint">{{ publishHint }}</p>
        </div>

        <div class="field">
          <label class="field-label" for="post-slug">文章地址（slug）</label>
          <input
            id="post-slug"
            v-model="form.slug"
            class="input"
            type="text"
            maxlength="200"
            placeholder="first-post"
            :disabled="editor.saving"
          />
          <p v-if="slugField.brokenPath.value" class="field-error">
            保存后，已经分享出去的 {{ slugField.brokenPath.value }} 将无法打开。
          </p>
          <p v-else class="field-hint">只支持文字、数字、连字符和下划线，也是文章 URL 的一部分。</p>
        </div>

        <div class="field">
          <label class="field-label" for="post-tags">标签（用逗号分隔）</label>
          <input
            id="post-tags"
            v-model="form.tags"
            class="input"
            type="text"
            placeholder="Vue, Python"
            :disabled="editor.saving"
          />
        </div>

        <CoverField
          id="post-cover"
          v-model="form.cover_url"
          picker-title="选择文章封面"
          :disabled="editor.saving"
        />

        <button
          v-if="!editor.isNew"
          type="button"
          class="btn btn-secondary btn-sm"
          aria-haspopup="dialog"
          :disabled="editor.saving"
          @click="historyOpen = true"
        >
          <AppIcon name="moment" :size="16" />
          历史版本
        </button>
      </div>
    </div>
    <RevisionDialog
      v-if="historyOpen"
      :post-id="editor.record.id"
      @close="historyOpen = false"
      @use="useRevision"
    />
  </form>
</template>

<script setup>
import { computed, ref } from 'vue'
import { createPost, getAdminPost, updatePost } from '../../api/posts.js'
import AppIcon from '../../components/ui/AppIcon.vue'
import { useSlugField } from '../../composables/useSlugField.js'
import CoverField from './CoverField.vue'
import EditorBar from './EditorBar.vue'
import EditorLoading from './EditorLoading.vue'
import MarkdownEditor from './MarkdownEditor.vue'
import RevisionDialog from './RevisionDialog.vue'
import StatusField from './StatusField.vue'
import { changedDateTime, isScheduled, parseList, toDateTimeLocal } from './helpers.js'
import { useRecordEditor } from './useRecordEditor.js'

const editor = useRecordEditor({
  kind: 'post',
  noun: '文章',
  routes: { create: 'admin-post-new', edit: 'admin-post-edit' },
  blank: () => ({
    title: '',
    slug: '',
    summary: '',
    content_md: '',
    cover_url: '',
    tags: '',
    status: 'draft',
    published_at: ''
  }),
  toForm: (post) => ({
    title: post.title,
    slug: post.slug,
    summary: post.summary,
    content_md: post.content_md,
    cover_url: post.cover_url || '',
    tags: post.tags.join(', '),
    status: post.status,
    published_at: toDateTimeLocal(post.published_at)
  }),
  toPayload(values, record) {
    if (!values.title.trim()) return { error: '请输入文章标题。' }
    const slugError = slugField.validate()
    if (slugError) return { error: slugError }
    return {
      payload: {
        title: values.title.trim(),
        slug: slugField.normalized.value,
        summary: values.summary.trim(),
        content_md: values.content_md,
        cover_url: values.cover_url.trim() || null,
        tags: parseList(values.tags),
        status: values.status,
        published_at: changedDateTime(values.published_at, record?.published_at)
      }
    }
  },
  load: getAdminPost,
  save: (id, payload) => (id === null ? createPost(payload) : updatePost(id, payload)),
  version: { field: 'updated_at', expected: 'expected_updated_at', code: 'POST_STALE' },
  fields: [
    { key: 'title', label: '标题' },
    { key: 'slug', label: '地址' },
    { key: 'summary', label: '摘要' },
    { key: 'content_md', label: '正文' },
    { key: 'cover_url', label: '封面' },
    { key: 'tags', label: '标签' },
    { key: 'status', label: '状态', format: (v) => (v === 'published' ? '已发布' : '草稿') },
    { key: 'published_at', label: '发布时间', format: (v) => v.replace('T', ' ') }
  ],
  confirmSave: () => slugField.confirmChange()
})
const { form } = editor
const slugField = useSlugField({ form, record: () => editor.record, base: '/posts/' })

// 还没到发布时间的文章，前台打不开，不显示“查看”。
const viewPath = computed(() => {
  const record = editor.record
  return record?.status === 'published' && !isScheduled(record) ? `/posts/${record.slug}` : ''
})
const publishHint = computed(() => {
  if (isScheduled(form)) return '定时发布：到这个时间后，读者才能看到。'
  return editor.record?.published_at
    ? '留空则保留原来的时间。'
    : '留空则使用发布时的时间，填以后的时间可以定时发布。'
})

const historyOpen = ref(false)

/** 只放进编辑器；原来的内容在保存时会成为新的历史版本。 */
function useRevision({ title, summary, content_md }) {
  Object.assign(form, { title, summary, content_md })
  historyOpen.value = false
}
</script>

<template>
  <form
    class="admin-page editor-page"
    novalidate
    @submit.prevent="editor.save()"
    @keydown.enter="editor.blockEnterSubmit"
  >
    <EditorBar
      :editor="editor"
      :back="{ name: 'admin-moments' }"
      back-label="返回动态列表"
      save-label="保存动态"
      :view-path="editor.record ? '/moments' : ''"
    />
    <EditorLoading v-if="editor.initializing || editor.loadError" :editor="editor" noun="动态" />

    <div v-else class="editor-layout">
      <div class="editor-main">
        <div class="field">
          <label class="field-label" for="moment-content">动态内容</label>
          <textarea
            id="moment-content"
            v-model="form.content"
            class="input"
            rows="7"
            maxlength="5000"
            placeholder="记录此刻的想法、生活片段或随手拍……"
            :disabled="editor.saving"
          ></textarea>
          <p class="field-hint">最多 5000 个字符；可以只发文字，也可以只发图片。</p>
        </div>

        <section>
          <header class="section-head">
            <h2>图片 <span class="admin-count">{{ form.images.length }}/9</span></h2>
            <button
              type="button"
              class="btn btn-secondary btn-sm"
              :disabled="editor.saving || form.images.length >= 9"
              @click="pickerOpen = true"
            >
              {{ form.images.length >= 9 ? '已满 9 张' : '添加图片' }}
            </button>
          </header>

          <p v-if="!form.images.length" class="field-hint">
            还没有图片。可以只发文字动态，也可以从图库挑选图片。
          </p>
          <div v-else class="order-list">
            <article v-for="(image, index) in form.images" :key="image.media_id" class="order-row">
              <span class="order-index">{{ index + 1 }}</span>
              <span class="frame order-thumb">
                <img
                  :src="mediaUrl(image.url, 160)"
                  :alt="image.original_name"
                  loading="lazy"
                  decoding="async"
                />
              </span>
              <strong class="order-name" :title="image.original_name">{{ image.original_name }}</strong>
              <div class="order-actions">
                <button
                  type="button"
                  class="icon-btn is-sm"
                  :disabled="editor.saving || index === 0"
                  title="上移"
                  :aria-label="`上移第 ${index + 1} 张`"
                  @click="moveImage(index, -1)"
                >
                  <AppIcon name="chevron-up" :size="16" />
                </button>
                <button
                  type="button"
                  class="icon-btn is-sm"
                  :disabled="editor.saving || index === form.images.length - 1"
                  title="下移"
                  :aria-label="`下移第 ${index + 1} 张`"
                  @click="moveImage(index, 1)"
                >
                  <AppIcon name="chevron-down" :size="16" />
                </button>
                <button
                  type="button"
                  class="icon-btn is-sm is-quiet-danger"
                  :disabled="editor.saving"
                  title="移除"
                  :aria-label="`移除第 ${index + 1} 张`"
                  @click="removeImage(index)"
                >
                  <AppIcon name="close" :size="16" />
                </button>
              </div>
            </article>
          </div>
        </section>
      </div>

      <div class="editor-side">
        <div class="field">
          <label class="field-label" for="moment-published">发布时间</label>
          <input
            id="moment-published"
            v-model="form.published_at"
            class="input"
            type="datetime-local"
            step="1"
            :disabled="editor.saving"
          />
          <p class="field-hint">
            {{
              editor.record
                ? '留空则保留原来的时间；改动后动态会移到时间线上对应的位置。'
                : '留空则使用当前时间。'
            }}
          </p>
        </div>
      </div>
    </div>

    <MediaPicker v-model:open="pickerOpen" title="选择动态图片" @select="addImage" />
  </form>
</template>

<script setup>
import { ref } from 'vue'
import { createMoment, getAdminMoment, updateMoment } from '../../api/moments.js'
import MediaPicker from '../../components/MediaPicker.vue'
import AppIcon from '../../components/ui/AppIcon.vue'
import { mediaUrl } from '../../utils/media.js'
import EditorBar from './EditorBar.vue'
import EditorLoading from './EditorLoading.vue'
import { changedDateTime, toDateTimeLocal } from './helpers.js'
import { useRecordEditor } from './useRecordEditor.js'

const editor = useRecordEditor({
  kind: 'moment',
  noun: '动态',
  routes: { create: 'admin-moment-new', edit: 'admin-moment-edit' },
  blank: () => ({ content: '', images: [], published_at: '' }),
  toForm: (moment) => ({
    content: moment.content,
    images: moment.images.map(({ media_id, url, original_name }) => ({
      media_id,
      url,
      original_name
    })),
    published_at: toDateTimeLocal(moment.published_at)
  }),
  toPayload(values, record) {
    const content = values.content.trim()
    if (!content && !values.images.length) {
      return { error: '请输入动态内容或至少添加一张图片。' }
    }
    return {
      payload: {
        content,
        media_ids: values.images.map((image) => image.media_id),
        published_at: changedDateTime(values.published_at, record?.published_at)
      }
    }
  },
  load: getAdminMoment,
  save: (id, payload) => (id === null ? createMoment(payload) : updateMoment(id, payload)),
  version: { field: 'updated_at', expected: 'expected_updated_at', code: 'MOMENT_STALE' },
  fields: [
    { key: 'content', label: '内容' },
    { key: 'images', label: '图片', format: (images) => images.map((i) => i.original_name).join('、') },
    { key: 'published_at', label: '发布时间', format: (value) => value.replace('T', ' ') }
  ]
})
const { form } = editor
const pickerOpen = ref(false)

function addImage(media) {
  editor.formError = ''
  if (form.images.length >= 9) {
    editor.formError = '每条动态最多添加 9 张图片。'
  } else if (form.images.some((item) => item.media_id === media.id)) {
    editor.formError = '这张图片已经在当前动态里了。'
  } else {
    form.images.push({
      media_id: media.id,
      url: media.url,
      original_name: media.original_name
    })
  }
}

function moveImage(index, offset) {
  const target = index + offset
  if (target < 0 || target >= form.images.length) return
  const [moved] = form.images.splice(index, 1)
  form.images.splice(target, 0, moved)
}

function removeImage(index) {
  form.images.splice(index, 1)
}
</script>

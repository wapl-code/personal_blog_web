<template>
  <div class="split">
    <div class="split-pane">
      <div class="split-head">
        <label class="field-label" :for="id">{{ label }}</label>
        <button
          type="button"
          class="btn btn-ghost btn-sm"
          :disabled="disabled"
          title="选择图片并插入到当前光标位置"
          @click="openPicker"
        >
          <AppIcon name="photo" :size="16" />
          插入图片
        </button>
      </div>
      <textarea
        :id="id"
        ref="input"
        v-model="content"
        class="split-input"
        spellcheck="false"
        :placeholder="placeholder"
        :disabled="disabled"
        @focus="cursorKnown = true"
      ></textarea>
    </div>
    <div class="split-pane split-preview">
      <div class="split-head">
        <span class="field-label">预览</span>
      </div>
      <div class="split-scroll">
        <div v-if="content.trim()" class="markdown-body" v-html="previewHtml"></div>
        <p v-else class="split-empty">输入 Markdown 后，这里会实时预览。</p>
      </div>
    </div>
    <MediaPicker v-model:open="pickerOpen" :title="pickerTitle" @select="insertImage" />
  </div>
</template>

<script setup>
import { computed, nextTick, ref } from 'vue'
import MediaPicker from '../../components/MediaPicker.vue'
import AppIcon from '../../components/ui/AppIcon.vue'
import { renderMarkdown } from '../../utils/markdown.js'

const content = defineModel({ type: String, required: true })
defineProps({
  id: { type: String, required: true },
  label: { type: String, required: true },
  placeholder: { type: String, default: '' },
  pickerTitle: { type: String, default: '插入图片' },
  disabled: { type: Boolean, default: false }
})

const input = ref(null)
const pickerOpen = ref(false)
// 没有点进过输入框时光标位置没有意义，图片插到末尾。
const cursorKnown = ref(false)
let insertStart = 0
let insertEnd = 0

const previewHtml = computed(() => renderMarkdown(content.value))

function openPicker() {
  const { length } = content.value
  insertStart = cursorKnown.value ? (input.value?.selectionStart ?? length) : length
  insertEnd = cursorKnown.value ? (input.value?.selectionEnd ?? insertStart) : length
  pickerOpen.value = true
}

async function insertImage(media) {
  const baseName = (media.original_name || '图片').replace(/\.[^.]+$/, '')
  const alt = baseName.replace(/[[\]\\]/g, '').trim() || '图片'
  const snippet = `![${alt}](${media.url})`
  content.value =
    content.value.slice(0, insertStart) + snippet + content.value.slice(insertEnd)
  await nextTick()
  const position = insertStart + snippet.length
  input.value?.focus()
  input.value?.setSelectionRange(position, position)
}
</script>

<template>
  <div class="field">
    <label class="field-label" :for="id">封面地址（可选）</label>
    <div v-if="url && !failed" class="frame cover-preview">
      <img :src="url" alt="" @error="failed = true" />
      <button
        type="button"
        class="icon-btn is-overlay is-sm"
        aria-label="清除封面"
        title="清除封面"
        :disabled="disabled"
        @click="url = ''"
      >
        <AppIcon name="close" :size="16" />
      </button>
    </div>
    <input
      :id="id"
      v-model="url"
      class="input"
      type="text"
      maxlength="500"
      placeholder="/earth.jpg 或 https://..."
      :disabled="disabled"
    />
    <p v-if="url && failed" class="field-error">封面无法预览，请检查地址。</p>
    <button
      type="button"
      class="btn btn-secondary btn-sm"
      :disabled="disabled"
      @click="pickerOpen = true"
    >
      从图库选择
    </button>
    <MediaPicker
      v-model:open="pickerOpen"
      :title="pickerTitle"
      :selected-url="url"
      @select="url = $event.url"
    />
  </div>
</template>

<script setup>
import { ref, watch } from 'vue'
import MediaPicker from '../../components/MediaPicker.vue'
import AppIcon from '../../components/ui/AppIcon.vue'

const url = defineModel({ type: String, required: true })
defineProps({
  id: { type: String, required: true },
  pickerTitle: { type: String, default: '选择封面' },
  disabled: { type: Boolean, default: false }
})

const pickerOpen = ref(false)
const failed = ref(false)
watch(url, () => {
  failed.value = false
})
</script>

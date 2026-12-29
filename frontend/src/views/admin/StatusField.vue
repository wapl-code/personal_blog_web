<template>
  <div class="field">
    <span id="record-status-label" class="field-label">状态</span>
    <div class="segmented status-switch" role="group" aria-labelledby="record-status-label">
      <button
        v-for="option in OPTIONS"
        :key="option.value"
        type="button"
        :aria-pressed="status === option.value"
        :disabled="disabled"
        @click="status = option.value"
      >
        {{ option.label }}
      </button>
    </div>
  </div>
</template>

<script setup>
const OPTIONS = [
  { value: 'draft', label: '草稿' },
  { value: 'published', label: '已发布' }
]

const status = defineModel({ type: String, required: true })
defineProps({ disabled: { type: Boolean, default: false } })
</script>

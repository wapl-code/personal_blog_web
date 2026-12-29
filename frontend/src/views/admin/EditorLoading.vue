<template>
  <LoadError v-if="editor.loadError" :message="editor.loadError" @retry="editor.start()" />
  <div v-else class="editor-layout" role="status">
    <span class="visually-hidden">正在读取{{ noun }}……</span>
    <div class="editor-main">
      <span class="skeleton sk-title"></span>
      <span class="skeleton sk-body"></span>
    </div>
    <div class="editor-side">
      <span v-for="n in 4" :key="n" class="skeleton sk-field"></span>
    </div>
  </div>
</template>

<script setup>
import LoadError from '../../components/LoadError.vue'

defineProps({
  editor: { type: Object, required: true },
  noun: { type: String, required: true }
})
</script>

<template>
  <SiteMessageView
    badge="/secret-link.png"
    :label="platformLabel"
    title="暂时不透露这些"
    description="这个链接暂时保密，等主人愿意公开的时候再说。"
  />
</template>

<script setup>
import { computed } from 'vue'
import { useRoute } from 'vue-router'
import SiteMessageView from './SiteMessageView.vue'

const route = useRoute()

const platformLabel = computed(() => {
  const platform = String(route.params.platform || '').toLowerCase()
  if (platform === 'github') return 'GitHub'
  if (platform === 'gitee') return 'Gitee'
  return '这个链接'
})
</script>

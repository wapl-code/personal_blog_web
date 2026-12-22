<template>
  <section v-tilt="14" class="card liquid-glass lyrics-card">
    <div class="card-content">
      <p
        v-for="line in visibleLines"
        :key="line.index"
        :class="{ active: line.index === current, placeholder: line.index < 0 }"
      >
        {{ line.text }}
      </p>
    </div>
  </section>
</template>

<script setup>
import { computed } from 'vue'

const props = defineProps({
  lines: { type: Array, default: () => [] },
  current: { type: Number, default: -1 },
  loading: { type: Boolean, default: false },
  error: { type: String, default: '' }
})

const visibleLines = computed(() => {
  if (props.loading) return [{ index: -1, text: '歌词加载中…' }]
  if (props.error) return [{ index: -1, text: props.error }]
  const lines = props.lines?.length ? props.lines : ['暂时没有歌词']
  if (lines.length <= 3) {
    return lines.map((text, index) => ({ index, text }))
  }
  const current = Math.max(-1, Math.min(props.current, lines.length - 1))
  const start = Math.max(0, Math.min(current - 1, lines.length - 3))
  return lines
    .slice(start, start + 3)
    .map((text, offset) => ({ index: start + offset, text }))
})
</script>

<style scoped>
.card { position: relative; overflow: hidden; border-radius: 24px; color: #35506e; }
.card-content { position: relative; height: 100%; padding: 20px 28px; display: flex; flex-direction: column; align-items: center; justify-content: center; gap: 8px; text-align: center; }
p { margin: 0; color: #2f4966; font-size: 16px; opacity: 0.82; transition: all 0.3s ease; }
p.active { font-size: 21px; font-weight: 600; color: #12263f; opacity: 1; }
p.placeholder { opacity: 0.64; }
</style>

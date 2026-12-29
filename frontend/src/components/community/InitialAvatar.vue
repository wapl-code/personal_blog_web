<template>
  <img
    v-if="src && src !== brokenSrc"
    class="initial-avatar"
    :src="src"
    :alt="alt"
    decoding="async"
    @error="brokenSrc = src"
  />
  <span
    v-else
    class="initial-avatar"
    :style="{ backgroundImage: gradient }"
    :aria-hidden="alt ? undefined : 'true'"
    :role="alt ? 'img' : undefined"
    :aria-label="alt || undefined"
  >
    {{ initial }}
  </span>
</template>

<script setup>
import { computed, ref } from 'vue'

// 同一夜空色系里的几组渐变，白字在每一组上都清楚。
const GRADIENTS = [
  ['#2563eb', '#7c3aed'],
  ['#0369a1', '#4f46e5'],
  ['#7c3aed', '#be185d'],
  ['#0f766e', '#0369a1'],
  ['#0e7490', '#1d4ed8'],
  ['#4338ca', '#0e7490'],
  ['#be185d', '#4338ca']
]

const props = defineProps({
  name: { type: String, default: '' },
  src: { type: String, default: '' },
  alt: { type: String, default: '' }
})

const brokenSrc = ref('')
const characters = computed(() => [...String(props.name || '').trim()])
const initial = computed(() => characters.value[0]?.toUpperCase() || '?')
// 同一个名字始终得到同一种颜色。
const gradient = computed(() => {
  const hash = characters.value.reduce(
    (value, character) => (value * 37 + character.codePointAt(0)) % 9973,
    7
  )
  const [from, to] = GRADIENTS[hash % GRADIENTS.length]
  return `linear-gradient(135deg, ${from}, ${to})`
})
</script>

<style scoped>
.initial-avatar {
  display: grid;
  width: var(--avatar-size, 42px);
  height: var(--avatar-size, 42px);
  flex: none;
  box-sizing: border-box;
  place-items: center;
  border: 2px solid rgba(255, 255, 255, 0.85);
  border-radius: 50%;
  box-shadow: 0 6px 16px rgba(18, 38, 63, 0.22);
  color: #fff;
  font-family: var(--font-display);
  font-size: calc(var(--avatar-size, 42px) * 0.4);
  font-weight: 600;
  line-height: 1;
  object-fit: cover;
}
</style>

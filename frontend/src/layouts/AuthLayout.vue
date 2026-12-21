<template>
  <div class="auth-page">
    <div class="auth-panel">
      <div class="fish-row">
        <button
          type="button"
          class="fish-btn"
          :class="{ spin: spinning }"
          aria-label="戳一下大肥鱼"
          @click="onFishClick"
        >
          <img class="fish-icon" src="/dafeiyu.webp" alt="" />
        </button>
        <p class="bubble" aria-live="polite">{{ say }}</p>
      </div>
      <RouterView />
    </div>
  </div>
</template>

<script setup>
import { computed, onBeforeUnmount, ref, watch } from 'vue'
import { useRoute } from 'vue-router'

const route = useRoute()
const routeSay = computed(() => route.meta.say || '来了？先报个名字。')
const say = ref(routeSay.value)
const spinning = ref(false)
let spinTimer = null
let lastQuip = -1

const quips = [
  '别戳了，头晕。',
  '今晚星星挺多的。',
  '我是鱼，不是按钮。',
  '日志还没翻页呢。',
  '再戳我就游走了。'
]

watch(
  () => route.fullPath,
  () => {
    say.value = routeSay.value
  }
)

function onFishClick() {
  spinning.value = true
  clearTimeout(spinTimer)
  spinTimer = setTimeout(() => {
    spinning.value = false
  }, 600)
  let index
  do {
    index = Math.floor(Math.random() * quips.length)
  } while (index === lastQuip)
  lastQuip = index
  say.value = quips[index]
}

onBeforeUnmount(() => {
  clearTimeout(spinTimer)
})
</script>

<template>
  <div class="article-body">
    <!-- html 只能来自 utils/markdown.js，已经过 DOMPurify 清洗。 -->
    <div ref="body" class="markdown-body" @click="onClick" v-html="html"></div>
    <p class="article-status" role="status">{{ status }}</p>
  </div>
</template>

<script setup>
import { onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { copyText } from '../utils/clipboard.js'
import { highlightCodeBlocks } from '../utils/highlight.js'
import { prefersReducedMotion } from '../utils/motion.js'

const props = defineProps({
  html: { type: String, required: true },
  // 实际滚动的页面容器；窗口本身不滚动。
  scroller: { type: Object, default: null }
})

const route = useRoute()
const router = useRouter()
const body = ref(null)
const status = ref('')
const resetTimers = new Map()

function findHeading(hash) {
  let id = hash
  try {
    id = decodeURIComponent(hash)
  } catch {
    // 不是合法的转义序列，按原文查找。
  }
  const headings = [...(body.value?.querySelectorAll('[id]') || [])]
  return (
    headings.find((heading) => heading.id === id) ||
    headings.find((heading) => heading.id === `h-${id.toLowerCase()}`)
  )
}

/** 滚动到标题并写入地址，方便分享到某一节。找不到标题时返回 false。 */
function goToHeading(hash, { smooth = true, updateUrl = true } = {}) {
  const heading = findHeading(hash)
  if (!heading) return false
  const { scroller } = props
  if (scroller) {
    const offset =
      heading.getBoundingClientRect().top - scroller.getBoundingClientRect().top
    scroller.scrollTo({
      top: scroller.scrollTop + offset - 24,
      behavior: smooth && !prefersReducedMotion() ? 'smooth' : 'instant'
    })
  }
  heading.tabIndex = -1
  heading.focus({ preventScroll: true })
  if (updateUrl && route.hash !== `#${heading.id}`) {
    router.replace({ query: route.query, hash: `#${heading.id}` })
  }
  return true
}

async function copyCode(button) {
  const code = button.closest('.code-block')?.querySelector('pre code')
  if (!code) return
  const copied = await copyText(code.textContent.replace(/\n$/, ''))
  button.textContent = copied ? '已复制' : '复制失败'
  button.dataset.state = copied ? 'copied' : 'failed'
  status.value = copied ? '代码已复制' : '复制失败，请手动选择代码'
  clearTimeout(resetTimers.get(button))
  resetTimers.set(
    button,
    setTimeout(() => {
      button.textContent = '复制'
      delete button.dataset.state
      status.value = ''
      resetTimers.delete(button)
    }, 1800)
  )
}

/** 正文里的站内链接交给路由处理，避免整页刷新打断音乐。 */
function followLink(event, link) {
  if (event.button || event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) {
    return
  }
  if (link.target) return
  const url = new URL(link.href)
  if (url.origin !== window.location.origin) return
  if (url.hash && url.pathname === window.location.pathname) {
    if (goToHeading(url.hash.slice(1))) event.preventDefault()
    return
  }
  const target = router.resolve(url.pathname + url.search + url.hash)
  // 图片原图、附件等不属于页面的地址按普通链接打开。
  if (!target.matched.length || target.name === 'not-found') return
  event.preventDefault()
  router.push(target.fullPath)
}

function onClick(event) {
  const button = event.target.closest('.code-copy')
  if (button) {
    copyCode(button)
    return
  }
  const link = event.target.closest('a[href]')
  if (link) followLink(event, link)
}

function highlight() {
  if (body.value) void highlightCodeBlocks(body.value)
}

onMounted(highlight)
watch(() => props.html, highlight, { flush: 'post' })
onBeforeUnmount(() => resetTimers.forEach((timer) => clearTimeout(timer)))

defineExpose({ goToHeading })
</script>

<style scoped>
.article-body {
  position: relative;
}
.article-status {
  position: absolute;
  width: 1px;
  height: 1px;
  margin: -1px;
  overflow: hidden;
  clip-path: inset(50%);
  white-space: nowrap;
}
</style>

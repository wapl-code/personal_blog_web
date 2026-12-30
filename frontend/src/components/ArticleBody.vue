<template>
  <div class="article-body">
    <!-- html 只能来自 utils/markdown.js，已经过 DOMPurify 清洗。 -->
    <div
      ref="body"
      class="markdown-body"
      @click="onClick"
      @keydown.enter="onImageKey"
      @keydown.space="onImageKey"
      v-html="html"
    ></div>
    <p class="visually-hidden" role="status">{{ status }}</p>
    <PhotoViewer
      v-if="viewer.photos.length"
      v-model:index="viewer.index"
      :photos="viewer.photos"
      :origin="viewer.origin"
    />
  </div>
</template>

<script setup>
import { defineAsyncComponent, onBeforeUnmount, onMounted, ref, shallowReactive, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { copyText } from '../utils/clipboard.js'
import { highlightCodeBlocks } from '../utils/highlight.js'
import { prefersReducedMotion } from '../utils/motion.js'

const PhotoViewer = defineAsyncComponent(() => import('./community/PhotoViewer.vue'))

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
const viewer = shallowReactive({ photos: [], index: -1, origin: null })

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

/** 带链接的图片仍然打开链接，其余的可以点开放大，键盘也能操作。 */
function zoomableImages() {
  return [...(body.value?.querySelectorAll('img') || [])].filter((image) => !image.closest('a'))
}

function prepareImages() {
  for (const image of zoomableImages()) {
    image.dataset.zoom = ''
    image.tabIndex = 0
    image.setAttribute('role', 'button')
    image.setAttribute('aria-label', image.alt ? `放大图片：${image.alt}` : '放大图片')
  }
}

function openImage(target) {
  const images = zoomableImages()
  viewer.photos = images.map((image, id) => ({
    id,
    // 去掉正文用的缩小宽度，看图时由查看器决定大小。
    url: image.getAttribute('src').replace(/^(\/api\/media\/\d+)\?w=\d+$/, '$1'),
    alt: image.alt
  }))
  viewer.origin = target.getBoundingClientRect()
  viewer.index = images.indexOf(target)
}

function onImageKey(event) {
  if (!event.target.matches('img[data-zoom]')) return
  event.preventDefault()
  openImage(event.target)
}

function onClick(event) {
  if (event.target.matches('img[data-zoom]')) {
    openImage(event.target)
    return
  }
  const button = event.target.closest('.code-copy')
  if (button) {
    copyCode(button)
    return
  }
  const link = event.target.closest('a[href]')
  if (link) followLink(event, link)
}

function enhance() {
  if (!body.value) return
  void highlightCodeBlocks(body.value)
  prepareImages()
}

onMounted(enhance)
watch(() => props.html, enhance, { flush: 'post' })
onBeforeUnmount(() => resetTimers.forEach((timer) => clearTimeout(timer)))

defineExpose({ goToHeading })
</script>

<style scoped>
/* 复制提示绝对定位，以这里为参照，不会撑出滚动区域。 */
.article-body {
  position: relative;
}
</style>

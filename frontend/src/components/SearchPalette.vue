<template>
  <Teleport to="body">
    <div class="dialog-scrim search-scrim" @pointerdown="onPointerDown" @click.self="onScrimClick">
      <section
        ref="panel"
        class="search-palette"
        role="dialog"
        aria-modal="true"
        aria-label="全站搜索"
        tabindex="-1"
        @keydown="onKeydown"
      >
        <div class="search-bar">
          <AppIcon class="search-icon" name="search" :size="20" />
          <input
            ref="input"
            v-model="text"
            v-liquid
            class="input liquid"
            type="text"
            role="combobox"
            inputmode="search"
            enterkeyhint="go"
            maxlength="100"
            autocomplete="off"
            autocapitalize="off"
            spellcheck="false"
            :placeholder="placeholder"
            :aria-label="placeholder"
            aria-autocomplete="list"
            aria-controls="search-results"
            :aria-expanded="options.length > 0"
            :aria-activedescendant="selected ? optionId(selected) : undefined"
            @compositionstart="composing = true"
            @compositionend="composing = false"
          />
          <button type="button" class="icon-btn" aria-label="关闭搜索" @click="emit('close')">
            <AppIcon name="close" />
          </button>
        </div>

        <div class="sheet search-sheet">
          <div ref="scroller" class="search-scroll">
            <!-- 高亮只跟随选中项：鼠标移动也是先改选中项，所以 items 不匹配任何元素。 -->
            <div
              id="search-results"
              v-fluid="{ items: ':not(*)', rest: '[aria-selected=\'true\']' }"
              class="search-list has-fluid"
              role="listbox"
              aria-label="搜索结果"
            >
              <div
                v-for="group in groups"
                :key="group.name"
                class="search-group"
                role="group"
                :aria-labelledby="`search-group-${group.name}`"
              >
                <div :id="`search-group-${group.name}`" class="search-heading">{{ group.title }}</div>
                <RouterLink
                  v-for="option in group.options"
                  :id="optionId(option)"
                  :key="option.key"
                  class="search-option"
                  role="option"
                  :aria-selected="option === selected"
                  :to="option.to"
                  @click="onOptionClick($event, option)"
                  @focus="selectedKey = option.key"
                  @pointermove="onOptionMove($event, option)"
                >
                  <span class="search-thumb" :class="{ frame: group.name !== 'pages' }">
                    <img
                      v-if="option.cover && !broken.has(option.key)"
                      :src="mediaUrl(option.cover, 160)"
                      alt=""
                      decoding="async"
                      @error="broken.add(option.key)"
                    />
                    <AppIcon v-else :name="option.icon" />
                  </span>
                  <span class="search-text">
                    <span class="search-title clamp-2">
                      <template v-for="(part, index) in splitHits(option.title, terms)" :key="index">
                        <mark v-if="part.hit">{{ part.text }}</mark>
                        <template v-else>{{ part.text }}</template>
                      </template>
                    </span>
                    <span v-if="option.note" class="search-note clamp-1">{{ option.note }}</span>
                  </span>
                </RouterLink>
                <div v-if="group.loading" aria-hidden="true">
                  <div v-for="width in ['58%', '42%']" :key="width" class="search-option">
                    <i class="skeleton search-thumb"></i>
                    <i class="skeleton search-line" :style="{ width }"></i>
                  </div>
                </div>
              </div>
            </div>
            <p v-for="line in errors" :key="line" class="search-error">
              <AppIcon name="alert" :size="16" />
              {{ line }}
            </p>
            <div v-if="nothingFound" class="search-empty">
              <strong>没有找到“{{ query }}”</strong>
              <span>换个词，或者少输几个字试试。</span>
            </div>
          </div>
          <div class="search-hints" aria-hidden="true">
            <span><kbd>↑</kbd><kbd>↓</kbd>选择</span>
            <span><kbd>Enter</kbd>打开</span>
            <span><kbd>Esc</kbd>关闭</span>
          </div>
        </div>
        <p class="visually-hidden" role="status">{{ announcement }}</p>
      </section>
    </div>
  </Teleport>
</template>

<script setup>
import { computed, nextTick, onBeforeUnmount, onMounted, reactive, ref, watch } from 'vue'
import { useRoute } from 'vue-router'
import { listPosts } from '../api/posts.js'
import { listProjects } from '../api/projects.js'
import { useDialogFocus } from '../composables/useDialogFocus.js'
import { useNavItems } from '../composables/useNavItems.js'
import { useSiteStore } from '../stores/site.js'
import { mediaUrl } from '../utils/media.js'
import { isPlainClick, rememberPreview } from '../utils/preview.js'
import { matchesAll, searchTerms, splitHits } from '../utils/searchText.js'
import AppIcon from './ui/AppIcon.vue'

const emit = defineEmits(['close'])

const SEARCH_DELAY = 250
const MAX_RESULTS = 6
// 后端一页最多 50 条。
const PROJECT_PAGE_SIZE = 50

const route = useRoute()
const siteStore = useSiteStore()
const { items: navItems } = useNavItems()

const panel = ref(null)
const input = ref(null)
const scroller = ref(null)
const text = ref('')
const selectedKey = ref('')
const broken = reactive(new Set())
const posts = ref([])
const projects = ref([])
// idle | loading | error
const postsState = ref('idle')
const projectsState = ref('idle')
let projectsLoaded = false
let composing = false
let timer = 0
// 每次改动搜索词加一，之前发出的请求返回后不再使用。
let version = 0
let pointer = ''
let pressedInside = false

const terms = computed(() => searchTerms(text.value))
const query = computed(() => terms.value.join(' '))

const placeholder = computed(() => {
  const names = [
    siteStore.canRead('posts') && '文章',
    siteStore.canRead('projects') && '项目',
    '页面'
  ].filter(Boolean)
  return `搜索${names.join('、')}`
})

const postOptions = computed(() =>
  posts.value.map((post) => ({
    key: `post-${post.id}`,
    title: post.title,
    note: post.summary,
    cover: post.cover_url,
    icon: 'post',
    to: { name: 'post-detail', params: { slug: post.slug } },
    preview: ['post', post]
  }))
)

const projectOptions = computed(() => {
  if (!terms.value.length || !siteStore.canRead('projects')) return []
  const inTitle = (project) => matchesAll(terms.value, project.title)
  const found = projects.value.filter((project) =>
    matchesAll(terms.value, project.title, project.summary, ...(project.tech_stack || []))
  )
  // 与文章一致，标题命中的排在前面。
  return [...found.filter(inTitle), ...found.filter((project) => !inTitle(project))]
    .slice(0, MAX_RESULTS)
    .map((project) => ({
      key: `project-${project.id}`,
      title: project.title,
      note: project.summary || (project.tech_stack || []).join(' · '),
      cover: project.cover_url,
      icon: 'project',
      to: { name: 'project-detail', params: { slug: project.slug } },
      preview: ['project', project]
    }))
})

const pageOptions = computed(() =>
  navItems.value
    .filter((item) => matchesAll(terms.value, item.label))
    .map((item) => ({ key: `page-${item.icon}`, title: item.label, icon: item.icon, to: item.to }))
)

const groups = computed(() =>
  [
    {
      name: 'posts',
      title: '文章',
      options: postOptions.value,
      loading: postsState.value === 'loading'
    },
    { name: 'projects', title: '项目', options: projectOptions.value },
    { name: 'pages', title: query.value ? '页面' : '前往', options: pageOptions.value }
  ].filter((group) => group.options.length || group.loading)
)
const options = computed(() => groups.value.flatMap((group) => group.options))
// 没有主动选过时选中第一条；选过的那条在新结果出现后保持选中。
const selected = computed(
  () => options.value.find((option) => option.key === selectedKey.value) || options.value[0]
)

const errors = computed(() =>
  query.value
    ? [
        postsState.value === 'error' && '文章搜索失败，请稍后再试',
        projectsState.value === 'error' && '项目读取失败，请稍后再试'
      ].filter(Boolean)
    : []
)
const settled = computed(
  () => Boolean(query.value) && ![postsState.value, projectsState.value].includes('loading')
)
const nothingFound = computed(
  () => settled.value && !options.value.length && !errors.value.length
)
const announcement = computed(() => {
  if (!settled.value) return ''
  const count = options.value.length
  return [count ? `找到 ${count} 条结果` : '没有找到结果', ...errors.value].join('，')
})

function optionId(option) {
  return `search-option-${option.key}`
}

async function searchPosts() {
  const current = version
  try {
    const data = await listPosts({ q: query.value, page_size: MAX_RESULTS })
    if (current !== version) return
    posts.value = data?.items || []
    postsState.value = 'idle'
  } catch {
    if (current === version) postsState.value = 'error'
  }
}

/** 成功后不再请求；失败后改动搜索词会重试。 */
async function loadProjects() {
  if (projectsLoaded || projectsState.value === 'loading') return
  projectsState.value = 'loading'
  try {
    projects.value = (await listProjects({ page_size: PROJECT_PAGE_SIZE }))?.items || []
    projectsLoaded = true
    projectsState.value = 'idle'
  } catch {
    projectsState.value = 'error'
  }
}

// 中文输入法组词期间 v-model 不会更新，不会拿拼音去搜索。
watch(query, (value) => {
  clearTimeout(timer)
  version += 1
  // 旧结果立即撤下，避免按回车打开上一个词的文章。
  posts.value = []
  postsState.value = 'idle'
  selectedKey.value = ''
  if (scroller.value) scroller.value.scrollTop = 0
  if (!value) return
  if (siteStore.canRead('posts')) {
    postsState.value = 'loading'
    timer = setTimeout(searchPosts, SEARCH_DELAY)
  }
  if (siteStore.canRead('projects')) void loadProjects()
})

function selectedElement() {
  return selected.value ? document.getElementById(optionId(selected.value)) : null
}

async function move(step) {
  const count = options.value.length
  if (!count) return
  const index = (options.value.indexOf(selected.value) + step + count) % count
  selectedKey.value = options.value[index].key
  // 用 Tab 走到结果上之后再按方向键，回到输入框继续。
  input.value?.focus()
  await nextTick()
  if (index === 0 && scroller.value) scroller.value.scrollTop = 0
  else selectedElement()?.scrollIntoView?.({ block: 'nearest' })
}

function onKeydown(event) {
  // 组词时方向键和回车属于输入法；Safari 确认候选词的回车只能靠 229 认出来。
  if (event.isComposing || event.keyCode === 229) return
  if (event.ctrlKey || event.metaKey || event.altKey || event.shiftKey) return
  if (event.key === 'ArrowDown' || event.key === 'ArrowUp') {
    event.preventDefault()
    void move(event.key === 'ArrowDown' ? 1 : -1)
  } else if (event.key === 'Enter' && event.target === input.value) {
    event.preventDefault()
    // 按住回车打开搜索框时，不会接着打开第一条。
    if (!event.repeat) selectedElement()?.click()
  }
}

function onOptionMove(event, option) {
  if (event.pointerType === 'touch') return
  // 列表在静止的鼠标下滚动时也会触发，位置没变就不抢走键盘的选择。
  const position = `${event.clientX},${event.clientY}`
  if (position === pointer) return
  pointer = position
  selectedKey.value = option.key
}

/** 跳转由链接自己完成；在新标签页打开时搜索框保持不动。 */
function onOptionClick(event, option) {
  if (!isPlainClick(event)) return
  if (option.preview) rememberPreview(...option.preview)
  emit('close')
}

// 在输入框里拖选文字、到外面才松开时，也会在遮罩上产生点击。
function onPointerDown(event) {
  pressedInside = event.target !== event.currentTarget
}

function onScrimClick() {
  if (!pressedInside) emit('close')
  pressedInside = false
}

useDialogFocus(ref(true), panel, {
  // 组词时按 Esc 是取消候选词。
  onClose: () => {
    if (!composing) emit('close')
  }
})
onMounted(() => input.value?.focus({ preventScroll: true }))

// 浏览器前进、后退换页时也关闭。
watch(
  () => route.fullPath,
  () => emit('close')
)

onBeforeUnmount(() => {
  clearTimeout(timer)
  version += 1
})
</script>

<style scoped>
/* 遮罩比普通弹窗浅一些，玻璃后面还能看到页面。 */
.search-scrim {
  grid-template-rows: minmax(0, 1fr);
  grid-template-columns: minmax(0, 1fr);
  padding: clamp(var(--sp-4), 12vh, var(--sp-9)) max(var(--sp-4), env(safe-area-inset-right))
    max(var(--sp-4), env(safe-area-inset-bottom)) max(var(--sp-4), env(safe-area-inset-left));
  place-items: start center;
  overflow: hidden;
  background: var(--overlay);
}
.search-palette {
  display: flex;
  flex-direction: column;
  gap: var(--sp-2);
  width: min(100%, 640px);
  max-height: 100%;
  outline: none;
}
.search-bar,
.search-sheet {
  animation: search-in var(--dur-2) var(--ease);
}
@keyframes search-in {
  from {
    opacity: 0;
    translate: 0 -8px;
  }
}

/* ---------- 输入框 ---------- */
.search-bar {
  position: relative;
  flex: none;
}
/* 底色比列表页的搜索框更暗，背后是亮色画面时文字也清楚。 */
.search-bar .input {
  --liquid-tone: brightness(0.44) saturate(1.4);
  --liquid-blur: 6px;
  min-height: 56px;
  padding: 0 56px 0 52px;
  border-radius: var(--r-lg);
  background: linear-gradient(
    150deg,
    rgba(255, 255, 255, 0.06),
    rgba(255, 255, 255, 0.02) 42%,
    rgba(255, 255, 255, 0.08)
  );
  font-size: var(--fs-md);
  text-overflow: ellipsis;
}
/* 图标和按钮要在有模糊底的输入框之上。 */
.search-icon {
  position: absolute;
  top: 18px;
  left: 18px;
  z-index: 1;
  color: var(--text-2);
  pointer-events: none;
}
.search-bar .icon-btn {
  position: absolute;
  top: calc((56px - var(--control)) / 2);
  right: var(--sp-2);
  z-index: 1;
}

/* ---------- 结果 ---------- */
.search-sheet {
  display: flex;
  flex-direction: column;
  min-height: 0;
  padding: 0;
  overflow: hidden;
}
.search-scroll {
  min-height: 0;
  padding: var(--sp-2);
  overflow-y: auto;
  overscroll-behavior: contain;
}
.search-list {
  --fluid-radius: var(--r-md);
  --fluid-tone: var(--accent-soft);
}
.search-group + .search-group {
  margin-top: var(--sp-2);
}
.search-heading {
  padding: var(--sp-2) var(--sp-3) var(--sp-1);
  color: var(--text-3);
  font-size: var(--fs-xs);
  line-height: var(--lh-ui);
}
.search-option {
  display: grid;
  grid-template-columns: 40px minmax(0, 1fr);
  gap: var(--sp-3);
  align-items: center;
  min-height: 44px;
  padding: 6px var(--sp-3);
  border-radius: var(--r-md);
  color: var(--text-1);
  text-decoration: none;
  scroll-margin-block: var(--sp-2);
}
/* 滚动区会裁掉外侧的焦点框。 */
.search-option:focus-visible {
  outline-offset: -2px;
}
.search-thumb {
  display: grid;
  width: 40px;
  place-items: center;
  color: var(--text-2);
}
.search-thumb:is(.frame, .skeleton) {
  height: 40px;
  border-radius: var(--r-md);
}
.search-line {
  height: 14px;
}
.search-text {
  display: grid;
  min-width: 0;
}
.search-title {
  font-size: var(--fs-base);
  line-height: var(--lh-ui);
}
.search-title mark {
  background: none;
  color: var(--accent);
}
.search-note {
  color: var(--text-2);
  font-size: var(--fs-sm);
  line-height: var(--lh-ui);
}
.search-error {
  display: flex;
  align-items: center;
  gap: var(--sp-2);
  padding: var(--sp-2) var(--sp-3);
  color: var(--danger);
  font-size: var(--fs-sm);
  line-height: var(--lh-ui);
}
.search-empty {
  display: grid;
  gap: var(--sp-1);
  padding: var(--sp-5) var(--sp-4);
  color: var(--text-2);
  font-size: var(--fs-sm);
  text-align: center;
  overflow-wrap: anywhere;
}
.search-empty strong {
  color: var(--text-1);
  font-size: var(--fs-base);
}

/* ---------- 按键提示 ---------- */
.search-hints {
  display: none;
  flex: none;
  gap: var(--sp-4);
  padding: var(--sp-2) var(--sp-5);
  border-top: 1px solid var(--line);
  color: var(--text-3);
  font-size: var(--fs-xs);
}
.search-hints kbd {
  display: inline-block;
  margin-right: var(--sp-1);
  padding: 0 6px;
  border: 1px solid var(--line);
  border-radius: var(--r-sm);
  color: var(--text-2);
  font-family: inherit;
  line-height: var(--lh-ui);
}
@media (min-width: 901px) {
  .search-hints {
    display: flex;
  }
}
/* 横屏手机高度很小，贴近顶部，把空间留给结果。 */
@media (max-height: 500px) {
  .search-scrim {
    padding-top: var(--sp-2);
    padding-bottom: var(--sp-2);
  }
}
@media (prefers-reduced-motion: reduce) {
  .search-bar,
  .search-sheet {
    animation: none;
  }
}
</style>

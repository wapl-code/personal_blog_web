<template>
  <section ref="scroller" class="moments-page">
    <div class="moments-inner">
      <header class="moments-head">
        <p class="moments-kicker">WAPL · MOMENTS</p>
        <h1>动态</h1>
        <p class="moments-lead">一些日常记录和随手拍。</p>
      </header>

      <LoadError
        v-if="error"
        :message="error"
        :busy="loading"
        @retry="reload()"
      />
      <div v-else-if="loading && !loaded" class="timeline">
        <p class="moments-loading" role="status">正在翻看动态……</p>
        <div v-for="n in 3" :key="n" class="moment-day" aria-hidden="true">
          <div class="moment-item">
            <div class="moment-card moment-skeleton shimmer"></div>
          </div>
        </div>
      </div>
      <div
        v-else-if="loaded && !moments.length"
        v-tilt="12"
        class="moments-empty liquid-glass"
      >
        <strong>还没有动态</strong>
        <span>发布第一条动态后，这里会出现时间线。</span>
        <RouterLink
          v-if="isAdmin"
          to="/admin/moments"
          class="moments-empty-link"
        >
          去后台发布动态
        </RouterLink>
      </div>

      <div
        v-else-if="moments.length"
        class="timeline"
        :class="{ 'is-refreshing': loading }"
        :aria-busy="loading"
      >
        <section v-for="day in days" :key="day.key" class="moment-day">
          <h2 class="day-label">
            <span class="day-number">{{ day.day }}</span>
            <span class="day-month">{{ day.month }}</span>
            <span v-if="day.note" class="day-note">{{ day.note }}</span>
          </h2>

          <div class="day-moments">
            <div v-for="moment in day.moments" :key="moment.id" class="moment-item">
              <article v-reveal v-tilt="7" class="moment-card liquid-glass">
                <header class="moment-card-head">
                  <time :datetime="moment.published_at">
                    {{ timeOf(moment.published_at) }}
                  </time>
                  <span v-if="moment.images.length" class="moment-image-count">
                    {{ moment.images.length }} 张图片
                  </span>
                </header>

                <p v-if="moment.content" class="moment-content">
                  {{ moment.content }}
                </p>

                <div
                  v-if="moment.images.length"
                  class="moment-images"
                  :class="`moment-images--${Math.min(moment.images.length, 5)}`"
                >
                  <a
                    v-for="(image, index) in moment.images"
                    :key="image.id"
                    class="moment-image"
                    :href="image.url"
                    :aria-label="`查看第 ${index + 1} 张图片`"
                    @click="openImage($event, moment, index)"
                  >
                    <img
                      :src="mediaUrl(image.url, moment.images.length < 4 ? 1000 : 600)"
                      alt=""
                      loading="lazy"
                      decoding="async"
                    />
                  </a>
                </div>
              </article>
            </div>
          </div>
        </section>
      </div>

      <ListPager
        :page="page"
        :total-pages="totalPages"
        label="动态分页"
        @change="goToPage"
      />
    </div>

    <PhotoViewer
      v-model:index="viewer.index"
      :photos="viewer.photos"
      :origin="viewer.origin"
    />
  </section>
</template>

<script setup>
import { computed, ref, shallowReactive, watch } from 'vue'
import { listMoments } from '../../api/moments.js'
import PhotoViewer from '../../components/community/PhotoViewer.vue'
import ListPager from '../../components/ListPager.vue'
import LoadError from '../../components/LoadError.vue'
import { usePagedList } from '../../composables/usePagedList.js'
import { useScrollMemory } from '../../composables/useScrollMemory.js'
import { useAuthStore } from '../../stores/auth.js'
import { formatDate, formatDateTime } from '../../utils/date.js'
import { mediaUrl } from '../../utils/media.js'

const WEEKDAYS = ['周日', '周一', '周二', '周三', '周四', '周五', '周六']

const authStore = useAuthStore()
const isAdmin = computed(() => authStore.isAdmin)

const scroller = ref(null)
const {
  items: moments,
  page,
  totalPages,
  loading,
  loaded,
  error,
  reload,
  goToPage
} = usePagedList(listMoments, {
  fallbackError: '动态加载失败，请稍后再试'
})
const { restore } = useScrollMemory(scroller)
const viewer = shallowReactive({ index: -1, photos: [], origin: null })

// 同一天的动态归到一个日期下面，顺序保持接口返回的样子。
const days = computed(() => {
  const groups = []
  for (const moment of moments.value) {
    const key = formatDate(moment.published_at) || `unknown-${moment.id}`
    if (groups.at(-1)?.key !== key) {
      groups.push({ key, ...describeDay(moment.published_at), moments: [] })
    }
    groups.at(-1).moments.push(moment)
  }
  return groups
})

function describeDay(value) {
  const key = formatDate(value)
  if (!key) return { day: '–', month: '', note: '' }
  const date = new Date(value)
  const yesterday = new Date()
  yesterday.setDate(yesterday.getDate() - 1)
  let note = WEEKDAYS[date.getDay()]
  if (key === formatDate(new Date())) note = '今天'
  else if (key === formatDate(yesterday)) note = '昨天'
  return {
    day: key.slice(-2),
    month: `${date.getFullYear()} 年 ${date.getMonth() + 1} 月`,
    note
  }
}

function timeOf(value) {
  return formatDateTime(value).split(' ')[1] || ''
}

/** 普通点击在页面内看大图；按住 Ctrl、Shift 等仍按链接在新标签页打开。 */
function openImage(event, moment, index) {
  if (event.ctrlKey || event.metaKey || event.shiftKey || event.altKey) return
  event.preventDefault()
  viewer.photos = moment.images
  viewer.origin = event.currentTarget.getBoundingClientRect()
  viewer.index = index
}

watch(loading, (value) => {
  if (!value && !error.value) restore()
})
</script>

<style scoped>
.moments-page {
  height: 100%;
  overflow-y: auto;
  padding: 36px 48px;
}
.moments-inner {
  display: flex;
  flex-direction: column;
  gap: 26px;
  width: 100%;
  max-width: 1040px;
  margin: 0 auto;
}
.moments-head {
  color: #fff;
}
.moments-kicker {
  margin: 0 0 10px;
  color: rgba(255, 255, 255, 0.68);
  font-size: 11px;
  letter-spacing: 3px;
}
.moments-head h1 {
  margin: 0 0 10px;
  font-size: 34px;
}
.moments-lead {
  margin: 0;
  color: rgba(255, 255, 255, 0.82);
  font-size: 14px;
  line-height: 1.7;
}
.moments-loading {
  position: absolute;
  width: 1px;
  height: 1px;
  margin: 0;
  overflow: hidden;
  clip-path: inset(50%);
}
.moments-empty {
  display: flex;
  flex-direction: column;
  gap: 5px;
  padding: 24px 26px;
  border-radius: 20px;
  color: var(--glass-text);
  font-size: 14px;
  line-height: 1.7;
}
.moments-empty strong {
  color: #12263f;
  font-size: 20px;
}
.moments-empty-link {
  align-self: flex-start;
  margin-top: 8px;
  color: var(--glass-link);
  font-size: 13px;
  text-decoration: none;
}
.moments-empty-link:hover {
  text-decoration: underline;
}

/* 时间线：左侧日期，中间一条发光的线，右侧卡片。 */
.timeline {
  --date-width: 118px;
  --line-gap: 38px;
  position: relative;
  display: flex;
  flex-direction: column;
  gap: 28px;
}
.timeline::before,
.timeline::after {
  position: absolute;
  top: 14px;
  bottom: 0;
  left: calc(var(--date-width) + var(--line-gap) / 2 - 1px);
  width: 2px;
  border-radius: 2px;
  content: '';
}
.timeline::before {
  background: linear-gradient(rgba(255, 255, 255, 0.42), rgba(255, 255, 255, 0.1));
}
/* 亮的一段随滚动向下延伸；不支持滚动动画的浏览器直接显示整条。 */
.timeline::after {
  background: linear-gradient(#7dd3fc, #a78bfa 55%, #f0abfc);
  box-shadow: 0 0 14px rgba(125, 211, 252, 0.8);
  transform-origin: top;
}
@supports (animation-timeline: scroll()) {
  .timeline::after {
    animation: line-grow linear both;
    animation-timeline: scroll(nearest);
  }
}
@keyframes line-grow {
  from {
    transform: scaleY(0.08);
  }
}
.moment-day {
  position: relative;
  z-index: 1;
  display: grid;
  grid-template-columns: var(--date-width) minmax(0, 1fr);
  column-gap: var(--line-gap);
}
/* 滚动时日期停在顶部，直到这一天的内容结束。 */
.day-label {
  position: sticky;
  top: 0;
  align-self: start;
  display: flex;
  flex-direction: column;
  align-items: flex-end;
  margin: 0;
  color: #fff;
  letter-spacing: 0;
  text-shadow: 0 2px 14px rgba(4, 12, 28, 0.6);
}
.day-number {
  font-size: 42px;
  font-variant-numeric: tabular-nums;
  line-height: 1.05;
}
.day-month {
  color: rgba(255, 255, 255, 0.86);
  font-size: 12px;
  font-weight: 500;
}
.day-note {
  margin-top: 8px;
  padding: 2px 10px;
  border: 1px solid rgba(255, 255, 255, 0.36);
  border-radius: 999px;
  background: rgba(10, 22, 46, 0.42);
  font-size: 11px;
  font-weight: 500;
  line-height: 1.6;
  text-shadow: none;
}
.day-moments,
.moment-day > .moment-item {
  grid-column: 2;
  min-width: 0;
}
.day-moments {
  display: flex;
  flex-direction: column;
  gap: 18px;
}
.moment-item {
  position: relative;
}
/* 线上的节点。 */
.moment-item::before {
  position: absolute;
  top: 21px;
  left: calc(var(--line-gap) / -2 - 7px);
  width: 14px;
  height: 14px;
  box-sizing: border-box;
  border: 3px solid #fff;
  border-radius: 50%;
  background: #38bdf8;
  box-shadow:
    0 0 0 5px rgba(125, 211, 252, 0.22),
    0 0 20px rgba(125, 211, 252, 0.95);
  content: '';
  transition: scale 0.4s var(--ease-spring);
}
.moment-item:hover::before {
  scale: 1.35;
}
.moment-card {
  padding: 20px 24px 24px;
  border-radius: 24px;
  color: var(--glass-text);
}
.timeline.is-refreshing .moment-card {
  opacity: 0.6;
}
.moment-skeleton {
  height: 210px;
  box-sizing: border-box;
  border: 1px solid rgba(255, 255, 255, 0.22);
  background: rgba(255, 255, 255, 0.16);
}
.moment-card-head {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: 10px;
  margin-bottom: 10px;
  color: var(--glass-muted);
  font-size: 12px;
}
.moment-card-head time {
  font-size: 13px;
  letter-spacing: 1px;
}
.moment-content {
  margin: 0;
  color: var(--glass-text);
  font-size: 15px;
  line-height: 1.8;
  overflow-wrap: anywhere;
  white-space: pre-wrap;
}
.moment-content + .moment-images {
  margin-top: 16px;
}
.moment-images {
  display: grid;
  gap: 8px;
}
.moment-images--1 .moment-image {
  aspect-ratio: 2 / 1;
}
.moment-images--2,
.moment-images--4 {
  grid-template-columns: repeat(2, minmax(0, 1fr));
}
.moment-images--4 .moment-image {
  aspect-ratio: 16 / 9;
}
/* 三张：左边一张大图，右边两张小图。 */
.moment-images--3 {
  grid-template-columns: minmax(0, 2fr) minmax(0, 1fr);
  grid-template-rows: repeat(2, minmax(0, 1fr));
  aspect-ratio: 2 / 1;
}
.moment-images--3 .moment-image {
  aspect-ratio: auto;
}
.moment-images--3 .moment-image:first-child {
  grid-row: span 2;
}
.moment-images--5 {
  grid-template-columns: repeat(3, minmax(0, 1fr));
}
.moment-image {
  position: relative;
  display: block;
  min-height: 0;
  aspect-ratio: 4 / 3;
  overflow: hidden;
  border-radius: 14px;
  background: rgba(255, 255, 255, 0.4);
  cursor: zoom-in;
}
.moment-image img {
  display: block;
  width: 100%;
  height: 100%;
  object-fit: cover;
  transition: transform 0.8s var(--ease-out);
}
.moment-image::after {
  position: absolute;
  inset: 0;
  border-radius: inherit;
  background: linear-gradient(rgba(125, 211, 252, 0.1), rgba(76, 29, 149, 0.28));
  box-shadow: inset 0 0 0 2px rgba(255, 255, 255, 0.7);
  content: '';
  opacity: 0;
  transition: opacity 0.35s ease;
}
.moment-image:focus-visible {
  outline: 3px solid #1d4ed8;
  outline-offset: 2px;
}
.moment-image:hover img {
  transform: scale(1.06);
}
.moment-image:hover::after {
  opacity: 1;
}
@media (max-width: 900px) {
  .moments-page {
    padding: 20px;
  }
  .moments-empty-link {
    display: inline-flex;
    align-items: center;
    min-height: 44px;
  }
}
@media (max-width: 760px) {
  .timeline {
    gap: 24px;
  }
  .timeline::before,
  .timeline::after {
    left: 5px;
  }
  .moment-day {
    display: flex;
    flex-direction: column;
    gap: 14px;
    padding-left: 24px;
  }
  .day-label {
    position: static;
    flex-direction: row;
    align-items: baseline;
    gap: 8px;
  }
  .day-number {
    font-size: 30px;
  }
  .day-note {
    margin-top: 0;
  }
  .moment-item::before {
    left: -25px;
  }
  .moment-card {
    padding: 16px 16px 18px;
    border-radius: 20px;
  }
  .moment-images {
    gap: 6px;
  }
  .moment-image {
    border-radius: 11px;
  }
  .moment-images--1 .moment-image {
    aspect-ratio: 16 / 10;
  }
  .moment-images--4 .moment-image {
    aspect-ratio: 4 / 3;
  }
  .moment-images--5 .moment-image {
    aspect-ratio: 1;
  }
}
@media (prefers-reduced-motion: reduce) {
  .timeline::after {
    animation: none;
  }
  .moment-item::before,
  .moment-image img,
  .moment-image::after {
    transition: none;
  }
  .moment-item:hover::before {
    scale: 1;
  }
  .moment-image:hover img {
    transform: none;
  }
}
</style>

<template>
  <section ref="scroller" class="page">
    <div class="page-inner moments-inner">
      <PageHeader title="动态" lead="一些日常记录和随手拍。" />

      <LoadError
        v-if="error"
        :message="error"
        :busy="loading"
        @retry="reload()"
      />
      <div v-else-if="loading && !loaded">
        <p class="visually-hidden" role="status">正在翻看动态……</p>
        <div v-for="n in 3" :key="n" class="moment-day" aria-hidden="true">
          <div class="day-label">
            <i class="skeleton" style="width: 40px; height: 32px"></i>
            <i class="skeleton" style="width: 80px; height: 13px"></i>
          </div>
          <div class="card day-moments moment">
            <i class="skeleton" style="width: 40px; height: 13px"></i>
            <i class="skeleton moment-text" style="width: 62%; height: 18px"></i>
            <i v-if="n !== 2" class="skeleton moment-images moment-images-skeleton"></i>
          </div>
        </div>
      </div>
      <EmptyState
        v-else-if="loaded && !moments.length"
        title="还没有动态"
        text="第一条动态发布后会出现在这里。"
      >
        <RouterLink v-if="isAdmin" to="/admin/moments" class="btn btn-secondary">
          去后台发布动态
        </RouterLink>
      </EmptyState>

      <div
        v-else-if="moments.length"
        class="diary"
        :class="{ 'is-refreshing': loading }"
        :aria-busy="loading"
      >
        <section v-for="day in days" :key="day.key" class="moment-day">
          <h2 class="day-label">
            <span class="day-number">{{ day.day }}</span>
            <span class="day-rest">
              <span>{{ day.month }}</span>
              <span v-if="day.note">{{ day.note }}</span>
            </span>
          </h2>

          <div class="card day-moments">
            <article v-for="moment in day.moments" :key="moment.id" v-reveal class="moment">
              <time class="meta" :datetime="moment.published_at">
                {{ timeOf(moment.published_at) }}
              </time>
              <p v-if="moment.content" class="moment-text">{{ moment.content }}</p>
              <div
                v-if="moment.images.length"
                v-tilt
                class="moment-images"
                :class="mosaicClass(moment.images.length)"
              >
                <a
                  v-for="(image, index) in moment.images"
                  :key="image.id"
                  class="moment-image"
                  :href="image.url"
                  :aria-label="`查看第 ${index + 1} 张图片`"
                  @click="openImage($event, moment, index)"
                >
                  <AppIcon v-if="brokenImages.has(image.id)" name="photo" :size="24" />
                  <img
                    v-else
                    alt=""
                    loading="lazy"
                    decoding="async"
                    v-bind="mediaImage(image.url, moment.images.length < 4 ? LARGE : SMALL)"
                    @error="brokenImages.add(image.id)"
                  />
                </a>
              </div>
            </article>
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
import { computed, reactive, ref, shallowReactive, watch } from 'vue'
import { listMoments } from '../../api/moments.js'
import PhotoViewer from '../../components/community/PhotoViewer.vue'
import ListPager from '../../components/ListPager.vue'
import LoadError from '../../components/LoadError.vue'
import AppIcon from '../../components/ui/AppIcon.vue'
import EmptyState from '../../components/ui/EmptyState.vue'
import PageHeader from '../../components/ui/PageHeader.vue'
import { usePagedList } from '../../composables/usePagedList.js'
import { useScrollMemory } from '../../composables/useScrollMemory.js'
import { useAuthStore } from '../../stores/auth.js'
import { formatDate, formatDateTime } from '../../utils/date.js'
import { mediaImage } from '../../utils/media.js'

// 三张以内占得宽，四张起是小方格。
const LARGE = { desktop: 760, phone: 90 }
const SMALL = { desktop: 400, phone: 45 }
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
const brokenImages = reactive(new Set())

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

/** 每行三张；除不尽时开头几张放大补满，最后一行总是满的。 */
function mosaicClass(count) {
  if (count === 3) return 'is-trio'
  return count === 4 ? 'lead-4' : `lead-${count % 3}`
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
.moments-inner {
  max-width: 880px;
}
.diary {
  transition: opacity var(--dur-2) ease;
}
.diary.is-refreshing {
  opacity: 0.55;
}
.moment-day {
  display: grid;
  grid-template-columns: 112px minmax(0, 1fr);
  gap: var(--sp-5);
}
.moment-day + .moment-day {
  margin-top: var(--sp-6);
}
.day-moments {
  min-width: 0;
  padding: var(--sp-5);
}
/* 滚动时日期停在顶部，直到这一天的内容结束。 */
.day-label {
  position: sticky;
  top: 0;
  display: flex;
  flex-direction: column;
  align-self: start;
  gap: var(--sp-2);
  padding-top: var(--sp-5);
  text-shadow: var(--sky-shadow);
}
.day-number {
  font-size: var(--fs-2xl);
  font-variant-numeric: tabular-nums;
  line-height: 1;
}
.day-rest {
  display: flex;
  flex-direction: column;
  color: var(--text-1);
  font-size: var(--fs-sm);
  font-weight: var(--fw-regular);
  line-height: var(--lh-ui);
}
.moment + .moment {
  margin-top: var(--sp-5);
  padding-top: var(--sp-5);
  border-top: 1px solid var(--line);
}
.moment-text {
  margin-top: var(--sp-1);
  font-size: var(--fs-md);
  line-height: var(--lh-body);
  overflow-wrap: anywhere;
  white-space: pre-wrap;
}
/* 图片拼成一整块，只有外框是圆角；倾斜时也作为一整块。 */
.moment-images {
  position: relative;
  display: grid;
  grid-template-columns: repeat(6, minmax(0, 1fr));
  gap: var(--sp-1);
  margin-top: var(--sp-4);
  overflow: hidden;
  border-radius: var(--r-md);
}
.moment-images[data-tilt] {
  box-shadow: 0 20px 40px rgba(4, 7, 20, calc(var(--tilt-light) * 0.5));
}
.moment-images-skeleton {
  aspect-ratio: 3 / 2;
}
.moment-image {
  display: grid;
  grid-column: span 2;
  min-width: 0;
  min-height: 0;
  aspect-ratio: 1;
  overflow: hidden;
  place-items: center;
  background: var(--surface-2);
  color: var(--text-3);
  cursor: zoom-in;
}
.moment-image:focus-visible {
  outline-offset: -2px;
}
.moment-image img {
  width: 100%;
  height: 100%;
  min-height: 0;
  object-fit: cover;
  transition: transform var(--dur-3) var(--ease);
}
.moment-image:hover img {
  transform: scale(1.03);
}
.lead-1 > :first-child {
  grid-column: 1 / -1;
  aspect-ratio: 2 / 1;
}
.lead-1 > :only-child {
  aspect-ratio: 3 / 2;
}
.lead-2 > :nth-child(-n + 2),
.lead-4 > .moment-image {
  grid-column: span 3;
  aspect-ratio: 4 / 3;
}
/* 三张：左边一张大图，右边两张小图，都是方形。 */
.is-trio {
  grid-template-rows: repeat(2, minmax(0, 1fr));
  aspect-ratio: 3 / 2;
}
.is-trio > .moment-image {
  aspect-ratio: auto;
}
.is-trio > :first-child {
  grid-row: span 2;
  grid-column: span 4;
}
@media (max-width: 700px) {
  .moment-day {
    grid-template-columns: minmax(0, 1fr);
    gap: var(--sp-3);
  }
  .day-label {
    position: static;
    flex-direction: row;
    align-items: baseline;
    gap: var(--sp-3);
    padding-top: 0;
  }
  .day-moments {
    padding: var(--sp-4);
  }
  .day-number {
    font-size: var(--fs-xl);
  }
  .day-rest {
    flex-direction: row;
    gap: var(--sp-2);
  }
}
@media (prefers-reduced-motion: reduce) {
  .diary,
  .moment-image img {
    transition: none;
  }
  .moment-image:hover img {
    transform: none;
  }
}
</style>

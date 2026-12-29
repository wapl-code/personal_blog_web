<template>
  <div class="admin-page overview">
    <header class="admin-toolbar">
      <div>
        <h2>你好，{{ authStore.user?.display_name || '管理员' }}</h2>
        <p class="hello-meta">
          {{ authStore.user?.email }} · 管理员<template v-if="data">
            · 共 {{ data.users }} 位注册用户</template>
        </p>
      </div>
      <div class="hello-actions">
        <RouterLink class="btn btn-secondary" :to="{ name: 'admin-moment-new' }">
          发动态
        </RouterLink>
        <RouterLink class="btn btn-primary" :to="{ name: 'admin-post-new' }">
          <AppIcon name="plus" :size="16" />
          写文章
        </RouterLink>
      </div>
    </header>

    <LoadError v-if="error" :message="error" :busy="loading" @retry="load" />

    <template v-if="data || !error">
      <p v-if="!data" class="visually-hidden" role="status">正在读取概览……</p>
      <nav class="stats" aria-label="内容统计">
        <RouterLink v-for="item in stats" :key="item.label" class="stat" :to="item.to">
          <span class="stat-label">{{ item.label }}</span>
          <strong v-if="data">{{ item.value }}</strong>
          <span v-else class="skeleton stat-skeleton"></span>
          <span
            v-if="data"
            :class="item.attention ? 'badge is-accent' : 'stat-note'"
          >{{ item.note }}</span>
        </RouterLink>
      </nav>

      <div class="todo">
        <section>
          <header class="section-head">
            <h2>待审核留言</h2>
            <RouterLink class="text-link" :to="{ name: 'admin-guestbook' }">
              全部留言
              <AppIcon name="arrow-right" :size="16" />
            </RouterLink>
          </header>
          <div v-if="!data" class="admin-list">
            <div v-for="n in 3" :key="n" class="todo-row">
              <span class="skeleton sk-line"></span>
            </div>
          </div>
          <ul v-else-if="data.recent_pending.length" class="admin-list todo-list">
            <li v-for="item in data.recent_pending" :key="item.id">
              <RouterLink class="todo-row" :to="{ name: 'admin-guestbook' }">
                <span class="clamp-2">{{ item.excerpt }}</span>
                <span class="meta">
                  <span>{{ item.author_name }}</span>
                  <time :datetime="item.created_at">{{ formatDateTime(item.created_at) }}</time>
                </span>
              </RouterLink>
            </li>
          </ul>
          <p v-else class="todo-empty">没有等待处理的留言。</p>
        </section>

        <section>
          <header class="section-head">
            <h2>没写完的草稿</h2>
            <RouterLink class="text-link" :to="{ name: 'admin-posts' }">
              全部文章
              <AppIcon name="arrow-right" :size="16" />
            </RouterLink>
          </header>
          <div v-if="!data" class="admin-list">
            <div v-for="n in 3" :key="n" class="todo-row">
              <span class="skeleton sk-line"></span>
            </div>
          </div>
          <ul v-else-if="data.recent_drafts.length" class="admin-list todo-list">
            <li v-for="item in data.recent_drafts" :key="item.id">
              <RouterLink
                class="todo-row"
                :to="{ name: 'admin-post-edit', params: { id: item.id } }"
              >
                <span class="clamp-2">{{ item.title }}</span>
                <span class="meta">
                  <time :datetime="item.updated_at">
                    更新于 {{ formatDateTime(item.updated_at) }}
                  </time>
                </span>
              </RouterLink>
            </li>
          </ul>
          <p v-else class="todo-empty">没有草稿，都发布了。</p>
        </section>
      </div>
    </template>
  </div>
</template>

<script setup>
import { computed, onMounted, ref } from 'vue'
import { getAdminOverview } from '../../api/admin.js'
import LoadError from '../../components/LoadError.vue'
import AppIcon from '../../components/ui/AppIcon.vue'
import { useAuthStore } from '../../stores/auth.js'
import { formatDateTime } from '../../utils/date.js'
import { formatBytes } from '../../utils/format.js'

const authStore = useAuthStore()
const data = ref(null)
const loading = ref(false)
const error = ref('')

const drafts = (count) => (count.draft ? `${count.draft} 份草稿` : '全部已发布')

const stats = computed(() => {
  const value = data.value
  const pending = value?.guestbook.pending || 0
  return [
    {
      label: '文章',
      to: '/admin/posts',
      value: value?.posts.published,
      note: value && drafts(value.posts)
    },
    {
      label: '项目',
      to: '/admin/projects',
      value: value?.projects.published,
      note: value && drafts(value.projects)
    },
    { label: '动态', to: '/admin/moments', value: value?.moments, note: '条记录' },
    {
      label: '图片',
      to: '/admin/media',
      value: value?.media.count,
      note: value && `占用 ${formatBytes(value.media.bytes)}`
    },
    {
      label: '留言',
      to: '/admin/guestbook',
      value: value?.guestbook.approved,
      note: pending ? `${pending} 条待审核` : '全部已处理',
      attention: pending > 0
    }
  ]
})

async function load() {
  loading.value = true
  try {
    data.value = await getAdminOverview()
    error.value = ''
  } catch (exception) {
    error.value = exception?.message || '概览加载失败，请稍后再试'
  } finally {
    loading.value = false
  }
}

onMounted(load)
</script>

<style scoped>
.overview {
  gap: var(--sp-6);
}
.admin-toolbar h2 {
  font-size: var(--fs-lg);
}
.hello-meta {
  margin-top: var(--sp-1);
  color: var(--text-3);
  font-size: var(--fs-sm);
  overflow-wrap: anywhere;
}
.admin-toolbar > :first-child {
  min-width: 0;
  overflow-wrap: anywhere;
}
.hello-actions {
  display: flex;
  gap: var(--sp-2);
}
.stats {
  display: grid;
  grid-template-columns: repeat(5, minmax(0, 1fr));
  border-block: 1px solid var(--line);
}
.stat {
  display: flex;
  flex-direction: column;
  align-items: flex-start;
  gap: var(--sp-1);
  padding: var(--sp-4) var(--sp-5);
  color: inherit;
  text-decoration: none;
  transition: background var(--dur-1) ease;
}
.stat + .stat {
  border-left: 1px solid var(--line);
}
.stat:hover {
  background: var(--surface-1);
}
.stat:focus-visible {
  outline-offset: -2px;
}
.stat-label {
  color: var(--text-2);
  font-size: var(--fs-sm);
}
.stat strong {
  font-size: var(--fs-xl);
  line-height: var(--lh-tight);
  font-variant-numeric: tabular-nums;
}
.stat-note {
  color: var(--text-3);
  font-size: var(--fs-xs);
  line-height: 1.6;
}
.stat-skeleton {
  width: 56px;
  height: 56px;
}
.todo {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: var(--sp-6) var(--sp-7);
}
.todo-list {
  margin: 0;
  padding: 0;
  list-style: none;
}
.todo-row {
  display: flex;
  flex-direction: column;
  gap: 2px;
  min-height: 44px;
  padding: var(--sp-3) 0;
  border-bottom: 1px solid var(--line);
  color: inherit;
  text-decoration: none;
}
.todo-row > .clamp-2 {
  line-height: 1.6;
  transition: color var(--dur-1) ease;
}
.todo-row:hover > .clamp-2 {
  color: #fff;
}
.todo-empty {
  padding: var(--sp-4) 0;
  border-top: 1px solid var(--line);
  color: var(--text-3);
}
@media (max-width: 900px) {
  .todo {
    grid-template-columns: minmax(0, 1fr);
  }
}
@media (max-width: 700px) {
  .stats {
    grid-template-columns: repeat(2, minmax(0, 1fr));
    border-bottom: none;
  }
  .stat {
    padding: var(--sp-3) 0;
    border-bottom: 1px solid var(--line);
  }
  .stat + .stat {
    border-left: none;
  }
  .stat:last-child {
    grid-column: 1 / -1;
  }
}
@media (prefers-reduced-motion: reduce) {
  .stat,
  .todo-row > .clamp-2 {
    transition: none;
  }
}
</style>

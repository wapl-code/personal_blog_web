<template>
  <div class="admin-page">
    <div class="admin-toolbar">
      <div class="user-tools">
        <div class="user-search">
          <AppIcon name="search" />
          <input
            v-model="keyword"
            class="input"
            type="search"
            maxlength="100"
            placeholder="搜索邮箱或昵称"
            aria-label="搜索用户"
          />
        </div>
        <div class="segmented" role="group" aria-label="用户状态筛选">
          <button
            v-for="option in STATUS_OPTIONS"
            :key="option.value"
            type="button"
            :aria-pressed="filters.status === option.value"
            @click="setFilters({ status: option.value })"
          >
            {{ option.label }}
          </button>
        </div>
        <p class="admin-count" role="status">{{ loaded && !error ? `共 ${total} 人` : '' }}</p>
      </div>
    </div>

    <ActionError :message="actionError" @dismiss="actionError = ''" />

    <LoadError v-if="error" :message="error" :busy="loading" @retry="reload()" />
    <div v-else-if="loading && !loaded" class="admin-list" role="status">
      <span class="visually-hidden">正在加载用户……</span>
      <div v-for="n in 6" :key="n" class="admin-row">
        <div class="admin-row-main">
          <span class="skeleton sk-line" style="max-width: 180px"></span>
          <span class="skeleton sk-line" style="max-width: 260px"></span>
        </div>
      </div>
    </div>
    <EmptyState
      v-else-if="!users.length"
      title="没有符合条件的用户"
      text="换个关键词，或者看看全部用户。"
    />

    <div v-else class="admin-list" :aria-busy="loading">
      <article v-for="user in users" :key="user.id" class="admin-row">
        <div class="user-main">
          <InitialAvatar :name="user.display_name" :src="user.avatar_url || ''" />
          <div class="admin-row-main">
            <div class="admin-row-head">
              <h2 class="clamp-1">{{ user.display_name || '未命名' }}</h2>
              <span v-if="user.role === 'admin'" class="badge is-accent">管理员</span>
              <span v-if="!user.is_active" class="badge">已停用</span>
            </div>
            <p class="admin-row-text user-email">{{ user.email }}</p>
          </div>
        </div>
        <div class="admin-row-dates">
          <span>注册于 {{ formatDate(user.created_at) }}</span>
          <span>{{ user.message_count }} 条留言</span>
        </div>
        <div class="admin-row-actions">
          <button
            v-if="user.role !== 'admin'"
            type="button"
            class="btn btn-sm"
            :class="user.is_active ? 'is-quiet-danger' : 'btn-secondary'"
            :disabled="busyId === user.id"
            :aria-label="`${user.is_active ? '停用' : '启用'} ${user.email}`"
            @click="toggle(user)"
          >
            {{ busyId === user.id ? '处理中…' : user.is_active ? '停用' : '启用' }}
          </button>
        </div>
      </article>
    </div>

    <ListPager
      v-if="loaded && !error"
      :page="page"
      :total-pages="totalPages"
      :disabled="loading"
      label="用户分页"
      @change="goToPage"
    />
  </div>
</template>

<script setup>
import { onBeforeUnmount, ref, watch } from 'vue'
import { errorMessage } from '../../api/http.js'
import { listUsers, setUserActive } from '../../api/users.js'
import ListPager from '../../components/ListPager.vue'
import LoadError from '../../components/LoadError.vue'
import AppIcon from '../../components/ui/AppIcon.vue'
import EmptyState from '../../components/ui/EmptyState.vue'
import InitialAvatar from '../../components/ui/InitialAvatar.vue'
import { usePagedList } from '../../composables/usePagedList.js'
import { formatDate } from '../../utils/date.js'
import ActionError from './ActionError.vue'

const STATUS_OPTIONS = [
  { label: '全部', value: '' },
  { label: '正常', value: 'active' },
  { label: '已停用', value: 'disabled' }
]
const SEARCH_DELAY = 300

const {
  items: users,
  total,
  page,
  totalPages,
  filters,
  loading,
  loaded,
  error,
  reload,
  goToPage,
  setFilters
} = usePagedList(
  ({ q, status, ...paging }) =>
    listUsers({
      ...paging,
      q: q.slice(0, 100),
      status: ['active', 'disabled'].includes(status) ? status : ''
    }),
  { pageSize: 20, fallbackError: '用户加载失败，请稍后再试', filterKeys: ['q', 'status'] }
)

const actionError = ref('')
const busyId = ref(null)
const keyword = ref(filters.value.q)
let searchTimer = null

watch(keyword, (value) => {
  clearTimeout(searchTimer)
  searchTimer = setTimeout(() => {
    if (value.trim() !== filters.value.q) setFilters({ q: value.trim() }, { replace: true })
  }, SEARCH_DELAY)
})
// 浏览器前进后退时让输入框跟随地址。
watch(
  () => filters.value.q,
  (q) => {
    if (q !== keyword.value.trim()) keyword.value = q
  }
)
onBeforeUnmount(() => clearTimeout(searchTimer))

async function toggle(user) {
  const question = `确定停用 ${user.email} 吗？\n\n对方会立即退出登录，并且无法再登录；已发布的留言会保留。`
  if (user.is_active && !window.confirm(question)) return
  busyId.value = user.id
  actionError.value = ''
  try {
    await setUserActive(user.id, !user.is_active)
    await reload({ silent: true })
  } catch (exception) {
    actionError.value = errorMessage(exception, '操作失败，请稍后再试')
  } finally {
    busyId.value = null
  }
}
</script>

<style scoped>
.user-tools {
  display: flex;
  flex: 1;
  flex-wrap: wrap;
  align-items: center;
  gap: var(--sp-3) var(--sp-4);
}
.user-search {
  position: relative;
  flex: 0 1 280px;
  min-width: 0;
}
.user-search .app-icon {
  position: absolute;
  top: 13px;
  left: 14px;
  color: var(--text-3);
  pointer-events: none;
}
.user-search .input {
  padding-left: 42px;
}
.user-main {
  --avatar-size: 36px;
  display: flex;
  align-items: center;
  gap: var(--sp-3);
  min-width: 0;
}
.user-email {
  overflow-wrap: anywhere;
}
/* 管理员没有操作按钮，占住位置让日期对齐。 */
.admin-row-actions {
  justify-content: flex-end;
  min-width: 64px;
}
@media (max-width: 700px) {
  .user-search {
    flex: 1 0 100%;
  }
  /* 名字和邮箱占满整行，日期和按钮在下一行。 */
  .admin-page .admin-list .admin-row {
    grid-template-columns: minmax(0, 1fr) auto;
  }
  .admin-page .user-main {
    grid-column: 1 / -1;
  }
  .admin-page .admin-row .admin-row-dates {
    grid-row: 2;
    grid-column: 1;
    padding-left: calc(var(--avatar-size, 36px) + var(--sp-3));
  }
  .admin-page .admin-row .admin-row-actions {
    grid-row: 2;
    grid-column: 2;
    margin: 0;
  }
}
</style>

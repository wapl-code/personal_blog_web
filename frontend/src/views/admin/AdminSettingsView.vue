<template>
  <div class="admin-page">
    <LoadError v-if="loadError" :message="loadError" :busy="loading" @retry="load" />
    <div v-else-if="loading" role="status">
      <span class="visually-hidden">正在加载站点设置……</span>
      <div v-for="n in 3" :key="n" class="settings-section">
        <span class="skeleton settings-skeleton-title"></span>
        <div class="settings-fields">
          <span class="skeleton sk-field"></span>
          <span class="skeleton sk-field"></span>
        </div>
      </div>
    </div>

    <form v-else @submit.prevent="save">
      <div class="editor-bar">
        <div class="editor-bar-row">
          <RouterLink to="/" target="_blank" class="text-link">
            查看站点
            <AppIcon name="external" :size="16" />
          </RouterLink>
          <ActionButton
            type="submit"
            label="保存设置"
            busy-label="保存中…"
            done-label="已保存"
            :busy="saving"
            :success="saveMessage"
          />
        </div>
        <p v-if="saveError" class="notice is-error" role="alert">{{ saveError }}</p>
        <p v-else class="visually-hidden" role="status">{{ saveMessage }}</p>
      </div>

      <section class="settings-section">
        <header>
          <h2>基本信息</h2>
          <p class="field-hint">侧栏标题和浏览器标签页使用这里的名称。</p>
        </header>
        <div class="settings-fields">
          <div class="field">
            <label class="field-label" for="site-title">站点标题</label>
            <input id="site-title" v-model="form.title" class="input" type="text" maxlength="100" required />
          </div>

          <div class="field">
            <label class="field-label" for="site-subtitle">副标题</label>
            <input id="site-subtitle" v-model="form.subtitle" class="input" type="text" maxlength="150" />
          </div>
        </div>
      </section>

      <section class="settings-section">
        <header>
          <h2>资料卡</h2>
          <p class="field-hint">显示在首页和关于页。</p>
        </header>
        <div class="settings-fields">
          <div class="field">
            <label class="field-label" for="site-name">显示名称</label>
            <input id="site-name" v-model="form.display_name" class="input" type="text" maxlength="80" required />
          </div>

          <div class="field">
            <label class="field-label" for="site-bio">签名 / 简介</label>
            <input id="site-bio" v-model="form.bio" class="input" type="text" maxlength="200" />
          </div>

          <div class="field">
            <label class="field-label" for="site-avatar">头像</label>
            <div class="avatar-row">
              <img
                v-if="form.avatar_url && !avatarFailed"
                :src="form.avatar_url"
                alt="头像预览"
                @error="avatarFailed = true"
              />
              <InitialAvatar v-else :name="form.display_name" />
              <input
                id="site-avatar"
                v-model="form.avatar_url"
                class="input"
                type="text"
                maxlength="500"
                placeholder="/avatar.jpg 或从图库选择"
              />
              <button type="button" class="btn btn-secondary" @click="avatarPickerOpen = true">
                从图库选择
              </button>
            </div>
            <p v-if="form.avatar_url && avatarFailed" class="field-error">
              头像无法预览，请检查地址。
            </p>
          </div>
        </div>
      </section>

      <section class="settings-section">
        <header>
          <h2>社交链接</h2>
          <p class="field-hint">显示在首页资料卡和关于页。链接留空时，首页会显示为不可点击的占位按钮。</p>
        </header>
        <div class="settings-fields">
          <div v-if="form.social_links.length" class="link-rows">
            <div v-for="(item, index) in form.social_links" :key="`social_links-${index}`" class="link-row">
              <input
                v-model="item.label"
                class="input"
                type="text"
                maxlength="60"
                placeholder="名称，例如 GitHub"
                :aria-label="`社交链接 ${index + 1} 名称`"
              />
              <input
                v-model="item.url"
                class="input"
                type="text"
                maxlength="500"
                placeholder="https://..."
                :aria-label="`社交链接 ${index + 1} 地址`"
              />
              <button
                type="button"
                class="icon-btn is-quiet-danger"
                title="移除"
                :aria-label="`移除社交链接 ${index + 1}`"
                @click="form.social_links.splice(index, 1)"
              >
                <AppIcon name="close" :size="16" />
              </button>
            </div>
          </div>
          <button
            type="button"
            class="btn btn-secondary btn-sm add-row"
            :disabled="form.social_links.length >= 12"
            @click="form.social_links.push({ label: '', url: '' })"
          >
            <AppIcon name="plus" :size="16" />
            添加社交链接
          </button>
        </div>
      </section>

      <section class="settings-section">
        <header>
          <h2>关于页面</h2>
          <p class="field-hint">支持 Markdown。关于页会同时使用上面的资料卡信息。</p>
        </header>
        <div class="settings-fields">
          <div class="field">
            <textarea
              v-model="form.about_markdown"
              class="input about-input"
              rows="9"
              maxlength="20000"
              aria-label="关于页面正文"
              placeholder="写一些关于你的介绍……"
            ></textarea>
          </div>
          <RouterLink to="/about" target="_blank" class="text-link add-row">
            预览关于页
            <AppIcon name="external" :size="16" />
          </RouterLink>
        </div>
      </section>

      <section class="settings-section">
        <header>
          <h2>运行时间</h2>
          <p class="field-hint">首页状态栏从这个时间开始计算已运行多久。</p>
        </header>
        <div class="settings-fields">
          <div class="field is-short">
            <label class="field-label" for="site-started">系统运行起始时间</label>
            <input
              id="site-started"
              v-model="form.started_at"
              class="input"
              type="datetime-local"
              step="1"
              required
            />
          </div>
        </div>
      </section>

      <section class="settings-section">
        <header>
          <h2>底部链接</h2>
          <p class="field-hint">用于备案信息或其他站点链接。配置后首页状态栏会优先显示这些链接。</p>
        </header>
        <div class="settings-fields">
          <div v-if="form.footer_links.length" class="link-rows">
            <div v-for="(item, index) in form.footer_links" :key="`footer_links-${index}`" class="link-row">
              <input
                v-model="item.label"
                class="input"
                type="text"
                maxlength="60"
                placeholder="名称，例如 备案信息"
                :aria-label="`底部链接 ${index + 1} 名称`"
              />
              <input
                v-model="item.url"
                class="input"
                type="text"
                maxlength="500"
                placeholder="https://..."
                :aria-label="`底部链接 ${index + 1} 地址`"
              />
              <button
                type="button"
                class="icon-btn is-quiet-danger"
                title="移除"
                :aria-label="`移除底部链接 ${index + 1}`"
                @click="form.footer_links.splice(index, 1)"
              >
                <AppIcon name="close" :size="16" />
              </button>
            </div>
          </div>
          <button
            type="button"
            class="btn btn-secondary btn-sm add-row"
            :disabled="form.footer_links.length >= 8"
            @click="form.footer_links.push({ label: '', url: '' })"
          >
            <AppIcon name="plus" :size="16" />
            添加底部链接
          </button>
        </div>
      </section>

      <section class="settings-section">
        <header>
          <h2>技术状态标签</h2>
          <p class="field-hint">未配置底部链接时显示在首页状态栏右侧。</p>
        </header>
        <div class="settings-fields">
          <div v-if="form.status_badges.length" class="link-rows">
            <div v-for="(item, index) in form.status_badges" :key="`status_badges-${index}`" class="link-row">
              <input
                v-model="item.label"
                class="input"
                type="text"
                maxlength="40"
                placeholder="标签名称"
                :aria-label="`状态标签 ${index + 1} 名称`"
              />
              <select
                v-model="item.tone"
                class="input"
                :aria-label="`状态标签 ${index + 1} 颜色`"
              >
                <option value="vue">绿色</option>
                <option value="api">青色</option>
                <option value="db">蓝色</option>
              </select>
              <button
                type="button"
                class="icon-btn is-quiet-danger"
                title="移除"
                :aria-label="`移除状态标签 ${index + 1}`"
                @click="form.status_badges.splice(index, 1)"
              >
                <AppIcon name="close" :size="16" />
              </button>
            </div>
          </div>
          <button
            type="button"
            class="btn btn-secondary btn-sm add-row"
            :disabled="form.status_badges.length >= 8"
            @click="form.status_badges.push({ label: '新标签', tone: 'vue' })"
          >
            <AppIcon name="plus" :size="16" />
            添加状态标签
          </button>
        </div>
      </section>
    </form>

    <MediaPicker
      :open="avatarPickerOpen"
      title="选择资料卡头像"
      :selected-url="form.avatar_url"
      @update:open="avatarPickerOpen = $event"
      @select="handleAvatarSelected"
    />
  </div>
</template>

<script setup>
import { onMounted, reactive, ref, watch } from 'vue'
import { getAdminSite, updateAdminSite } from '../../api/site.js'
import LoadError from '../../components/LoadError.vue'
import MediaPicker from '../../components/MediaPicker.vue'
import ActionButton from '../../components/ui/ActionButton.vue'
import AppIcon from '../../components/ui/AppIcon.vue'
import InitialAvatar from '../../components/ui/InitialAvatar.vue'
import { useSiteStore } from '../../stores/site.js'

const siteStore = useSiteStore()
const form = reactive({
  title: '',
  subtitle: '',
  display_name: '',
  bio: '',
  avatar_url: '',
  started_at: '',
  social_links: [],
  footer_links: [],
  status_badges: [],
  about_markdown: ''
})
const loading = ref(true)
const saving = ref(false)
const loadError = ref('')
const saveError = ref('')
const saveMessage = ref('')
const avatarPickerOpen = ref(false)
const avatarFailed = ref(false)

function pad(value) {
  return String(value).padStart(2, '0')
}

function toLocalDateTime(value) {
  const date = new Date(value)
  if (Number.isNaN(date.getTime())) return ''
  return (
    `${date.getFullYear()}-${pad(date.getMonth() + 1)}-${pad(date.getDate())}` +
    `T${pad(date.getHours())}:${pad(date.getMinutes())}:${pad(date.getSeconds())}`
  )
}

function fillForm(data) {
  form.title = data.title || ''
  form.subtitle = data.subtitle || ''
  form.display_name = data.display_name || ''
  form.bio = data.bio || ''
  form.avatar_url = data.avatar_url || ''
  form.started_at = toLocalDateTime(data.started_at)
  form.social_links = (data.social_links || []).map((link) => ({
    label: link.label || '',
    url: link.url || ''
  }))
  form.footer_links = (data.footer_links || []).map((link) => ({
    label: link.label || '',
    url: link.url || ''
  }))
  form.status_badges = (data.status_badges || []).map((badge) => ({
    label: badge.label || '',
    tone: badge.tone || 'vue'
  }))
  form.about_markdown = data.about_markdown || ''
  avatarFailed.value = false
}

async function load() {
  loading.value = true
  loadError.value = ''
  saveError.value = ''
  saveMessage.value = ''
  try {
    fillForm(await getAdminSite())
  } catch (exception) {
    if (exception?.status !== 401) {
      loadError.value = exception?.message || '站点设置加载失败，请稍后再试'
    }
  } finally {
    loading.value = false
  }
}

async function save() {
  if (saving.value) return
  saveError.value = ''
  saveMessage.value = ''
  const title = form.title.trim()
  const displayName = form.display_name.trim()
  if (!title || !displayName) {
    saveError.value = '请填写站点标题和资料卡显示名称'
    return
  }
  const startedAt = form.started_at ? new Date(form.started_at) : null
  if (!startedAt || Number.isNaN(startedAt.getTime())) {
    saveError.value = '请填写正确的系统运行起始时间'
    return
  }
  saving.value = true
  try {
    const updated = await updateAdminSite({
      title,
      subtitle: form.subtitle.trim(),
      display_name: displayName,
      bio: form.bio.trim(),
      avatar_url: form.avatar_url.trim(),
      started_at: startedAt.toISOString(),
      social_links: form.social_links
        .map((link) => ({
          label: link.label.trim(),
          url: link.url.trim()
        }))
        .filter((link) => link.label || link.url),
      footer_links: form.footer_links
        .map((link) => ({
          label: link.label.trim(),
          url: link.url.trim()
        }))
        .filter((link) => link.label),
      status_badges: form.status_badges
        .map((badge) => ({
          label: badge.label.trim(),
          tone: badge.tone || 'vue'
        }))
        .filter((badge) => badge.label),
      about_markdown: form.about_markdown
    })
    fillForm(updated)
    siteStore.applySettings(updated)
    saveMessage.value = '站点设置已保存'
  } catch (exception) {
    if (exception?.status !== 401) {
      saveError.value = exception?.message || '保存失败，请稍后再试'
    }
  } finally {
    saving.value = false
  }
}

function handleAvatarSelected(media) {
  form.avatar_url = media.url
  avatarPickerOpen.value = false
}

watch(
  () => form.avatar_url,
  () => {
    avatarFailed.value = false
  }
)

onMounted(load)
</script>

<style scoped>
.settings-section {
  display: grid;
  grid-template-columns: 240px minmax(0, 680px);
  gap: var(--sp-4) var(--sp-7);
  padding: var(--sp-6) 0;
}
.settings-section + .settings-section {
  border-top: 1px solid var(--line);
}
.editor-bar + .settings-section {
  padding-top: var(--sp-2);
}
.settings-section h2 {
  font-size: var(--fs-md);
}
.settings-section header .field-hint {
  margin-top: var(--sp-2);
}
.settings-skeleton-title {
  width: 96px;
  height: 22px;
}
.settings-fields {
  display: flex;
  flex-direction: column;
  gap: var(--sp-4);
  min-width: 0;
}
.is-short {
  max-width: 320px;
}
.about-input {
  min-height: 260px;
}
.avatar-row {
  display: flex;
  align-items: center;
  gap: var(--sp-3);
  --avatar-size: 44px;
}
.avatar-row img {
  flex: none;
  width: 44px;
  height: 44px;
  border-radius: 50%;
  object-fit: cover;
}
.avatar-row .btn {
  min-height: 44px;
}
.link-rows {
  display: flex;
  flex-direction: column;
  gap: var(--sp-2);
}
.link-row {
  display: grid;
  grid-template-columns: minmax(0, 0.6fr) minmax(0, 1.4fr) auto;
  align-items: center;
  gap: var(--sp-2);
}
.add-row {
  align-self: flex-start;
}
@media (max-width: 1100px) {
  .settings-section {
    grid-template-columns: minmax(0, 1fr);
  }
}
@media (max-width: 600px) {
  .avatar-row {
    flex-wrap: wrap;
  }
  .avatar-row .input {
    flex: 1;
  }
  .avatar-row .btn {
    width: 100%;
  }
  .link-row {
    grid-template-columns: minmax(0, 1fr) auto;
  }
  /* 名称占第一行，地址和移除按钮在第二行。 */
  .link-row > :first-child {
    grid-column: 1 / -1;
  }
  .link-row + .link-row {
    margin-top: var(--sp-3);
  }
}
</style>

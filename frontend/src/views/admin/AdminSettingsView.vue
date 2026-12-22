<template>
  <section class="settings-admin">
    <div v-if="loadError" class="settings-state settings-state-error">
      <p>{{ loadError }}</p>
      <button type="button" class="secondary-button" @click="load">
        重新加载
      </button>
    </div>
    <p v-else-if="loading" class="settings-state">正在加载站点设置……</p>

    <form v-else class="settings-form" @submit.prevent="save">
      <header class="settings-head">
        <div>
          <p class="eyebrow">SITE SETTINGS</p>
          <h2>站点设置</h2>
          <p class="panel-hint">
            保存后首页资料卡、状态栏、侧栏标题和关于页面会同时使用这里的配置。
          </p>
        </div>
        <div class="head-actions">
          <RouterLink to="/about" target="_blank" class="secondary-button">
            预览关于页
          </RouterLink>
          <button type="submit" class="primary-button" :disabled="saving">
            {{ saving ? '保存中…' : '保存设置' }}
          </button>
        </div>
      </header>

      <p v-if="saveError" class="notice notice-error" role="alert">
        {{ saveError }}
      </p>
      <p v-else-if="saveMessage" class="notice notice-success">
        {{ saveMessage }}
      </p>

      <div class="settings-grid">
        <section class="settings-card">
          <header class="card-head">
            <p class="eyebrow">SITE</p>
            <h3>基本信息</h3>
          </header>
          <label class="field">
            <span>站点标题</span>
            <input
              v-model="form.title"
              type="text"
              maxlength="100"
              required
            />
          </label>
          <label class="field">
            <span>副标题</span>
            <input v-model="form.subtitle" type="text" maxlength="150" />
          </label>
        </section>

        <section class="settings-card">
          <header class="card-head">
            <p class="eyebrow">PROFILE CARD</p>
            <h3>首页资料卡</h3>
          </header>
          <label class="field">
            <span>显示名称</span>
            <input
              v-model="form.display_name"
              type="text"
              maxlength="80"
              required
            />
          </label>
          <label class="field">
            <span>签名 / 简介</span>
            <input v-model="form.bio" type="text" maxlength="200" />
          </label>
          <div class="field">
            <span>头像</span>
            <div class="avatar-row">
              <img
                v-if="form.avatar_url && !avatarFailed"
                :src="form.avatar_url"
                alt="头像预览"
                @error="avatarFailed = true"
              />
              <div v-else class="avatar-placeholder">?</div>
              <div class="avatar-controls">
                <input
                  v-model="form.avatar_url"
                  type="text"
                  maxlength="500"
                  placeholder="/avatar.jpg 或从图库选择"
                />
                <button
                  type="button"
                  class="secondary-button"
                  @click="avatarPickerOpen = true"
                >
                  从图库选择
                </button>
              </div>
            </div>
          </div>
        </section>

        <section class="settings-card wide">
          <header class="card-head">
            <p class="eyebrow">SOCIAL LINKS</p>
            <h3>社交链接</h3>
            <p class="panel-hint">
              显示在首页资料卡和关于页。链接留空时，首页会显示为不可点击的占位按钮。
            </p>
          </header>
          <div class="editor-list">
            <div
              v-for="(link, index) in form.social_links"
              :key="`social-${index}`"
              class="editor-row"
            >
              <input
                v-model="link.label"
                type="text"
                maxlength="60"
                placeholder="名称，例如 GitHub"
                :aria-label="`社交链接 ${index + 1} 名称`"
              />
              <input
                v-model="link.url"
                type="text"
                maxlength="500"
                placeholder="https://..."
                :aria-label="`社交链接 ${index + 1} 地址`"
              />
              <button
                type="button"
                class="row-remove"
                @click="form.social_links.splice(index, 1)"
              >
                移除
              </button>
            </div>
          </div>
          <button
            type="button"
            class="add-row"
            :disabled="form.social_links.length >= 12"
            @click="form.social_links.push({ label: '', url: '' })"
          >
            + 添加社交链接
          </button>
        </section>

        <section class="settings-card wide">
          <header class="card-head">
            <p class="eyebrow">ABOUT</p>
            <h3>关于页面</h3>
            <p class="panel-hint">
              支持 Markdown。关于页左侧会使用上面的资料卡信息，右侧显示这里的正文。
            </p>
          </header>
          <textarea
            v-model="form.about_markdown"
            rows="9"
            maxlength="20000"
            placeholder="写一些关于你的介绍……"
          ></textarea>
          <RouterLink to="/about" target="_blank" class="preview-link">
            查看关于页面预览 →
          </RouterLink>
        </section>

        <section class="settings-card wide">
          <header class="card-head">
            <p class="eyebrow">HOME STATUS BAR</p>
            <h3>首页状态栏</h3>
          </header>
          <label class="field field-narrow">
            <span>系统运行起始时间</span>
            <input
              v-model="form.started_at"
              type="datetime-local"
              step="1"
              required
            />
          </label>

          <div class="sub-section">
            <h4>底部链接</h4>
            <p class="panel-hint">
              用于备案信息或其他站点链接。配置后首页状态栏会优先显示这些链接。
            </p>
            <div class="editor-list">
              <div
                v-for="(link, index) in form.footer_links"
                :key="`footer-${index}`"
                class="editor-row"
              >
                <input
                  v-model="link.label"
                  type="text"
                  maxlength="60"
                  placeholder="名称，例如 备案信息"
                  :aria-label="`底部链接 ${index + 1} 名称`"
                />
                <input
                  v-model="link.url"
                  type="text"
                  maxlength="500"
                  placeholder="https://..."
                  :aria-label="`底部链接 ${index + 1} 地址`"
                />
                <button
                  type="button"
                  class="row-remove"
                  @click="form.footer_links.splice(index, 1)"
                >
                  移除
                </button>
              </div>
            </div>
            <button
              type="button"
              class="add-row"
              :disabled="form.footer_links.length >= 8"
              @click="form.footer_links.push({ label: '', url: '' })"
            >
              + 添加底部链接
            </button>
          </div>

          <div class="sub-section">
            <h4>技术状态标签</h4>
            <p class="panel-hint">
              未配置底部链接时显示在首页状态栏右侧。
            </p>
            <div class="editor-list">
              <div
                v-for="(badge, index) in form.status_badges"
                :key="`badge-${index}`"
                class="editor-row editor-row-badge"
              >
                <input
                  v-model="badge.label"
                  type="text"
                  maxlength="40"
                  placeholder="标签名称"
                  :aria-label="`状态标签 ${index + 1} 名称`"
                />
                <select
                  v-model="badge.tone"
                  :aria-label="`状态标签 ${index + 1} 颜色`"
                >
                  <option value="vue">绿色</option>
                  <option value="api">青色</option>
                  <option value="db">蓝色</option>
                </select>
                <button
                  type="button"
                  class="row-remove"
                  @click="form.status_badges.splice(index, 1)"
                >
                  移除
                </button>
              </div>
            </div>
            <button
              type="button"
              class="add-row"
              :disabled="form.status_badges.length >= 8"
              @click="
                form.status_badges.push({ label: '新标签', tone: 'vue' })
              "
            >
              + 添加状态标签
            </button>
          </div>
        </section>
      </div>

      <footer class="settings-actions">
        <RouterLink to="/" target="_blank" class="secondary-button">
          查看站点
        </RouterLink>
        <button type="submit" class="primary-button" :disabled="saving">
          {{ saving ? '保存中…' : '保存站点设置' }}
        </button>
      </footer>
    </form>

    <MediaPicker
      :open="avatarPickerOpen"
      title="选择资料卡头像"
      :selected-url="form.avatar_url"
      @update:open="avatarPickerOpen = $event"
      @select="handleAvatarSelected"
    />
  </section>
</template>

<script setup>
import { onMounted, reactive, ref, watch } from 'vue'
import MediaPicker from '../../components/MediaPicker.vue'
import { getAdminSite, updateAdminSite } from '../../api/site.js'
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
.settings-admin {
  display: flex;
  flex-direction: column;
  gap: 18px;
}
.settings-state {
  margin: 0;
  padding: 24px;
  border: 1px solid #dbe5f1;
  border-radius: 18px;
  background: #fff;
  color: #53677e;
  font-size: 14px;
  line-height: 1.7;
}
.settings-state p {
  margin: 0 0 12px;
}
.settings-state-error {
  border-color: #fecaca;
  background: #fff1f2;
  color: #b91c1c;
}
.settings-form {
  display: flex;
  flex-direction: column;
  gap: 18px;
}
.settings-head,
.settings-card {
  border: 1px solid #dbe5f1;
  border-radius: 18px;
  background: #fff;
  box-shadow: 0 10px 30px rgba(30, 58, 95, 0.06);
}
.settings-head {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 16px;
  padding: 24px;
}
.eyebrow {
  margin: 0 0 6px;
  color: #7a91b2;
  font-size: 11px;
  letter-spacing: 3px;
}
.settings-head h2,
.card-head h3 {
  margin: 0 0 6px;
}
.settings-head h2 {
  font-size: 22px;
}
.card-head h3 {
  font-size: 18px;
}
.panel-hint {
  margin: 0;
  color: #6b86a6;
  font-size: 13px;
  line-height: 1.7;
}
.head-actions {
  display: flex;
  flex-shrink: 0;
  align-items: center;
  gap: 8px;
}
.primary-button,
.secondary-button {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  padding: 9px 14px;
  border: 1px solid transparent;
  border-radius: 9px;
  font: inherit;
  font-size: 13px;
  white-space: nowrap;
  text-decoration: none;
  cursor: pointer;
}
.primary-button {
  background: #2563eb;
  color: #fff;
  box-shadow: 0 8px 20px rgba(37, 99, 235, 0.22);
}
.primary-button:hover:not(:disabled) {
  background: #1d4ed8;
}
.secondary-button {
  border-color: #cbd9e9;
  background: #fff;
  color: #1e3450;
}
.secondary-button:hover:not(:disabled) {
  background: #f4f8fd;
}
button:disabled {
  opacity: 0.5;
  cursor: not-allowed;
}
.notice {
  margin: 0;
  padding: 12px 14px;
  border: 1px solid #dbe5f1;
  border-radius: 10px;
  background: #f6f9fd;
  color: #53677e;
  font-size: 13px;
  line-height: 1.7;
}
.notice-error {
  border-color: #fecaca;
  background: #fff1f2;
  color: #b91c1c;
}
.notice-success {
  border-color: #bbf7d0;
  background: #f0fdf4;
  color: #15803d;
}
.settings-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 18px;
}
.settings-card {
  min-width: 0;
  padding: 22px 24px;
}
.settings-card.wide {
  grid-column: 1 / -1;
}
.card-head {
  margin-bottom: 16px;
}
.field {
  display: flex;
  flex-direction: column;
  gap: 6px;
  margin-bottom: 14px;
}
.field:last-child {
  margin-bottom: 0;
}
.field > span {
  color: #425a75;
  font-size: 13px;
  font-weight: 600;
}
.field-narrow {
  max-width: 330px;
}
input,
textarea,
select {
  width: 100%;
  padding: 9px 11px;
  border: 1px solid #cbd9e9;
  border-radius: 9px;
  background: #fff;
  color: #1e3450;
  font: inherit;
  font-size: 13px;
}
input:focus,
textarea:focus,
select:focus {
  border-color: #60a5fa;
  outline: 2px solid rgba(96, 165, 250, 0.18);
}
textarea {
  resize: vertical;
  line-height: 1.7;
}
.avatar-row {
  display: flex;
  align-items: flex-start;
  gap: 14px;
}
.avatar-row img,
.avatar-placeholder {
  width: 82px;
  height: 82px;
  flex: none;
  border-radius: 50%;
  object-fit: cover;
  border: 1px solid #dbe5f1;
  background: #eef4fb;
}
.avatar-placeholder {
  display: grid;
  place-items: center;
  color: #7a91b2;
  font-size: 26px;
}
.avatar-controls {
  display: flex;
  flex-direction: column;
  gap: 8px;
  flex: 1;
  min-width: 0;
}
.editor-list {
  display: flex;
  flex-direction: column;
  gap: 8px;
}
.editor-row {
  display: grid;
  grid-template-columns: minmax(120px, 0.6fr) minmax(0, 1.4fr) auto;
  gap: 8px;
  align-items: center;
}
.editor-row-badge {
  grid-template-columns: minmax(0, 1fr) 130px auto;
}
.row-remove {
  padding: 8px 10px;
  border: 1px solid #fecaca;
  border-radius: 8px;
  background: #fff1f2;
  color: #b91c1c;
  font: inherit;
  font-size: 12px;
  cursor: pointer;
}
.row-remove:hover {
  background: #ffe4e6;
}
.add-row {
  margin-top: 10px;
  padding: 8px 12px;
  border: 1px dashed #b9cce2;
  border-radius: 8px;
  background: #f8fbff;
  color: #2563eb;
  font: inherit;
  font-size: 12px;
  cursor: pointer;
}
.add-row:hover:not(:disabled) {
  background: #eef6ff;
}
.sub-section {
  margin-top: 20px;
  padding-top: 18px;
  border-top: 1px solid #e6eef8;
}
.sub-section h4 {
  margin: 0 0 6px;
  color: #1e3450;
  font-size: 14px;
}
.sub-section .panel-hint {
  margin-bottom: 12px;
}
.preview-link {
  display: inline-block;
  margin-top: 10px;
  color: #2563eb;
  font-size: 13px;
  text-decoration: none;
}
.preview-link:hover {
  text-decoration: underline;
}
.settings-actions {
  display: flex;
  align-items: center;
  justify-content: flex-end;
  gap: 10px;
  padding-bottom: 10px;
}
@media (max-width: 900px) {
  .settings-head {
    flex-direction: column;
  }
  .head-actions {
    flex-wrap: wrap;
  }
  .settings-grid {
    grid-template-columns: 1fr;
  }
  .editor-row,
  .editor-row-badge {
    grid-template-columns: 1fr;
  }
}
</style>

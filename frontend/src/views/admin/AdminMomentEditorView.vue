<template>
  <div class="moment-editor">
    <RouterLink class="back-link" :to="{ name: 'admin-moments' }">
      ← 返回动态列表
    </RouterLink>

    <p v-if="initializing" class="editor-message">正在读取动态……</p>
    <div v-else-if="loadError" class="editor-message editor-message-error">
      <p>{{ loadError }}</p>
      <RouterLink :to="{ name: 'admin-moments' }">返回动态列表</RouterLink>
    </div>

    <form v-else class="editor-form" novalidate @submit.prevent="save">
      <div class="editor-field">
        <label for="moment-content">动态内容</label>
        <textarea
          id="moment-content"
          v-model="content"
          rows="7"
          maxlength="5000"
          placeholder="记录此刻的想法、生活片段或随手拍……"
          :disabled="saving"
        ></textarea>
        <p class="editor-hint">
          最多 5000 个字符；可以只发文字，也可以只发图片。
        </p>
      </div>

      <div class="editor-field">
        <label for="moment-published">发布时间</label>
        <input
          id="moment-published"
          v-model="publishedAt"
          type="datetime-local"
          :disabled="saving"
        />
        <p class="editor-hint">
          留空则使用当前时间；调整时间可以改变动态在时间线中的位置。
        </p>
      </div>

      <div class="editor-field">
        <div class="images-heading">
          <label>图片（可选，最多 9 张）</label>
          <div class="images-heading-actions">
            <span class="images-count">{{ images.length }}/9</span>
            <button
              type="button"
              class="secondary-button"
              :disabled="saving || images.length >= 9"
              @click="pickerOpen = true"
            >
              {{ images.length >= 9 ? '已满 9 张' : '添加图片' }}
            </button>
          </div>
        </div>

        <p v-if="!images.length" class="images-empty">
          还没有图片。可以只发文字动态，也可以从图库挑选图片。
        </p>

        <div v-else class="editor-images">
          <article
            v-for="(image, index) in images"
            :key="image.media_id"
            class="editor-image"
          >
            <div class="editor-image-thumb">
              <img :src="image.url" :alt="image.original_name" loading="lazy" />
            </div>
            <div class="editor-image-info">
              <strong :title="image.original_name">
                {{ image.original_name }}
              </strong>
              <span>第 {{ index + 1 }} 张</span>
            </div>
            <div class="editor-image-actions">
              <button
                type="button"
                class="mini-button"
                :disabled="saving || index === 0"
                title="上移"
                @click="moveImage(index, -1)"
              >
                ↑
              </button>
              <button
                type="button"
                class="mini-button"
                :disabled="saving || index === images.length - 1"
                title="下移"
                @click="moveImage(index, 1)"
              >
                ↓
              </button>
              <button
                type="button"
                class="mini-button danger"
                :disabled="saving"
                @click="removeImage(index)"
              >
                移除
              </button>
            </div>
          </article>
        </div>
      </div>

      <p v-if="formError" class="editor-message editor-message-error" role="alert">
        {{ formError }}
      </p>

      <div class="editor-actions">
        <RouterLink class="secondary-button" :to="{ name: 'admin-moments' }">
          取消
        </RouterLink>
        <button class="primary-button" type="submit" :disabled="saving">
          {{ saving ? '保存中……' : '保存动态' }}
        </button>
      </div>
    </form>

    <MediaPicker
      :open="pickerOpen"
      title="选择动态图片"
      @update:open="pickerOpen = $event"
      @select="handleImageSelected"
    />
  </div>
</template>

<script setup>
import { computed, onMounted, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { createMoment, getAdminMoment, updateMoment } from '../../api/moments.js'
import MediaPicker from '../../components/MediaPicker.vue'

const route = useRoute()
const router = useRouter()
const isEditing = computed(() => route.params.id !== undefined)

const content = ref('')
const publishedAt = ref(toDateTimeLocal(new Date()))
const images = ref([])
const pickerOpen = ref(false)
const initializing = ref(Boolean(route.params.id))
const saving = ref(false)
const loadError = ref('')
const formError = ref('')

function toDateTimeLocal(value) {
  if (!value) return ''
  const date = value instanceof Date ? value : new Date(value)
  if (Number.isNaN(date.getTime())) return ''
  const year = date.getFullYear()
  const month = String(date.getMonth() + 1).padStart(2, '0')
  const day = String(date.getDate()).padStart(2, '0')
  const hours = String(date.getHours()).padStart(2, '0')
  const minutes = String(date.getMinutes()).padStart(2, '0')
  return `${year}-${month}-${day}T${hours}:${minutes}`
}

function handleImageSelected(media) {
  if (images.value.length >= 9) {
    formError.value = '每条动态最多添加 9 张图片。'
    pickerOpen.value = false
    return
  }
  if (images.value.some((item) => item.media_id === media.id)) {
    formError.value = '这张图片已经在当前动态里了。'
    pickerOpen.value = false
    return
  }
  images.value.push({
    media_id: media.id,
    url: media.url,
    original_name: media.original_name
  })
  formError.value = ''
  pickerOpen.value = false
}

function moveImage(index, offset) {
  const target = index + offset
  if (target < 0 || target >= images.value.length) return
  const reordered = [...images.value]
  ;[reordered[index], reordered[target]] = [reordered[target], reordered[index]]
  images.value = reordered
}

function removeImage(index) {
  images.value.splice(index, 1)
}

async function loadMoment() {
  if (!isEditing.value) return
  initializing.value = true
  loadError.value = ''
  try {
    const moment = await getAdminMoment(route.params.id)
    content.value = moment.content
    publishedAt.value = moment.published_at
      ? toDateTimeLocal(moment.published_at)
      : ''
    images.value = moment.images.map((image) => ({
      media_id: image.media_id,
      url: image.url,
      original_name: image.original_name
    }))
  } catch (exception) {
    if (exception?.status !== 401) {
      loadError.value = exception?.message || '动态加载失败，请稍后再试'
    }
  } finally {
    initializing.value = false
  }
}

async function save() {
  if (saving.value) return
  formError.value = ''
  const normalizedContent = content.value.trim()
  if (!normalizedContent && !images.value.length) {
    formError.value = '请输入动态内容或至少添加一张图片。'
    return
  }

  const payload = {
    content: normalizedContent,
    media_ids: images.value.map((image) => image.media_id),
    published_at: publishedAt.value
      ? new Date(publishedAt.value).toISOString()
      : null
  }

  saving.value = true
  try {
    if (isEditing.value) {
      await updateMoment(route.params.id, payload)
    } else {
      await createMoment(payload)
    }
    await router.replace({ name: 'admin-moments' })
  } catch (exception) {
    if (exception?.status !== 401) {
      formError.value = exception?.message || '保存失败，请稍后再试'
    }
  } finally {
    saving.value = false
  }
}

onMounted(loadMoment)
</script>

<style scoped>
.moment-editor {
  display: flex;
  flex-direction: column;
  gap: 16px;
}
.back-link {
  color: #6b86a6;
  font-size: 13px;
  text-decoration: none;
}
.back-link:hover {
  color: #2563eb;
  text-decoration: underline;
}
.editor-message {
  margin: 0;
  padding: 20px 22px;
  border: 1px solid #dbe5f1;
  border-radius: 16px;
  background: #fff;
  color: #53677e;
  font-size: 14px;
  line-height: 1.8;
}
.editor-message-error {
  border-color: #fecaca;
  background: #fff1f2;
  color: #b91c1c;
}
.editor-message p {
  margin: 0 0 10px;
}
.editor-message a {
  color: inherit;
}
.editor-form {
  display: flex;
  flex-direction: column;
  gap: 18px;
  padding: 28px;
  border: 1px solid #dbe5f1;
  border-radius: 18px;
  background: #fff;
  box-shadow: 0 10px 30px rgba(30, 58, 95, 0.07);
}
.editor-field label {
  display: block;
  margin-bottom: 7px;
  color: #53677e;
  font-size: 12px;
  letter-spacing: 1px;
}
.editor-field textarea,
.editor-field input {
  width: 100%;
  box-sizing: border-box;
  padding: 10px 12px;
  border: 1px solid #cbd9e9;
  border-radius: 9px;
  outline: none;
  background: #fff;
  color: #172b46;
  font: inherit;
  font-size: 14px;
}
.editor-field textarea {
  resize: vertical;
  line-height: 1.75;
}
.editor-field textarea:focus,
.editor-field input:focus {
  border-color: #60a5fa;
  box-shadow: 0 0 0 3px rgba(96, 165, 250, 0.14);
}
.editor-hint {
  margin: 7px 0 0;
  color: #7a91b2;
  font-size: 12px;
  line-height: 1.6;
}
.images-heading {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 16px;
  margin-bottom: 8px;
}
.images-heading label {
  margin: 0;
}
.images-heading-actions {
  display: flex;
  align-items: center;
  gap: 10px;
}
.images-count {
  color: #7a91b2;
  font-size: 12px;
}
.images-empty {
  margin: 0;
  padding: 18px;
  border: 1px dashed #c7d6e8;
  border-radius: 12px;
  color: #7a91b2;
  font-size: 13px;
  line-height: 1.7;
}
.editor-images {
  display: flex;
  flex-direction: column;
  gap: 8px;
}
.editor-image {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 10px;
  border: 1px solid #dbe5f1;
  border-radius: 12px;
  background: #f8fbff;
}
.editor-image-thumb {
  width: 54px;
  height: 54px;
  flex: none;
  overflow: hidden;
  border-radius: 9px;
  background: #e8f0fa;
}
.editor-image-thumb img {
  display: block;
  width: 100%;
  height: 100%;
  object-fit: cover;
}
.editor-image-info {
  display: flex;
  flex: 1;
  flex-direction: column;
  gap: 3px;
  min-width: 0;
}
.editor-image-info strong,
.editor-image-info span {
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.editor-image-info strong {
  color: #1e3450;
  font-size: 13px;
}
.editor-image-info span {
  color: #7a91b2;
  font-size: 11px;
}
.editor-image-actions {
  display: flex;
  flex: none;
  gap: 6px;
}
.primary-button,
.secondary-button,
.mini-button {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  box-sizing: border-box;
  border-radius: 9px;
  font: inherit;
  cursor: pointer;
  text-decoration: none;
}
.primary-button {
  padding: 10px 18px;
  border: 1px solid transparent;
  background: #2563eb;
  color: #fff;
  box-shadow: 0 8px 20px rgba(37, 99, 235, 0.22);
}
.primary-button:hover:not(:disabled) {
  background: #1d4ed8;
}
.secondary-button {
  padding: 8px 14px;
  border: 1px solid #cbd9e9;
  background: #fff;
  color: #1e3450;
  font-size: 13px;
}
.secondary-button:hover:not(:disabled) {
  background: #f4f8fd;
}
.mini-button {
  min-width: 34px;
  padding: 6px 9px;
  border: 1px solid #cbd9e9;
  background: #fff;
  color: #1e3450;
  font-size: 12px;
}
.mini-button:hover:not(:disabled) {
  background: #eef5ff;
}
.mini-button.danger {
  border-color: #fecaca;
  background: #fff1f2;
  color: #b91c1c;
}
.mini-button:disabled,
.primary-button:disabled,
.secondary-button:disabled {
  opacity: 0.5;
  cursor: not-allowed;
}
.editor-actions {
  display: flex;
  justify-content: flex-end;
  gap: 10px;
  padding-top: 4px;
}
@media (max-width: 700px) {
  .editor-form {
    padding: 20px;
  }
  .images-heading,
  .editor-image {
    align-items: flex-start;
  }
  .editor-image {
    flex-wrap: wrap;
  }
  .editor-image-actions {
    width: 100%;
    justify-content: flex-end;
  }
}
</style>

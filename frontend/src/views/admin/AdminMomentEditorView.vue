<template>
  <div class="admin-page editor-page">
    <div v-if="initializing || loadError">
      <div class="editor-bar">
        <div class="editor-bar-row">
          <RouterLink class="text-link is-back" :to="{ name: 'admin-moments' }">
            <AppIcon name="arrow-left" :size="16" />
            返回动态列表
          </RouterLink>
        </div>
      </div>
      <LoadError v-if="loadError" :message="loadError" @retry="loadMoment" />
      <div v-else class="editor-layout" role="status">
        <span class="visually-hidden">正在读取动态……</span>
        <div class="editor-main">
          <span class="skeleton sk-title"></span>
          <span class="skeleton sk-body"></span>
        </div>
        <div class="editor-side">
          <span v-for="n in 4" :key="n" class="skeleton sk-field"></span>
        </div>
      </div>
    </div>

    <form v-else novalidate @submit.prevent="save">
      <div class="editor-bar">
        <div class="editor-bar-row">
          <RouterLink class="text-link is-back" :to="{ name: 'admin-moments' }">
            <AppIcon name="arrow-left" :size="16" />
            返回动态列表
          </RouterLink>
          <button class="btn btn-primary" type="submit" :disabled="saving">
            {{ saving ? '保存中……' : '保存动态' }}
          </button>
        </div>
        <p v-if="formError" class="notice is-error" role="alert">{{ formError }}</p>
      </div>

      <div class="editor-layout">
        <div class="editor-main">
          <div class="field">
            <label class="field-label" for="moment-content">动态内容</label>
            <textarea
              id="moment-content"
              v-model="content"
              class="input"
              rows="7"
              maxlength="5000"
              placeholder="记录此刻的想法、生活片段或随手拍……"
              :disabled="saving"
            ></textarea>
            <p class="field-hint">最多 5000 个字符；可以只发文字，也可以只发图片。</p>
          </div>

          <section>
            <header class="section-head">
              <h2>图片 <span class="admin-count">{{ images.length }}/9</span></h2>
              <button
                type="button"
                class="btn btn-secondary btn-sm"
                :disabled="saving || images.length >= 9"
                @click="pickerOpen = true"
              >
                {{ images.length >= 9 ? '已满 9 张' : '添加图片' }}
              </button>
            </header>

            <p v-if="!images.length" class="field-hint">
              还没有图片。可以只发文字动态，也可以从图库挑选图片。
            </p>
            <div v-else class="order-list">
              <article v-for="(image, index) in images" :key="image.media_id" class="order-row">
                <span class="order-index">{{ index + 1 }}</span>
                <span class="frame order-thumb">
                  <img
                    :src="mediaUrl(image.url, 160)"
                    :alt="image.original_name"
                    loading="lazy"
                    decoding="async"
                  />
                </span>
                <strong class="order-name" :title="image.original_name">{{ image.original_name }}</strong>
                <div class="order-actions">
                  <button
                    type="button"
                    class="icon-btn is-sm"
                    :disabled="saving || index === 0"
                    title="上移"
                    :aria-label="`上移第 ${index + 1} 张`"
                    @click="moveImage(index, -1)"
                  >
                    <AppIcon name="chevron-up" :size="16" />
                  </button>
                  <button
                    type="button"
                    class="icon-btn is-sm"
                    :disabled="saving || index === images.length - 1"
                    title="下移"
                    :aria-label="`下移第 ${index + 1} 张`"
                    @click="moveImage(index, 1)"
                  >
                    <AppIcon name="chevron-down" :size="16" />
                  </button>
                  <button
                    type="button"
                    class="icon-btn is-sm is-quiet-danger"
                    :disabled="saving"
                    title="移除"
                    :aria-label="`移除第 ${index + 1} 张`"
                    @click="removeImage(index)"
                  >
                    <AppIcon name="close" :size="16" />
                  </button>
                </div>
              </article>
            </div>
          </section>
        </div>

        <div class="editor-side">
          <div class="field">
            <label class="field-label" for="moment-published">发布时间</label>
            <input
              id="moment-published"
              v-model="publishedAt"
              class="input"
              type="datetime-local"
              :disabled="saving"
            />
            <p class="field-hint">
              留空则使用当前时间；调整时间可以改变动态在时间线中的位置。
            </p>
          </div>
        </div>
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
import LoadError from '../../components/LoadError.vue'
import MediaPicker from '../../components/MediaPicker.vue'
import AppIcon from '../../components/ui/AppIcon.vue'
import { mediaUrl } from '../../utils/media.js'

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

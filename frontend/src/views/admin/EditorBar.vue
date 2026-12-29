<template>
  <div class="editor-bar">
    <div class="editor-bar-row">
      <RouterLink v-if="back" class="text-link is-back" :to="back">
        <AppIcon name="arrow-left" :size="16" />
        {{ backLabel }}
      </RouterLink>
      <slot v-else />
      <div v-if="!editor.initializing && !editor.loadError" class="editor-bar-actions">
        <span class="editor-state" role="status">{{ stateText }}</span>
        <RouterLink v-if="viewPath" class="text-link editor-view" :to="viewPath" target="_blank">
          查看
          <AppIcon name="external" :size="16" />
        </RouterLink>
        <button class="btn btn-primary" type="submit" title="Ctrl + S" :disabled="editor.saving">
          {{ editor.saving ? '保存中…' : saveLabel }}
        </button>
      </div>
    </div>

    <p v-if="editor.formError" class="notice is-error" role="alert">{{ editor.formError }}</p>

    <div v-if="editor.conflict" class="notice is-error" role="alert">
      <p>这份内容已经在别处更新过，你的修改还没有保存，也没有丢失。</p>
      <template v-if="editor.conflict.changes">
        <p v-if="!editor.conflict.changes.length">最新版本和你现在的内容相同。</p>
        <dl v-else class="editor-changes">
          <div v-for="change in editor.conflict.changes" :key="change.label">
            <dt>最新的{{ change.label }}</dt>
            <dd class="clamp-3">{{ change.value }}</dd>
          </div>
        </dl>
      </template>
      <div class="editor-choices">
        <button
          v-if="editor.conflict.changes"
          type="button"
          class="btn btn-secondary btn-sm"
          @click="editor.useLatest()"
        >
          换成最新版本
        </button>
        <button
          v-else
          type="button"
          class="btn btn-secondary btn-sm"
          :disabled="editor.loadingLatest"
          @click="editor.showLatest()"
        >
          {{ editor.loadingLatest ? '读取中…' : '看看改了什么' }}
        </button>
        <button
          type="button"
          class="btn btn-danger btn-sm"
          :disabled="editor.saving"
          @click="editor.save({ overwrite: true })"
        >
          用我的内容覆盖
        </button>
      </div>
    </div>

    <div v-if="editor.pendingDraft" class="notice" role="status">
      <p>
        这台设备上有一份 {{ formatDateTime(editor.pendingDraft.savedAt) }} 没保存的草稿<template
          v-if="editor.pendingDraft.isStale"
          >，之后内容又更新过</template
        >。
      </p>
      <div class="editor-choices">
        <button type="button" class="btn btn-secondary btn-sm" @click="editor.restoreDraft()">
          恢复草稿
        </button>
        <button type="button" class="btn btn-ghost btn-sm" @click="editor.discardDraft()">
          丢弃
        </button>
      </div>
    </div>
  </div>
</template>

<script setup>
import { computed } from 'vue'
import AppIcon from '../../components/ui/AppIcon.vue'
import { formatDateTime } from '../../utils/date.js'
import { clockTime } from './helpers.js'

const props = defineProps({
  // useRecordEditor 的返回值。
  editor: { type: Object, required: true },
  back: { type: Object, default: null },
  backLabel: { type: String, default: '返回' },
  saveLabel: { type: String, default: '保存' },
  // 已公开内容的前台地址，空则不显示“查看”。
  viewPath: { type: String, default: '' }
})

const stateText = computed(() => {
  const { saving, isDirty, draftSavedAt, savedAt } = props.editor
  if (saving) return ''
  if (isDirty) {
    return draftSavedAt ? `未保存，草稿存于 ${clockTime(draftSavedAt)}` : '有未保存的修改'
  }
  return savedAt ? `已保存 ${clockTime(savedAt)}` : ''
})
</script>

<style scoped>
.editor-state {
  color: var(--text-3);
  font-size: var(--fs-sm);
  font-variant-numeric: tabular-nums;
}
.editor-choices {
  display: flex;
  flex-wrap: wrap;
  gap: var(--sp-2);
  margin-top: var(--sp-3);
}
.editor-changes {
  max-height: 240px;
  margin: var(--sp-3) 0 0;
  overflow-y: auto;
  color: var(--text-1);
}
.editor-changes > div + div {
  margin-top: var(--sp-2);
}
.editor-changes dt {
  color: var(--text-3);
  font-size: var(--fs-xs);
}
.editor-changes dd {
  margin: 0;
  white-space: pre-line;
}
@media (max-width: 600px) {
  .editor-view {
    display: none;
  }
  .editor-bar-actions {
    gap: var(--sp-2);
  }
  .editor-state {
    max-width: 8.5em;
    font-size: var(--fs-xs);
    line-height: 1.4;
    text-align: right;
  }
}
</style>

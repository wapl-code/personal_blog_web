<template>
  <form
    class="admin-page editor-page"
    novalidate
    @submit.prevent="editor.save()"
    @keydown.enter="editor.blockEnterSubmit"
  >
    <EditorBar
      :editor="editor"
      :back="{ name: 'admin-projects' }"
      back-label="返回项目列表"
      save-label="保存项目"
      :view-path="editor.record?.status === 'published' ? `/projects/${editor.record.slug}` : ''"
    />
    <EditorLoading v-if="editor.initializing || editor.loadError" :editor="editor" noun="项目" />

    <div v-else class="editor-layout">
      <div class="editor-main">
        <div>
          <label class="visually-hidden" for="project-title">项目名称</label>
          <input
            id="project-title"
            v-model="form.title"
            class="editor-title"
            type="text"
            maxlength="200"
            placeholder="输入项目名称"
            :disabled="editor.saving"
          />
        </div>

        <div class="field">
          <label class="field-label" for="project-summary">摘要</label>
          <textarea
            id="project-summary"
            v-model="form.summary"
            class="input editor-summary"
            rows="2"
            maxlength="500"
            placeholder="用几句话介绍这个项目"
            :disabled="editor.saving"
          ></textarea>
        </div>

        <MarkdownEditor
          id="project-description"
          v-model="form.description_md"
          label="项目说明（Markdown）"
          placeholder="在这里写项目说明，支持 Markdown。"
          picker-title="插入项目说明图片"
          :disabled="editor.saving"
        />
      </div>

      <div class="editor-side">
        <StatusField v-model="form.status" :disabled="editor.saving" />

        <div class="field">
          <label class="field-label" for="project-slug">项目地址（slug）</label>
          <input
            id="project-slug"
            v-model="form.slug"
            class="input"
            type="text"
            maxlength="200"
            placeholder="my-project"
            :disabled="editor.saving"
          />
          <p v-if="slugField.brokenPath.value" class="field-error">
            保存后，已经分享出去的 {{ slugField.brokenPath.value }} 将无法打开。
          </p>
          <p v-else class="field-hint">只支持文字、数字、连字符和下划线。</p>
        </div>

        <div class="field">
          <label class="field-label" for="project-role">我的角色（可选）</label>
          <input
            id="project-role"
            v-model="form.role"
            class="input"
            type="text"
            maxlength="80"
            placeholder="独立开发"
            :disabled="editor.saving"
          />
        </div>

        <div class="field">
          <label class="field-label" for="project-period">时间（可选）</label>
          <input
            id="project-period"
            v-model="form.period"
            class="input"
            type="text"
            maxlength="60"
            placeholder="2026.03 - 至今"
            :disabled="editor.saving"
          />
        </div>

        <div class="field">
          <label class="field-label" for="project-tech">技术栈（用逗号分隔）</label>
          <input
            id="project-tech"
            v-model="form.tech_stack"
            class="input"
            type="text"
            placeholder="Vue 3, FastAPI, PostgreSQL"
            :disabled="editor.saving"
          />
          <p class="field-hint">最多 {{ MAX_TECH }} 项，按填写的顺序显示。</p>
        </div>

        <div class="field">
          <label class="field-label" for="project-demo">在线访问地址（可选）</label>
          <input
            id="project-demo"
            v-model="form.demo_url"
            class="input"
            type="text"
            maxlength="500"
            placeholder="https://..."
            :disabled="editor.saving"
          />
        </div>

        <div class="field">
          <label class="field-label" for="project-repo">代码仓库地址（可选）</label>
          <input
            id="project-repo"
            v-model="form.repo_url"
            class="input"
            type="text"
            maxlength="500"
            placeholder="https://github.com/..."
            :disabled="editor.saving"
          />
        </div>

        <div class="field">
          <label class="field-label" for="project-sort">排序（数字越小越靠前）</label>
          <input
            id="project-sort"
            v-model.number="form.sort_order"
            class="input"
            type="number"
            min="0"
            max="9999"
            step="1"
            :disabled="editor.saving"
          />
        </div>

        <CoverField
          id="project-cover"
          v-model="form.cover_url"
          picker-title="选择项目封面"
          :disabled="editor.saving"
        />
      </div>
    </div>
  </form>
</template>

<script setup>
import { createProject, getAdminProject, updateProject } from '../../api/projects.js'
import { useSlugField } from '../../composables/useSlugField.js'
import CoverField from './CoverField.vue'
import EditorBar from './EditorBar.vue'
import EditorLoading from './EditorLoading.vue'
import MarkdownEditor from './MarkdownEditor.vue'
import StatusField from './StatusField.vue'
import { parseList } from './helpers.js'
import { useRecordEditor } from './useRecordEditor.js'

// 与服务器的限制一致。
const MAX_TECH = 12
const MAX_TECH_LENGTH = 30

const editor = useRecordEditor({
  kind: 'project',
  noun: '项目',
  routes: { create: 'admin-project-new', edit: 'admin-project-edit' },
  blank: () => ({
    title: '',
    slug: '',
    summary: '',
    description_md: '',
    cover_url: '',
    demo_url: '',
    repo_url: '',
    tech_stack: '',
    role: '',
    period: '',
    status: 'draft',
    sort_order: 0
  }),
  toForm: (project) => ({
    title: project.title,
    slug: project.slug,
    summary: project.summary,
    description_md: project.description_md,
    cover_url: project.cover_url || '',
    demo_url: project.demo_url || '',
    repo_url: project.repo_url || '',
    tech_stack: project.tech_stack.join(', '),
    role: project.role || '',
    period: project.period || '',
    status: project.status,
    sort_order: project.sort_order
  }),
  toPayload(values) {
    if (!values.title.trim()) return { error: '请输入项目名称。' }
    const slugError = slugField.validate()
    if (slugError) return { error: slugError }
    const order = Number(values.sort_order)
    if (values.sort_order === '' || !Number.isInteger(order) || order < 0 || order > 9999) {
      return { error: '排序需要是 0 到 9999 的整数。' }
    }
    const techStack = parseList(values.tech_stack)
    if (techStack.length > MAX_TECH) return { error: `技术栈最多填写 ${MAX_TECH} 项。` }
    const tooLong = techStack.find((name) => name.length > MAX_TECH_LENGTH)
    if (tooLong) return { error: `技术栈“${tooLong}”超过 ${MAX_TECH_LENGTH} 个字符。` }
    return {
      payload: {
        title: values.title.trim(),
        slug: slugField.normalized.value,
        summary: values.summary.trim(),
        description_md: values.description_md,
        cover_url: values.cover_url.trim() || null,
        demo_url: values.demo_url.trim() || null,
        repo_url: values.repo_url.trim() || null,
        // 这两项传空字符串表示清除，传 null 会保留原值。
        role: values.role.trim(),
        period: values.period.trim(),
        tech_stack: techStack,
        status: values.status,
        sort_order: order
      }
    }
  },
  load: getAdminProject,
  save: (id, payload) => (id === null ? createProject(payload) : updateProject(id, payload)),
  version: { field: 'updated_at', expected: 'expected_updated_at', code: 'PROJECT_STALE' },
  fields: [
    { key: 'title', label: '名称' },
    { key: 'slug', label: '地址' },
    { key: 'summary', label: '摘要' },
    { key: 'description_md', label: '说明' },
    { key: 'role', label: '角色' },
    { key: 'period', label: '时间' },
    { key: 'tech_stack', label: '技术栈' },
    { key: 'demo_url', label: '在线访问地址' },
    { key: 'repo_url', label: '代码仓库地址' },
    { key: 'cover_url', label: '封面' },
    { key: 'status', label: '状态', format: (v) => (v === 'published' ? '已发布' : '草稿') },
    { key: 'sort_order', label: '排序' }
  ],
  confirmSave: () => slugField.confirmChange()
})
const { form } = editor
const slugField = useSlugField({ form, record: () => editor.record, base: '/projects/' })
</script>

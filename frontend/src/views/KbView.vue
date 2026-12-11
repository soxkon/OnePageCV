<template>
  <section class="hm-page">
    <div class="page-narrow">
      <div class="hm-card">
        <div class="hm-card-hd">
          <div>
            <div class="hm-card-title">{{ authState.kbLabel }}</div>
            <div class="hm-sub">
              Markdown 文档管理（共 {{ docs.length }} 份） · 数据与另一密钥完全隔离
            </div>
          </div>
          <div class="row">
            <button class="btn btn-ai btn-sm" @click="openAiModal">✨ AI 录入</button>
            <button class="btn btn-primary btn-sm" @click="openDocModal(null)">新建文档</button>
          </div>
        </div>

        <div v-if="loadingList" class="hm-sub" style="text-align: center; padding: 28px">
          正在加载知识库文档...
        </div>

        <div v-else-if="docs.length === 0" class="hm-sub" style="text-align: center; padding: 28px">
          当前知识库暂无文档，请点击右上角「新建文档」或「✨ AI 录入」。
        </div>

        <div v-else>
          <div v-for="doc in docs" :key="doc.name" class="hm-list-item">
            <div style="min-width: 0; flex: 1">
              <div style="font-weight: 600; font-size: 14px">📄 {{ doc.name }}</div>
              <div class="hm-muted" style="margin-top: 2px; overflow: hidden; text-overflow: ellipsis; white-space: nowrap">
                {{ summaryOf(doc.content) }} · {{ doc.content.length }} 字 · {{ doc.updated_at }}
              </div>
            </div>
            <div class="row" style="flex-shrink: 0">
              <button class="btn btn-soft btn-sm" @click="openDocModal(doc)">编辑</button>
              <button class="btn btn-danger-soft btn-sm" @click="askDelete(doc)">删除</button>
            </div>
          </div>
        </div>
      </div>
    </div>

    <!-- 半模态弹窗 1：新建 / 编辑文档 -->
    <div v-if="docModal.open" class="hm-modal" @click.self="docModal.open = false">
      <div class="hm-sheet">
        <div class="hm-handle"></div>
        <div class="hm-card-title">{{ docModal.isNew ? '新建知识库文档' : '编辑知识库文档' }}</div>
        <label class="hm-label">文档名称</label>
        <input v-model="docModal.name" class="hm-input" placeholder="例如：项目.md" />

        <label class="hm-label">Markdown 内容</label>
        <textarea
          v-model="docModal.content"
          class="hm-textarea"
          style="min-height: 220px"
          placeholder="请输入 Markdown 内容"
        ></textarea>

        <div v-if="docModal.error" class="hm-err-box">{{ docModal.error }}</div>

        <div class="row between" style="margin-top: 16px">
          <button class="btn btn-neutral" @click="docModal.open = false">取消</button>
          <button class="btn btn-primary" :disabled="docModal.saving" @click="saveDoc">
            {{ docModal.saving ? '保存中...' : '保存文档' }}
          </button>
        </div>
      </div>
    </div>

    <!-- 半模态弹窗 2：删除确认 -->
    <div v-if="delModal.open" class="hm-modal" @click.self="delModal.open = false">
      <div class="hm-sheet">
        <div class="hm-handle"></div>
        <div class="hm-card-title">确认删除文档</div>
        <p class="hm-sub" style="margin-top: 8px">
          确定要从「{{ authState.kbLabel }}」中永久删除 <b>{{ delModal.name }}</b> 吗？删除后无法恢复。
        </p>
        <div class="row between" style="margin-top: 18px">
          <button class="btn btn-neutral" @click="delModal.open = false">取消</button>
          <button class="btn btn-danger-soft" :disabled="delModal.deleting" @click="confirmDelete">
            {{ delModal.deleting ? '删除中...' : '确认删除' }}
          </button>
        </div>
      </div>
    </div>

    <!-- 半模态弹窗 3：AI 智能录入 -->
    <div v-if="aiModal.open" class="hm-modal" @click.self="aiModal.open = false">
      <div class="hm-sheet">
        <div class="hm-handle"></div>
        <div class="hm-card-hd" style="margin-bottom: 4px">
          <span class="hm-card-title">✨ AI 智能录入知识库</span>
          <span class="hm-muted">不编造 · 先预览确认再写入</span>
        </div>
        <label class="hm-label">粘贴一段经历、技能或个人情况（口语或长文本均可）</label>
        <textarea
          v-model="aiModal.rawText"
          class="hm-textarea"
          placeholder="例如：去年7月到今年7月我在某科技公司担任数据分析开发工程师，主要用SQL和Python做销售自动化日报，耗时减少65%..."
        ></textarea>

        <div class="row" style="margin-top: 10px">
          <button class="btn btn-ai btn-sm" :disabled="aiModal.converting" @click="runAiConvert">
            {{ aiModal.converting ? 'AI 转换中...' : '✨ AI 转换' }}
          </button>
        </div>

        <div v-if="aiModal.error" class="hm-err-box">{{ aiModal.error }}</div>

        <div v-if="aiModal.previewReady" style="margin-top: 14px">
          <label class="hm-label">目标文档</label>
          <select v-model="aiModal.targetSelect" class="hm-select">
            <option v-for="d in docs" :key="d.name" :value="d.name">{{ d.name }}</option>
            <option value="__custom__">+ 新建自定义文档</option>
          </select>

          <input
            v-if="aiModal.targetSelect === '__custom__'"
            v-model="aiModal.customDocName"
            class="hm-input"
            style="margin-top: 8px"
            placeholder="输入新文档名称，如：实习经历.md"
          />

          <label class="hm-label">待写入的 Markdown 预览（可先人工修改）</label>
          <textarea v-model="aiModal.markdown" class="hm-textarea" style="min-height: 150px"></textarea>

          <div class="row between" style="margin-top: 16px">
            <button class="btn btn-neutral" @click="aiModal.open = false">取消</button>
            <button class="btn btn-primary" :disabled="aiModal.writing" @click="confirmAiWrite">
              {{ aiModal.writing ? '写入中...' : '确认写入知识库' }}
            </button>
          </div>
        </div>
      </div>
    </div>
  </section>
</template>

<script setup>
import { onMounted, reactive, ref } from 'vue'
import { apiFetch } from '../api/http'
import { authState, showToast } from '../stores/auth'

const docs = ref([])
const loadingList = ref(false)

const docModal = reactive({
  open: false,
  isNew: true,
  oldName: '',
  name: '',
  content: '',
  saving: false,
  error: '',
})

const delModal = reactive({
  open: false,
  name: '',
  deleting: false,
})

const aiModal = reactive({
  open: false,
  rawText: '',
  converting: false,
  writing: false,
  previewReady: false,
  targetSelect: '',
  customDocName: '',
  markdown: '',
  error: '',
})

function summaryOf(text) {
  const firstLine = (text || '')
    .split('\n')
    .map((l) => l.replace(/^#+\s*/, '').trim())
    .find(Boolean)
  if (!firstLine) return '空文档'
  return firstLine.length > 34 ? firstLine.slice(0, 34) + '…' : firstLine
}

async function fetchDocs() {
  loadingList.value = true
  try {
    docs.value = await apiFetch('/api/kb/docs')
  } catch (err) {
    showToast(err.message || '加载文档失败')
  } finally {
    loadingList.value = false
  }
}

function openDocModal(doc) {
  docModal.error = ''
  if (!doc) {
    docModal.isNew = true
    docModal.oldName = ''
    docModal.name = ''
    docModal.content = '# 标题\n- '
  } else {
    docModal.isNew = false
    docModal.oldName = doc.name
    docModal.name = doc.name
    docModal.content = doc.content
  }
  docModal.open = true
}

async function saveDoc() {
  docModal.error = ''
  if (!docModal.name.trim()) {
    docModal.error = '请输入文档名称'
    return
  }
  docModal.saving = true
  try {
    if (docModal.isNew) {
      await apiFetch('/api/kb/docs', {
        method: 'POST',
        body: JSON.stringify({
          name: docModal.name,
          content: docModal.content,
          append: false,
        }),
      })
    } else {
      await apiFetch('/api/kb/docs', {
        method: 'PUT',
        body: JSON.stringify({
          old_name: docModal.oldName,
          name: docModal.name,
          content: docModal.content,
        }),
      })
    }
    docModal.open = false
    showToast('文档已保存')
    await fetchDocs()
  } catch (err) {
    docModal.error = err.message || '保存失败'
  } finally {
    docModal.saving = false
  }
}

function askDelete(doc) {
  delModal.name = doc.name
  delModal.open = true
}

async function confirmDelete() {
  delModal.deleting = true
  try {
    await apiFetch(`/api/kb/docs/${encodeURIComponent(delModal.name)}`, {
      method: 'DELETE',
    })
    delModal.open = false
    showToast('已删除文档')
    await fetchDocs()
  } catch (err) {
    showToast(err.message || '删除失败')
  } finally {
    delModal.deleting = false
  }
}

function openAiModal() {
  aiModal.error = ''
  aiModal.rawText = ''
  aiModal.previewReady = false
  aiModal.markdown = ''
  aiModal.targetSelect = docs.value[0]?.name || '__custom__'
  aiModal.customDocName = '补充经验.md'
  aiModal.open = true
}

async function runAiConvert() {
  aiModal.error = ''
  if (!aiModal.rawText.trim()) {
    aiModal.error = '请先粘贴或输入一段描述'
    return
  }
  aiModal.converting = true
  try {
    const res = await apiFetch('/api/kb/ai-convert', {
      method: 'POST',
      body: JSON.stringify({ raw_text: aiModal.rawText }),
    })
    const matched = docs.value.find((d) => d.name === res.target_doc)
    if (matched) {
      aiModal.targetSelect = matched.name
    } else {
      aiModal.targetSelect = '__custom__'
      aiModal.customDocName = res.target_doc || '补充经验.md'
    }
    aiModal.markdown = res.markdown || ''
    aiModal.previewReady = true
  } catch (err) {
    aiModal.error = err.message || 'AI 转换失败'
  } finally {
    aiModal.converting = false
  }
}

async function confirmAiWrite() {
  aiModal.error = ''
  const targetName =
    aiModal.targetSelect === '__custom__' ? aiModal.customDocName.trim() : aiModal.targetSelect
  if (!targetName) {
    aiModal.error = '请指定要写入的目标文档名称'
    return
  }
  if (!aiModal.markdown.trim()) {
    aiModal.error = '待写入的内容不能为空'
    return
  }
  aiModal.writing = true
  try {
    await apiFetch('/api/kb/docs', {
      method: 'POST',
      body: JSON.stringify({
        name: targetName,
        content: aiModal.markdown,
        append: true,
      }),
    })
    aiModal.open = false
    showToast(`已写入知识库「${targetName.endsWith('.md') ? targetName : targetName + '.md'}」`)
    await fetchDocs()
  } catch (err) {
    aiModal.error = err.message || '写入失败'
  } finally {
    aiModal.writing = false
  }
}

onMounted(fetchDocs)
</script>

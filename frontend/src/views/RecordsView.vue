<template>
  <section class="hm-page">
    <div class="page-narrow">
      <div
        v-if="authState.role !== 'owner' || forbidden"
        class="hm-card"
        style="text-align: center; padding: 48px 20px"
      >
        <div style="font-size: 40px; margin-bottom: 10px">🔒</div>
        <div class="hm-card-title">无权限访问</div>
        <p class="hm-sub" style="margin-top: 6px">演示密钥无法查看求职者的投递记录与公司对照表。</p>
        <button class="btn btn-soft" style="margin-top: 16px" @click="router.push('/')">返回生成简历</button>
      </div>

      <div v-else class="hm-card">
        <div class="hm-card-hd">
          <div>
            <div class="hm-card-title">投递记录对照表</div>
            <div class="hm-sub">仅本人密钥可见 · 通过简历页脚编号反查投递公司（共 {{ records.length }} 条）</div>
          </div>
        </div>

        <input
          v-model="searchQuery"
          class="hm-input"
          placeholder="输入简历页脚编号（如 FHVQ）、公司名或岗位搜索"
        />

        <div v-if="loading" class="hm-sub" style="text-align: center; padding: 28px">
          正在加载投递记录...
        </div>

        <div v-else-if="filteredRecords.length === 0" class="hm-muted" style="text-align: center; padding: 28px">
          {{ records.length === 0 ? '暂无投递记录，在「简历预览」页点击导出 PDF 后会自动记录编号与公司对应关系。' : '未找到匹配的投递记录' }}
        </div>

        <div v-else style="margin-top: 8px">
          <div v-for="rec in filteredRecords" :key="rec.code" class="hm-list-item">
            <div style="min-width: 0; flex: 1">
              <div class="row" style="gap: 8px">
                <span class="badge badge-ok" style="font-family: monospace; font-size: 12px">
                  No.{{ rec.code }}
                </span>
                <b style="font-size: 14.5px">{{ rec.company || '未填写公司' }}</b>
              </div>
              <div class="hm-muted" style="margin-top: 4px">
                {{ rec.job_title }}<template v-if="rec.salary"> · 💰 {{ rec.salary }}</template> · {{ rec.date }}
              </div>
            </div>
            <div class="row" style="flex-shrink: 0">
              <button class="btn btn-soft btn-sm" @click="openRecordPreview(rec)">查看简历</button>
              <button class="btn btn-danger-soft btn-sm" @click="askDelete(rec)">删除</button>
            </div>
          </div>
        </div>
      </div>
    </div>

    <!-- 半模态弹窗：删除确认 -->
    <div v-if="delModal.open" class="hm-modal" @click.self="delModal.open = false">
      <div class="hm-sheet">
        <div class="hm-handle"></div>
        <div class="hm-card-title">确认删除投递记录</div>
        <p class="hm-sub" style="margin-top: 8px">
          确定要删除编号 <b>No.{{ delModal.code }}</b>（{{ delModal.company }}）的记录吗？
        </p>
        <div class="row between" style="margin-top: 18px">
          <button class="btn btn-neutral" @click="delModal.open = false">取消</button>
          <button class="btn btn-danger-soft" :disabled="delModal.deleting" @click="confirmDelete">
            {{ delModal.deleting ? '删除中...' : '确认删除' }}
          </button>
        </div>
      </div>
    </div>
  </section>
</template>

<script setup>
import { computed, onMounted, reactive, ref } from 'vue'
import { useRouter } from 'vue-router'
import { apiFetch } from '../api/http'
import { authState, showToast } from '../stores/auth'
import { restoreFromRecord } from '../stores/wizard'

const router = useRouter()
const records = ref([])
const loading = ref(false)
const forbidden = ref(false)
const searchQuery = ref('')

const delModal = reactive({
  open: false,
  code: '',
  company: '',
  deleting: false,
})

const filteredRecords = computed(() => {
  const q = searchQuery.value.trim().toLowerCase()
  if (!q) return records.value
  return records.value.filter((r) => {
    const code = String(r.code || '').toLowerCase()
    const comp = String(r.company || '').toLowerCase()
    const job = String(r.job_title || '').toLowerCase()
    const sal = String(r.salary || '').toLowerCase()
    return code.includes(q) || comp.includes(q) || job.includes(q) || sal.includes(q)
  })
})

async function fetchRecords() {
  if (authState.role !== 'owner') {
    forbidden.value = true
    return
  }
  loading.value = true
  try {
    records.value = await apiFetch('/api/records')
  } catch (err) {
    if (err.status === 403) {
      forbidden.value = true
    } else {
      showToast(err.message || '加载投递记录失败')
    }
  } finally {
    loading.value = false
  }
}

function openRecordPreview(rec) {
  restoreFromRecord(rec)
  showToast(`已载入 No.${rec.code}（${rec.company}）简历快照`)
  router.push('/preview')
}

function askDelete(rec) {
  delModal.code = rec.code
  delModal.company = rec.company || '未填写公司'
  delModal.open = true
}

async function confirmDelete() {
  delModal.deleting = true
  try {
    await apiFetch(`/api/records/${encodeURIComponent(delModal.code)}`, {
      method: 'DELETE',
    })
    delModal.open = false
    showToast(`已删除记录 No.${delModal.code}`)
    await fetchRecords()
  } catch (err) {
    showToast(err.message || '删除失败')
  } finally {
    delModal.deleting = false
  }
}

onMounted(fetchRecords)
</script>

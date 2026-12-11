<template>
  <section class="hm-page">
    <div class="page-wide">
      <!-- 投递信息（仅系统内可见，不印在简历纸面上） -->
      <div class="pv-meta no-print">
        <label class="pv-meta-field">
          <span>🏢 投递公司</span>
          <input
            v-model="wizardState.company"
            class="pv-meta-input"
            placeholder="填写后作 PDF 文件名"
          />
        </label>
        <label class="pv-meta-field">
          <span>💰 薪资</span>
          <input
            v-model="wizardState.salary"
            class="pv-meta-input"
            style="width: 115px"
            placeholder="可留空"
          />
        </label>
        <span class="pv-meta-export">
          📄 导出文件名：<b>{{ exportFileTitle }}.pdf</b>（不印在简历上）
        </span>
      </div>
      <!-- 排版饱满度与双向调控状态条 -->
      <div class="pv-status" :class="layoutStatus.cls">
        <span>{{ layoutStatus.text }}</span>
        <div class="row">
          <button
            v-if="layoutStatus.cls === 'under'"
            class="btn btn-ai btn-sm"
            :disabled="adjusting"
            @click="adjustLength('expand')"
          >
            {{ adjusting ? '✨ AI 充实中...' : '✨ AI 充实排满' }}
          </button>
          <button
            v-if="layoutStatus.cls === 'over'"
            class="btn btn-ai btn-sm"
            :disabled="adjusting"
            @click="adjustLength('shorten')"
          >
            {{ adjusting ? '✨ AI 精简中...' : '✨ AI 精简至一页' }}
          </button>
        </div>
      </div>

      <!-- 预览工具栏 -->
      <div class="pv-toolbar">
        <div class="row">
          <span class="hm-sub">💡 点击简历任意板块可弹窗精修；或开启：</span>
          <label class="hm-switch-wrap" @click="toggleInlineEdit">
            <span class="hm-switch" :class="{ on: inlineEdit }"></span>
            <span>纸面直改</span>
          </label>
        </div>
        <div class="row pv-actions">
          <button class="btn btn-neutral btn-sm" @click="reloadFromKb">同步知识库</button>
          <button class="btn btn-neutral btn-sm" @click="router.push('/')">返回向导</button>
          <button class="btn btn-neutral btn-sm" :disabled="exporting" @click="printPdf">
            🖨️ 打印
          </button>
          <button class="btn btn-primary btn-sm" :disabled="exporting" @click="exportPdf">
            {{ exporting ? '生成 1 页 PDF...' : '导出 PDF' }}
          </button>
        </div>
      </div>

      <!-- A4 纸张缩放舞台 -->
      <div ref="stageRef" class="paper-stage" :style="{ height: stageHeight }">
        <div
          class="paper-scale-box"
          :style="{
            transform: `scale(${paperScale})`,
            width: '794px',
            height: `${1122 * paperScale}px`,
          }"
        >
          <div
            ref="paperRef"
            class="paper"
            :class="{ 'inline-editing': inlineEdit }"
          >
            <!-- 页眉 -->
            <div class="r-head">
              <div class="r-title">个人简历</div>
              <div class="r-en">PERSONAL RESUME</div>
              <div class="r-qr" :data-qr-url="qrTargetUrl" title="手机扫码访问体验工具">
                <img v-if="qrDataUrl" :src="qrDataUrl" alt="网站二维码" />
              </div>
            </div>

            <!-- 1. 个人信息（绝不写目标公司名） -->
            <div class="r-sec editable-hint" data-sec="info" @click="onSectionClick('info')">
              <span class="r-edit-pill">✏️ 编辑</span>
              <div class="r-sec-bar"><b>个人信息</b><i></i></div>
              <div class="r-sec-body">
                <div class="r-info-grid">
                  <div class="r-info-item">
                    <span class="r-info-ico"><svg viewBox="0 0 16 16"><path d="M8 8a3 3 0 1 0 0-6 3 3 0 0 0 0 6zm-5 6a5 5 0 0 1 10 0H3z" /></svg></span>
                    <span>姓 名：{{ wizardState.personalInfo.name || '未填写' }}</span>
                  </div>
                  <div class="r-info-item">
                    <span class="r-info-ico"><svg viewBox="0 0 16 16"><path d="M8 1a5 5 0 0 0-5 5c0 3.5 5 9 5 9s5-5.5 5-9a5 5 0 0 0-5-5zm0 7a2 2 0 1 1 0-4 2 2 0 0 1 0 4z" /></svg></span>
                    <span>籍 贯：{{ wizardState.personalInfo.origin || '未填写' }}</span>
                  </div>
                  <div class="r-photo">
                    <img v-if="wizardState.photo" :src="wizardState.photo" alt="证件照" />
                    <svg v-else viewBox="0 0 80 100" width="80" height="100">
                      <circle cx="40" cy="36" r="18" fill="#FFF" opacity=".92" />
                      <path d="M12 96c2-20 14-30 28-30s26 10 28 30z" fill="#FFF" opacity=".92" />
                    </svg>
                  </div>
                  <div class="r-info-item">
                    <span class="r-info-ico"><svg viewBox="0 0 16 16"><path d="M3 2v1H2a1 1 0 0 0-1 1v9a1 1 0 0 0 1 1h12a1 1 0 0 0 1-1V4a1 1 0 0 0-1-1h-1V2h-2v1H5V2H3zm0 4h10v6H3V6z" /></svg></span>
                    <span>出生年月：{{ wizardState.personalInfo.birth || '未填写' }}</span>
                  </div>
                  <div class="r-info-item">
                    <span class="r-info-ico"><svg viewBox="0 0 16 16"><path d="M8 2L1 5.5 8 9l7-3.5L8 2zm-5 5.5v3.8L8 14l5-2.7V7.5L8 10 3 7.5z" /></svg></span>
                    <span>毕业院校：{{ wizardState.personalInfo.school || '未填写' }}</span>
                  </div>
                  <div class="r-info-item">
                    <span class="r-info-ico"><svg viewBox="0 0 16 16"><path d="M3 2h3l1 3-1.5 1a8 8 0 0 0 4.5 4.5L11 9l3 1v3c-6 1-11-4-11-11z" /></svg></span>
                    <span>手机号码：{{ wizardState.personalInfo.phone || '未填写' }}</span>
                  </div>
                  <div class="r-info-item">
                    <span class="r-info-ico"><svg viewBox="0 0 16 16"><path d="M2 3h12a1 1 0 0 1 1 1v8a1 1 0 0 1-1 1H2a1 1 0 0 1-1-1V4a1 1 0 0 1 1-1zm0 2l6 4 6-4v7H2V5z" /></svg></span>
                    <span>邮 箱：{{ wizardState.personalInfo.email || '未填写' }}</span>
                  </div>
                  <div class="r-info-item" style="grid-column: 1 / 3">
                    <span class="r-info-ico"><svg viewBox="0 0 16 16"><path d="M6 2h4l1 2h3v9H2V4h3l1-2z" /></svg></span>
                    <span>求职意向：<b>{{ wizardState.selectedJob || '数据分析工程师' }}</b></span>
                  </div>
                </div>
              </div>
            </div>

            <!-- 2~5. 正文四大板块（工作经历 → 核心技能 → 项目经历 → 教育背景） -->
            <div
              v-for="sec in bodySectionConfigs"
              :key="sec.key"
              class="r-sec editable-hint"
              :data-sec="sec.key"
              @click="onSectionClick(sec.key)"
            >
              <span class="r-edit-pill">✏️ 编辑</span>
              <div class="r-sec-bar"><b>{{ sec.title }}</b><i></i></div>
              <div
                :ref="(el) => setBodyElRef(sec.key, el)"
                class="r-sec-body"
                :contenteditable="inlineEdit ? 'true' : 'false'"
                @input="onInlineInput(sec.key, $event)"
              ></div>
            </div>

            <!-- 页脚：GitHub 链接 + 仅本人可见的随机编号 -->
            <div class="r-foot">
              <a :href="githubHref" target="_blank" rel="noopener">{{ githubLabel }}</a>
              <span v-if="authState.role === 'owner'">No.{{ wizardState.resumeCode }}</span>
            </div>
          </div>
        </div>
      </div>
    </div>

    <!-- 半模态弹窗：点击任意板块人工修改 -->
    <div v-if="editModal.open" class="hm-modal" @click.self="editModal.open = false">
      <div class="hm-sheet">
        <div class="hm-handle"></div>
        <div class="hm-card-hd">
          <span class="hm-card-title">{{ editModal.secKey === 'info' ? '编辑个人信息' : `人工修改 · ${editModal.title}` }}</span>
          <span class="hm-sub">保存后实时更新一页排版</span>
        </div>

        <div v-if="editModal.secKey === 'info'">
          <div class="row" style="gap: 10px">
            <div style="flex: 1">
              <label class="hm-label">姓名</label>
              <input v-model="editModal.info.name" class="hm-input" />
            </div>
            <div style="flex: 1">
              <label class="hm-label">籍贯</label>
              <input v-model="editModal.info.origin" class="hm-input" />
            </div>
          </div>
          <div class="row" style="gap: 10px">
            <div style="flex: 1">
              <label class="hm-label">出生年月</label>
              <input v-model="editModal.info.birth" class="hm-input" />
            </div>
            <div style="flex: 1">
              <label class="hm-label">毕业院校</label>
              <input v-model="editModal.info.school" class="hm-input" />
            </div>
          </div>
          <div class="row" style="gap: 10px">
            <div style="flex: 1">
              <label class="hm-label">手机号码</label>
              <input v-model="editModal.info.phone" class="hm-input" />
            </div>
            <div style="flex: 1">
              <label class="hm-label">邮箱</label>
              <input v-model="editModal.info.email" class="hm-input" />
            </div>
          </div>
          <label class="hm-label">求职意向（仅展示岗位，不展示公司名）</label>
          <input v-model="editModal.job" class="hm-input" />
          <div class="row" style="margin-top: 12px">
            <label class="btn btn-soft btn-sm" style="cursor: pointer">
              上传 / 更换证件照
              <input type="file" accept="image/*" style="display: none" @change="onPickPhoto" />
            </label>
          </div>
        </div>

        <div v-else>
          <textarea
            v-model="editModal.text"
            class="hm-textarea"
            style="min-height: 200px"
            placeholder="请输入板块内容，可输入口语后点击下方「✨ 一键优化」"
          ></textarea>
          <div class="row" style="margin-top: 10px">
            <button class="btn btn-ai btn-sm" :disabled="editModal.polishing" @click="polishModal('polish')">
              {{ editModal.polishing ? 'AI 处理中...' : '✨ 一键优化' }}
            </button>
            <button class="btn btn-soft btn-sm" :disabled="editModal.polishing" @click="polishModal('shorten')">
              ✂️ 缩减篇幅
            </button>
          </div>
          <div v-if="editModal.error" class="hm-err-box">{{ editModal.error }}</div>
        </div>

        <div class="row between" style="margin-top: 16px">
          <button class="btn btn-neutral" @click="editModal.open = false">取消</button>
          <button class="btn btn-primary" @click="saveModalEdit">保存修改</button>
        </div>
      </div>
    </div>
  </section>
</template>

<script setup>
import { computed, nextTick, onBeforeUnmount, onMounted, reactive, ref, watchEffect } from 'vue'
import { useRouter } from 'vue-router'
import QRCode from 'qrcode'
import { domToJpeg } from 'modern-screenshot'
import { jsPDF } from 'jspdf'
import { apiFetch } from '../api/http'
import { authState, showToast } from '../stores/auth'
import {
  compressImageFile,
  ensureResumeCode,
  getActiveSectionText,
  loadWizardProgress,
  wizardState,
} from '../stores/wizard'

const router = useRouter()

const bodySectionConfigs = [
  { key: 'work', title: '工作经历' },
  { key: 'skill', title: '核心技能' },
  { key: 'project', title: '项目经历' },
  { key: 'edu', title: '教育背景' },
]

const stageRef = ref(null)
const paperRef = ref(null)
const bodyElMap = {}

const paperScale = ref(1)
const stageHeight = ref('1150px')
const inlineEdit = ref(false)
const adjusting = ref(false)
const exporting = ref(false)
const qrDataUrl = ref('')
const initialDocTitle = document.title

const layoutStatus = reactive({
  cls: 'ok',
  pct: 96,
  text: '✅ 一页 A4 已饱满排满（版面填充 96%）',
})

const editModal = reactive({
  open: false,
  secKey: '',
  title: '',
  text: '',
  job: '',
  info: {
    name: '',
    origin: '',
    birth: '',
    school: '',
    phone: '',
    email: '',
  },
  polishing: false,
  error: '',
})

const githubHref = computed(() => authState.githubUrl || 'https://github.com/soxkon/OnePageCV')
const githubLabel = computed(() => githubHref.value.replace(/^https?:\/\//, ''))

const exportFileTitle = computed(() => {
  const company = (wizardState.company || '').trim()
  const name = (wizardState.personalInfo.name || '').trim() || '简历'
  const job = (wizardState.selectedJob || '').trim() || '数据分析工程师'
  const raw = company && company !== '未填写公司' ? company : `${name}_${job}`
  return raw.replace(/[\\/:*?"<>|]/g, '_').trim() || '简历'
})

watchEffect(() => {
  document.title = exportFileTitle.value
})

const qrTargetUrl = computed(() => {
  const base = (authState.siteUrl || window.location.origin).replace(/\/$/, '')
  const demoKey = authState.demoKey || 'demo2026'
  if (authState.role === 'owner' && wizardState.resumeCode) {
    return `${base}/?key=${encodeURIComponent(demoKey)}&v=${encodeURIComponent(wizardState.resumeCode)}`
  }
  return `${base}/?key=${encodeURIComponent(demoKey)}`
})

function setBodyElRef(key, el) {
  if (el) bodyElMap[key] = el
}

function syncBodyDomFromState() {
  for (const sec of bodySectionConfigs) {
    const el = bodyElMap[sec.key]
    if (el) {
      el.innerText = getActiveSectionText(sec.key)
    }
  }
}

async function generateQr() {
  try {
    qrDataUrl.value = await QRCode.toDataURL(qrTargetUrl.value, {
      width: 140,
      margin: 1,
      color: { dark: '#111827', light: '#FFFFFF' },
    })
  } catch {
    qrDataUrl.value = ''
  }
}

function fitPaper() {
  const stage = stageRef.value
  if (!stage) return
  const availW = Math.max(260, stage.clientWidth - 28)
  const scale = Math.min(1, availW / 794)
  paperScale.value = scale
  stageHeight.value = `${Math.round(1122 * scale + 28)}px`
}

function applyLayoutVars(paper, cfg) {
  paper.style.setProperty('--r-fs', `${cfg.fs.toFixed(2)}px`)
  paper.style.setProperty('--r-lh', cfg.lh.toFixed(2))
  paper.style.setProperty('--r-sec-mt', `${cfg.mt.toFixed(1)}px`)
  paper.style.setProperty('--r-body-py', `${cfg.py.toFixed(1)}px`)
}

function lerpCfg(a, b, t) {
  return {
    fs: a.fs + (b.fs - a.fs) * t,
    lh: a.lh + (b.lh - a.lh) * t,
    mt: a.mt + (b.mt - a.mt) * t,
    py: a.py + (b.py - a.py) * t,
  }
}

function measurePaperBottom() {
  const paper = paperRef.value
  if (!paper) return 0
  const secs = paper.querySelectorAll('.r-sec')
  const lastSec = secs[secs.length - 1]
  return lastSec ? lastSec.offsetTop + lastSec.offsetHeight : 0
}

function autoLayoutPaper() {
  const paper = paperRef.value
  if (!paper) return

  const STD = { fs: 13.8, lh: 1.66, mt: 13, py: 7 }
  const MAX = { fs: 14.6, lh: 1.84, mt: 22, py: 10.5 }
  const MIN = { fs: 12.6, lh: 1.48, mt: 8, py: 5 }
  const MAX_CONTENT_Y = 1068

  applyLayoutVars(paper, STD)
  let bottom = measurePaperBottom()

  if (bottom < 1050) {
    let chosen = STD
    for (let i = 1; i <= 14; i++) {
      const cfg = lerpCfg(STD, MAX, i / 14)
      applyLayoutVars(paper, cfg)
      const b = measurePaperBottom()
      if (b <= 1064) chosen = cfg
      else break
    }
    applyLayoutVars(paper, chosen)
    bottom = measurePaperBottom()
  } else if (bottom > MAX_CONTENT_Y) {
    let chosen = MIN
    for (let i = 1; i <= 14; i++) {
      const cfg = lerpCfg(STD, MIN, i / 14)
      applyLayoutVars(paper, cfg)
      const b = measurePaperBottom()
      if (b <= MAX_CONTENT_Y) {
        chosen = cfg
        break
      }
    }
    applyLayoutVars(paper, chosen)
    bottom = measurePaperBottom()
  }

  const pct = Math.round((bottom / MAX_CONTENT_Y) * 100)
  layoutStatus.pct = pct
  if (bottom > MAX_CONTENT_Y) {
    const overLines = Math.max(1, Math.ceil((bottom - MAX_CONTENT_Y) / 20))
    layoutStatus.cls = 'over'
    layoutStatus.text = `⚠️ 内容超出一页约 ${overLines} 行（占用 ${pct}%），导出将跨页`
  } else if (bottom < 945) {
    layoutStatus.cls = 'under'
    layoutStatus.text = `📐 当前内容偏少（版面填充 ${pct}%），底部留白较多`
  } else {
    layoutStatus.cls = 'ok'
    layoutStatus.text = `✅ 一页 A4 已饱满排满（版面填充 ${pct}%）`
  }
}

function toggleInlineEdit() {
  inlineEdit.value = !inlineEdit.value
  showToast(inlineEdit.value ? '已开启「纸面直改」，直接在纸面文字上点击修改' : '已关闭纸面直改')
}

function onSectionClick(secKey) {
  if (inlineEdit.value && secKey !== 'info') return
  openEditModal(secKey)
}

function onInlineInput(secKey, ev) {
  const val = ev.target.innerText
  wizardState.sections[secKey].mode = 'manual'
  wizardState.sections[secKey].manual = val
  autoLayoutPaper()
}

function openEditModal(secKey) {
  editModal.secKey = secKey
  editModal.error = ''
  if (secKey === 'info') {
    editModal.title = '个人信息'
    editModal.info = { ...wizardState.personalInfo }
    editModal.job = wizardState.selectedJob || '数据分析工程师'
  } else {
    editModal.title = wizardState.sections[secKey].title
    editModal.text = getActiveSectionText(secKey)
  }
  editModal.open = true
}

async function polishModal(mode) {
  editModal.error = ''
  if (!editModal.text.trim()) {
    editModal.error = '请先输入内容'
    return
  }
  editModal.polishing = true
  try {
    const res = await apiFetch('/api/wizard/polish', {
      method: 'POST',
      body: JSON.stringify({
        section_title: editModal.title,
        text: editModal.text,
        job_title: wizardState.selectedJob,
        mode,
      }),
    })
    editModal.text = res.text || editModal.text
    showToast(mode === 'shorten' ? '已缩减篇幅，请确认后保存' : '✨ 已完成一键优化，请确认后保存')
  } catch (err) {
    editModal.error = err.message || '优化失败'
  } finally {
    editModal.polishing = false
  }
}

async function saveModalEdit() {
  if (editModal.secKey === 'info') {
    wizardState.personalInfo = { ...editModal.info }
    wizardState.selectedJob = editModal.job.trim() || wizardState.selectedJob || '数据分析工程师'
  } else {
    const k = editModal.secKey
    wizardState.sections[k].mode = 'manual'
    wizardState.sections[k].manual = editModal.text
  }
  editModal.open = false
  syncBodyDomFromState()
  await nextTick()
  autoLayoutPaper()
  showToast('修改已实时应用到一页简历预览')
}

async function onPickPhoto(ev) {
  const file = ev.target.files && ev.target.files[0]
  if (!file) return
  try {
    const dataUrl = await compressImageFile(file, 480, 0.85)
    await apiFetch('/api/wizard/photo', {
      method: 'POST',
      body: JSON.stringify({ data_url: dataUrl }),
    })
    wizardState.photo = dataUrl
    showToast('证件照已更新')
  } catch (err) {
    showToast(err.message || '证件照上传失败')
  } finally {
    ev.target.value = ''
  }
}

async function adjustLength(mode, { isAuto = false } = {}) {
  adjusting.value = true
  if (isAuto) {
    layoutStatus.text =
      mode === 'shorten'
        ? '✨ 检测到内容超出一页，AI 正在自动精简至一页...'
        : '✨ 检测到版面留白，AI 正在基于知识库自动充实排满...'
  }
  try {
    const sections = {}
    for (const sec of bodySectionConfigs) {
      sections[sec.key] = getActiveSectionText(sec.key)
    }
    const skipped = (wizardState.matches || []).filter((m) => m.decision === 'skip').map((m) => m.req)
    const res = await apiFetch('/api/wizard/adjust-length', {
      method: 'POST',
      body: JSON.stringify({
        job_title: wizardState.selectedJob || '数据分析工程师',
        mode,
        current_percentage: layoutStatus.pct,
        sections,
        skipped_requirements: skipped,
      }),
    })
    const updated = res.sections || {}
    for (const sec of bodySectionConfigs) {
      if (updated[sec.key] !== undefined) {
        wizardState.sections[sec.key].mode = 'manual'
        wizardState.sections[sec.key].manual = updated[sec.key]
      }
    }
    syncBodyDomFromState()
    await nextTick()
    autoLayoutPaper()
    if (!isAuto && mode === 'shorten' && layoutStatus.cls === 'over') {
      layoutStatus.text = '✨ 内容较多，AI 正在进行第 2 轮深度精简...'
      await adjustLength('shorten', { isAuto: true })
      return
    }
    showToast(
      mode === 'shorten'
        ? (isAuto ? '✨ 已自动精简并适配为一页饱满排版' : '✨ AI 已精简篇幅至一页内')
        : (isAuto ? '✨ 已自动充实并铺满一页 A4' : '✨ AI 已基于知识库充实排满')
    )
  } catch (err) {
    showToast(err.message || '篇幅调整失败')
  } finally {
    adjusting.value = false
  }
}

async function autoFitIfNeeded() {
  if (!wizardState.autoFitPending) return
  wizardState.autoFitPending = false
  for (let round = 0; round < 2; round++) {
    if (layoutStatus.cls === 'ok') break
    if (layoutStatus.cls === 'over') {
      await adjustLength('shorten', { isAuto: true })
    } else if (layoutStatus.cls === 'under') {
      await adjustLength('expand', { isAuto: true })
    } else {
      break
    }
  }
}

async function ensureFitsOnePageForExport() {
  const paper = paperRef.value
  if (!paper) return
  autoLayoutPaper()
  if (measurePaperBottom() > 1180) {
    await adjustLength('shorten', { isAuto: true })
  }
  let bottom = measurePaperBottom()
  if (bottom <= 1068) return

  const MIN = { fs: 12.6, lh: 1.48, mt: 8, py: 5 }
  const EXPORT_MIN = { fs: 10.2, lh: 1.26, mt: 4, py: 2 }
  let chosen = EXPORT_MIN
  for (let i = 1; i <= 18; i++) {
    const cfg = lerpCfg(MIN, EXPORT_MIN, i / 18)
    applyLayoutVars(paper, cfg)
    const b = measurePaperBottom()
    if (b <= 1068) {
      chosen = cfg
      break
    }
  }
  applyLayoutVars(paper, chosen)
  bottom = measurePaperBottom()
  const pct = Math.min(100, Math.round((bottom / 1068) * 100))
  layoutStatus.pct = pct
  if (bottom <= 1068) {
    layoutStatus.cls = 'ok'
    layoutStatus.text = `✅ 已紧凑适配为一页 A4（版面填充 ${pct}%）`
  }
}

async function persistRecordIfOwner() {
  if (authState.role !== 'owner') return ''
  const code = ensureResumeCode(false)
  const job = (wizardState.selectedJob || '').trim() || '数据分析工程师'
  const company = (wizardState.company || '').trim()
  const sectionsSnapshot = {}
  for (const sec of bodySectionConfigs) {
    sectionsSnapshot[sec.key] = getActiveSectionText(sec.key)
  }
  await apiFetch('/api/records', {
    method: 'POST',
    body: JSON.stringify({
      code,
      company,
      salary: (wizardState.salary || '').trim(),
      job_title: job,
      personal_info: wizardState.personalInfo,
      photo: wizardState.photo || '',
      sections: sectionsSnapshot,
    }),
  })
  return code
}

async function exportPdf() {
  const fileTitle = exportFileTitle.value
  exporting.value = true
  try {
    await ensureFitsOnePageForExport()
    const code = await persistRecordIfOwner()
    await nextTick()
    const paper = paperRef.value
    if (!paper) throw new Error('未找到简历画布')

    const imgData = await domToJpeg(paper, {
      width: 794,
      height: 1122,
      scale: 3,
      quality: 0.95,
      backgroundColor: '#FFFFFF',
      style: {
        boxShadow: 'none',
        transform: 'none',
        margin: '0',
      },
      filter: (node) => !(node instanceof HTMLElement && node.classList.contains('r-edit-pill')),
    })

    const pdf = new jsPDF({
      orientation: 'portrait',
      unit: 'mm',
      format: 'a4',
      compress: true,
    })
    pdf.addImage(imgData, 'JPEG', 0, 0, 210, 297, undefined, 'FAST')

    const px2mmX = 210 / 794
    const px2mmY = 297 / 1122
    const qrEl = paper.querySelector('.r-qr')
    if (qrEl && qrTargetUrl.value) {
      pdf.link(
        qrEl.offsetLeft * px2mmX,
        qrEl.offsetTop * px2mmY,
        qrEl.offsetWidth * px2mmX,
        qrEl.offsetHeight * px2mmY,
        { url: qrTargetUrl.value }
      )
    }
    const footLink = paper.querySelector('.r-foot a')
    const footEl = paper.querySelector('.r-foot')
    if (footLink && footEl && githubHref.value) {
      pdf.link(
        (footEl.offsetLeft + footLink.offsetLeft) * px2mmX,
        footEl.offsetTop * px2mmY,
        footLink.offsetWidth * px2mmX,
        footEl.offsetHeight * px2mmY,
        { url: githubHref.value }
      )
    }

    pdf.save(`${fileTitle}.pdf`)
    if (code) {
      showToast(`已保存 No.${code} 并导出 1 页 PDF：${fileTitle}.pdf`)
    } else {
      showToast(`已导出 1 页 PDF：${fileTitle}.pdf`)
    }
  } catch (err) {
    showToast(err.message || '导出 PDF 失败')
  } finally {
    exporting.value = false
  }
}

async function printPdf() {
  const fileTitle = exportFileTitle.value
  exporting.value = true
  try {
    await ensureFitsOnePageForExport()
    const code = await persistRecordIfOwner()
    document.title = fileTitle
    showToast(code ? `已记录 No.${code}，即将打印：${fileTitle}.pdf` : `即将打印：${fileTitle}.pdf`)
    await nextTick()
    window.print()
  } catch (err) {
    showToast(err.message || '打印准备失败')
  } finally {
    exporting.value = false
  }
}

async function ensureBaselineIfEmpty(forceSync = false) {
  try {
    const data = await apiFetch('/api/wizard/baseline')
    const serverInfo = data.personal_info || {}
    const hasContent = bodySectionConfigs.some((s) => Boolean(getActiveSectionText(s.key)))
    const personChanged =
      Boolean(serverInfo.name) &&
      Boolean(wizardState.personalInfo.name) &&
      serverInfo.name !== wizardState.personalInfo.name

    if (forceSync || !wizardState.personalInfo.name || personChanged || (serverInfo.name && serverInfo.name === wizardState.personalInfo.name)) {
      wizardState.personalInfo = { ...wizardState.personalInfo, ...serverInfo }
    }
    if (data.photo) {
      wizardState.photo = data.photo
    }
    for (const sec of bodySectionConfigs) {
      const raw = (data.raw_sections && data.raw_sections[sec.key]) || ''
      if (forceSync || personChanged || !hasContent || !getActiveSectionText(sec.key)) {
        wizardState.sections[sec.key].orig = raw
        wizardState.sections[sec.key].ai = raw
        wizardState.sections[sec.key].manual = raw
        wizardState.sections[sec.key].mode = 'ai'
      }
    }
  } catch {
    // ignore
  }
}

async function reloadFromKb() {
  await ensureBaselineIfEmpty(true)
  syncBodyDomFromState()
  await nextTick()
  autoLayoutPaper()
  showToast('已同步最新知识库内容到预览')
}

onMounted(async () => {
  loadWizardProgress(authState.role)
  ensureResumeCode(false)
  await ensureBaselineIfEmpty()
  await generateQr()
  syncBodyDomFromState()
  await nextTick()
  fitPaper()
  autoLayoutPaper()
  window.addEventListener('resize', fitPaper)
  await autoFitIfNeeded()
})

onBeforeUnmount(() => {
  window.removeEventListener('resize', fitPaper)
  document.title = initialDocTitle
})
</script>

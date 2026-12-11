<template>
  <section class="hm-page">
    <div class="page-narrow">
      <!-- 顶部步进条与重置 -->
      <div class="row between" style="margin-bottom: 6px">
        <span class="hm-sub" style="font-weight: 600">生成针对性一页简历</span>
        <button class="btn btn-neutral btn-sm" @click="handleReset">重新开始</button>
      </div>

      <div class="hm-steps">
        <div
          v-for="(label, idx) in stepLabels"
          :key="label"
          class="hm-step"
          :class="{ on: wizardState.step === idx + 1, done: wizardState.step > idx + 1 }"
          @click="jumpStep(idx + 1)"
        >
          <i></i>
          <span>{{ idx + 1 }}.{{ label }}</span>
        </div>
      </div>

      <!-- 步骤 1：上传招聘需求图片 + 可选岗位 -->
      <div v-if="wizardState.step === 1" class="hm-card">
        <div class="hm-card-hd">
          <div>
            <div class="hm-card-title">① 上传招聘需求图片</div>
            <div class="hm-sub">支持手机拍照或相册多选，最多 3 张</div>
          </div>
          <span class="hm-muted">{{ wizardState.images.length }} / 3 张</span>
        </div>

        <label class="upload-zone">
          <input
            type="file"
            accept="image/*"
            multiple
            style="display: none"
            @change="onPickJdImages"
          />
          <div style="font-size: 28px; margin-bottom: 4px">📷</div>
          <div style="font-weight: 600; color: var(--hm-blue)">拍照 / 从相册选择招聘需求图片</div>
          <div class="hm-muted" style="margin-top: 4px">支持现场展板、招聘海报、职位详情截图（1~3 张）</div>
        </label>

        <div v-if="wizardState.images.length" class="thumbs">
          <div v-for="(src, idx) in wizardState.images" :key="idx" class="thumb-item">
            <img :src="src" alt="招聘需求图" />
            <button type="button" class="thumb-del" @click="removeJdImage(idx)">×</button>
          </div>
        </div>

        <label class="hm-label">投递岗位（可不填）</label>
        <input
          v-model="wizardState.jobHint"
          class="hm-input"
          placeholder="如果不填或表述不够明确，AI 会根据图片给出候选岗位供你点选"
        />

        <div v-if="stepError" class="hm-err-box">{{ stepError }}</div>

        <button
          class="btn btn-ai btn-block"
          style="margin-top: 16px"
          :disabled="busy"
          @click="runAnalyze"
        >
          {{ busy ? '✨ AI 正在识别招聘图片...' : '✨ AI 识别招聘需求' }}
        </button>

        <div style="text-align: center; margin-top: 12px">
          <button
            type="button"
            class="btn btn-neutral btn-sm"
            :disabled="busy"
            @click="enterManualFromKb"
          >
            跳过识图，直接基于知识库进入板块编辑 →
          </button>
        </div>
      </div>

      <!-- 步骤 2：确认岗位与公司 -->
      <div v-if="wizardState.step === 2" class="hm-card">
        <div class="hm-card-title">② 确认投递岗位与公司</div>
        <p class="hm-sub" style="margin-top: 4px">
          {{ wizardState.jdSummary || '请从 AI 识别出的候选岗位中点选，或直接输入目标岗位：' }}
        </p>

        <div v-if="wizardState.candidateJobs.length" class="chips">
          <span
            v-for="job in wizardState.candidateJobs"
            :key="job"
            class="chip"
            :class="{ on: wizardState.selectedJob === job }"
            @click="wizardState.selectedJob = job"
          >
            {{ job }}
          </span>
        </div>

        <label class="hm-label">投递岗位（将显示为简历的“求职意向”）</label>
        <input
          v-model="wizardState.selectedJob"
          class="hm-input"
          placeholder="请输入或点选投递岗位"
        />

        <label class="hm-label">公司名称（AI 自动识别，仅系统内记录与 PDF 文件名用，绝不印在简历上）</label>
        <input
          v-model="wizardState.company"
          class="hm-input"
          placeholder="可修改或留空"
        />

        <label class="hm-label">薪资（AI 自动识别，识别不到或被打码则为空；仅系统内记录，不印在简历上）</label>
        <input
          v-model="wizardState.salary"
          class="hm-input"
          placeholder="可修改或留空"
        />

        <div v-if="wizardState.requirements.length" style="margin-top: 12px">
          <div class="hm-label">已识别的核心招聘要求（{{ wizardState.requirements.length }} 条）</div>
          <div class="diff-box" style="margin-top: 4px">
            <div v-for="(r, i) in wizardState.requirements" :key="i">• {{ r }}</div>
          </div>
        </div>

        <div v-if="stepError" class="hm-err-box">{{ stepError }}</div>

        <div class="row between" style="margin-top: 16px">
          <button class="btn btn-neutral" @click="wizardState.step = 1">上一步</button>
          <button class="btn btn-primary" :disabled="busy" @click="runMatch">
            {{ busy ? '正在匹配知识库...' : '下一步：匹配知识库' }}
          </button>
        </div>
      </div>

      <!-- 步骤 3：匹配知识库与补充缺口 -->
      <div v-if="wizardState.step === 3" class="hm-card">
        <div class="hm-card-hd">
          <div>
            <div class="hm-card-title">③ 岗位要求匹配与缺口补充</div>
            <div class="hm-sub">不编造原则：知识库缺失的要求需先确认</div>
          </div>
        </div>

        <div v-if="wizardState.matches.length === 0" class="hm-muted" style="text-align: center; padding: 20px">
          暂无匹配清单，请返回上一步重新匹配。
        </div>

        <div
          v-for="item in wizardState.matches"
          :key="item.id"
          class="match-item"
          :class="{
            related: !item.matched && item.decision !== 'skip' && item.status === 'related',
            miss: !item.matched && item.decision !== 'skip' && item.status !== 'related',
            skip: item.decision === 'skip',
          }"
        >
          <div class="match-hd">
            <span>{{ item.req }}</span>
            <span
              class="badge"
              :class="
                item.matched
                  ? 'badge-ok'
                  : item.decision === 'skip'
                    ? 'badge-skip'
                    : item.status === 'related'
                      ? 'badge-related'
                      : 'badge-miss'
              "
            >
              {{
                item.matched
                  ? '已匹配'
                  : item.decision === 'skip'
                    ? '已跳过'
                    : item.status === 'related'
                      ? '待确认·关联线索'
                      : '缺失'
              }}
            </span>
          </div>
          <div class="match-ev">{{ item.evidence }}</div>
          <div
            v-if="!item.matched && item.decision !== 'skip' && item.question"
            class="match-question"
          >
            💬 {{ item.question }}
          </div>
          <div v-if="!item.matched && item.decision !== 'skip'" class="row" style="margin-top: 8px">
            <button class="btn btn-neutral btn-sm" @click="markSkip(item)">没有</button>
            <button class="btn btn-primary btn-sm" @click="openGapModal(item)">
              {{ item.status === 'related' ? '是，结合项目补充' : '有，补充经验' }}
            </button>
          </div>
        </div>

        <div v-if="stepError" class="hm-err-box">{{ stepError }}</div>

        <div class="row between" style="margin-top: 16px">
          <button class="btn btn-neutral" @click="wizardState.step = 2">上一步</button>
          <button class="btn btn-ai" :disabled="busy" @click="runOptimize">
            {{ busy ? '✨ AI 正在优化各板块...' : '下一步：生成板块优化' }}
          </button>
        </div>
      </div>

      <!-- 步骤 4：5 大板块优化 -->
      <div v-if="wizardState.step === 4">
        <div class="hm-card">
          <div class="hm-card-hd" style="margin-bottom: 4px">
            <span class="hm-card-title">④ 简历板块优化（共 5 板块）</span>
            <span class="hm-sub">采纳 / 不采纳 / 人工修改</span>
          </div>
          <p class="hm-sub">个人信息原样取自知识库 <b>基本信息.md</b>，绝不经过 AI 改写；教育背景置底，不含荣誉奖项。</p>
        </div>

        <!-- 板块 1：个人信息（只读，不经 AI） -->
        <div class="hm-card">
          <div class="hm-card-hd">
            <div>
              <span class="hm-card-title">个人信息</span>
              <span class="hm-muted" style="margin-left: 6px">原样取自 基本信息.md（不经 AI）</span>
            </div>
            <label class="btn btn-soft btn-sm" style="cursor: pointer">
              上传证件照
              <input type="file" accept="image/*" style="display: none" @change="onPickPhoto" />
            </label>
          </div>

          <div class="row" style="align-items: flex-start; gap: 14px">
            <div style="flex: 1; line-height: 1.8" class="hm-sub">
              <div>
                <b>姓名：</b>{{ wizardState.personalInfo.name || '未填写' }} ｜
                <b>籍贯：</b>{{ wizardState.personalInfo.origin || '未填写' }}
              </div>
              <div>
                <b>出生年月：</b>{{ wizardState.personalInfo.birth || '未填写' }} ｜
                <b>毕业院校：</b>{{ wizardState.personalInfo.school || '未填写' }}
              </div>
              <div>
                <b>手机号码：</b>{{ wizardState.personalInfo.phone || '未填写' }} ｜
                <b>邮箱：</b>{{ wizardState.personalInfo.email || '未填写' }}
              </div>
              <div>
                <b>求职意向：</b>
                <span style="color: var(--hm-blue); font-weight: 700">
                  {{ wizardState.selectedJob || '请在上方或预览中填写岗位' }}
                </span>
              </div>
            </div>
            <img v-if="wizardState.photo" :src="wizardState.photo" class="photo-preview-sm" alt="证件照" />
          </div>
        </div>

        <!-- 其余 4 大正文板块（工作经历 → 核心技能 → 项目经历 → 教育背景） -->
        <div v-for="secKey in sectionKeys" :key="secKey" class="hm-card">
          <div class="hm-card-hd">
            <span class="hm-card-title">{{ wizardState.sections[secKey].title }}</span>
            <span
              class="badge"
              :class="wizardState.sections[secKey].mode === 'orig' ? 'badge-skip' : 'badge-ok'"
            >
              {{ modeLabel(wizardState.sections[secKey].mode) }}
            </span>
          </div>

          <div class="diff-grid">
            <div class="diff-box">
              <span class="diff-tag">知识库原内容</span>
              <div>{{ wizardState.sections[secKey].orig || '（知识库暂无对应内容）' }}</div>
            </div>
            <div class="diff-box ai">
              <span class="diff-tag">
                {{ wizardState.sections[secKey].mode === 'manual' ? '人工修改后内容' : 'AI 针对性建议' }}
              </span>
              <div>
                {{
                  wizardState.sections[secKey].mode === 'manual'
                    ? wizardState.sections[secKey].manual
                    : (wizardState.sections[secKey].ai || wizardState.sections[secKey].orig || '（暂未生成）')
                }}
              </div>
            </div>
          </div>

          <div class="row">
            <button
              class="btn btn-sm"
              :class="wizardState.sections[secKey].mode === 'ai' ? 'btn-primary' : 'btn-neutral'"
              @click="wizardState.sections[secKey].mode = 'ai'"
            >
              采纳建议
            </button>
            <button
              class="btn btn-sm"
              :class="wizardState.sections[secKey].mode === 'orig' ? 'btn-primary' : 'btn-neutral'"
              @click="wizardState.sections[secKey].mode = 'orig'"
            >
              不采纳(原文)
            </button>
            <button class="btn btn-soft btn-sm" @click="openEditModal(secKey)">人工修改 / 一键优化</button>
          </div>
        </div>

        <div class="row between" style="margin-top: 14px">
          <button class="btn btn-neutral" @click="wizardState.step = 3">上一步</button>
          <button class="btn btn-ai" @click="goPreview">生成一页简历预览 →</button>
        </div>
      </div>
    </div>

    <!-- 半模态弹窗 1：缺失项补充并预览写入知识库 -->
    <div v-if="gapModal.open" class="hm-modal" @click.self="gapModal.open = false">
      <div class="hm-sheet">
        <div class="hm-handle"></div>
        <div class="hm-card-title">补充经验：{{ gapModal.req }}</div>
        <div v-if="gapModal.question || gapModal.evidence" class="match-question" style="margin-top: 8px">
          <div v-if="gapModal.evidence" style="font-size: 12px; opacity: 0.85">{{ gapModal.evidence }}</div>
          <div v-if="gapModal.question" style="margin-top: 4px; font-weight: 600">💬 {{ gapModal.question }}</div>
        </div>
        <label class="hm-label">请用口语描述你实际用到什么程度、做过哪些具体工作（系统只提炼正向能力，绝不把缺点写进简历）</label>
        <textarea
          v-model="gapModal.userReply"
          class="hm-textarea"
          placeholder="例如：平时项目里用它写过后端接口和参数校验；或：用过基础功能做登录缓存"
        ></textarea>

        <div class="row" style="margin-top: 10px">
          <button class="btn btn-ai btn-sm" :disabled="gapModal.converting" @click="runGapConvert">
            {{ gapModal.converting ? 'AI 生成中...' : '✨ 生成待写入知识库内容' }}
          </button>
        </div>

        <div v-if="gapModal.error" class="hm-err-box">{{ gapModal.error }}</div>

        <div v-if="gapModal.alreadyCovered" style="margin-top: 14px">
          <div class="match-item" style="margin-bottom: 10px">
            <div class="match-hd">
              <span>✅ 知识库已有该程度的正向描述，无需重复写入</span>
            </div>
            <div class="match-ev">{{ gapModal.reason }}</div>
          </div>
          <div class="row between">
            <button class="btn btn-neutral btn-sm" @click="switchToManualGapPreview">仍要手动编辑写入</button>
            <button class="btn btn-primary btn-sm" @click="confirmAlreadyCovered">
              直接按现有程度标为已确认（不改知识库）
            </button>
          </div>
        </div>

        <div v-else-if="gapModal.noExperience" style="margin-top: 14px">
          <div class="match-item skip" style="margin-bottom: 10px; opacity: 1">
            <div class="match-hd">
              <span>ℹ️ 暂无该项可写经验，建议直接跳过</span>
            </div>
            <div class="match-ev">{{ gapModal.reason }}</div>
          </div>
          <div class="row between">
            <button class="btn btn-neutral btn-sm" @click="gapModal.open = false">取消</button>
            <button class="btn btn-primary btn-sm" @click="skipFromGapModal">标记为没有（跳过）</button>
          </div>
        </div>

        <div v-if="gapModal.previewReady" style="margin-top: 14px">
          <label class="hm-label">将写入的目标知识库文档</label>
          <select v-model="gapModal.targetDoc" class="hm-select">
            <option v-for="name in kbDocNames" :key="name" :value="name">{{ name }}</option>
            <option value="__custom__">+ 新建文档</option>
          </select>
          <input
            v-if="gapModal.targetDoc === '__custom__'"
            v-model="gapModal.customDoc"
            class="hm-input"
            style="margin-top: 8px"
            placeholder="输入新文档名称，如 补充技能.md"
          />

          <label class="hm-label">Markdown 预览（可修改，确认后才会写入知识库）</label>
          <textarea v-model="gapModal.markdown" class="hm-textarea" style="min-height: 130px"></textarea>

          <div class="row between" style="margin-top: 16px">
            <button class="btn btn-neutral" @click="gapModal.open = false">取消</button>
            <button class="btn btn-primary" :disabled="gapModal.writing" @click="confirmGapWrite">
              {{ gapModal.writing ? '写入中...' : '确认写入知识库' }}
            </button>
          </div>
        </div>
      </div>
    </div>

    <!-- 半模态弹窗 2：人工修改板块 + 一键优化 -->
    <div v-if="editModal.open" class="hm-modal" @click.self="editModal.open = false">
      <div class="hm-sheet">
        <div class="hm-handle"></div>
        <div class="hm-card-hd">
          <span class="hm-card-title">人工修改 · {{ editModal.title }}</span>
          <span class="hm-muted">支持输入口语描述后一键润色</span>
        </div>

        <textarea
          v-model="editModal.text"
          class="hm-textarea"
          style="min-height: 200px"
          placeholder="可以直接输入一段口语化描述，再点击下方「✨ 一键优化」转为专业简历用语"
        ></textarea>

        <div v-if="editModal.error" class="hm-err-box">{{ editModal.error }}</div>

        <div class="row" style="margin-top: 10px">
          <button class="btn btn-ai btn-sm" :disabled="editModal.polishing" @click="runOneClickPolish('polish')">
            {{ editModal.polishing ? '✨ AI 润色中...' : '✨ 一键优化' }}
          </button>
          <button class="btn btn-soft btn-sm" :disabled="editModal.polishing" @click="runOneClickPolish('shorten')">
            ✂️ 精简字数
          </button>
        </div>

        <div class="row between" style="margin-top: 16px">
          <button class="btn btn-neutral" @click="editModal.open = false">取消</button>
          <button class="btn btn-primary" @click="saveEditModal">保存修改</button>
        </div>
      </div>
    </div>
  </section>
</template>

<script setup>
import { onMounted, reactive, ref } from 'vue'
import { useRouter } from 'vue-router'
import { apiFetch } from '../api/http'
import { authState, showToast } from '../stores/auth'
import {
  compressImageFile,
  ensureResumeCode,
  getActiveSectionText,
  loadWizardProgress,
  resetWizardProgress,
  wizardState,
} from '../stores/wizard'

const router = useRouter()
const stepLabels = ['上传需求', '确认岗位', '匹配补充', '板块优化']
const sectionKeys = ['work', 'skill', 'project', 'edu']

const busy = ref(false)
const stepError = ref('')
const kbDocNames = ref(['工作经历.md', '技能.md', '项目.md', '教育.md'])

const gapModal = reactive({
  open: false,
  item: null,
  req: '',
  evidence: '',
  question: '',
  userReply: '',
  converting: false,
  writing: false,
  previewReady: false,
  alreadyCovered: false,
  noExperience: false,
  reason: '',
  targetDoc: '技能.md',
  customDoc: '补充技能.md',
  markdown: '',
  error: '',
})

const editModal = reactive({
  open: false,
  secKey: '',
  title: '',
  text: '',
  polishing: false,
  error: '',
})

function modeLabel(mode) {
  if (mode === 'orig') return '保留原文'
  if (mode === 'manual') return '已人工修改'
  return '已采纳 AI'
}

function jumpStep(target) {
  stepError.value = ''
  if (target === 1 || target <= wizardState.step) {
    wizardState.step = target
  }
}

function handleReset() {
  resetWizardProgress()
  stepError.value = ''
  loadBaselineFromServer()
  showToast('已重置向导进度')
}

async function loadBaselineFromServer() {
  try {
    const data = await apiFetch('/api/wizard/baseline')
    wizardState.personalInfo = { ...wizardState.personalInfo, ...(data.personal_info || {}) }
    if (data.photo) {
      wizardState.photo = data.photo
    }
    for (const k of sectionKeys) {
      if (!wizardState.sections[k].orig && data.raw_sections && data.raw_sections[k]) {
        wizardState.sections[k].orig = data.raw_sections[k]
      }
    }
  } catch {
    // 静默回退本地状态
  }
}

async function onPickJdImages(ev) {
  const files = Array.from(ev.target.files || [])
  for (const f of files) {
    if (wizardState.images.length >= 3) {
      showToast('最多上传 3 张招聘需求图片')
      break
    }
    try {
      const dataUrl = await compressImageFile(f, 1280, 0.8)
      wizardState.images.push(dataUrl)
    } catch {
      showToast('有图片读取失败，请重试')
    }
  }
  ev.target.value = ''
}

function removeJdImage(idx) {
  wizardState.images.splice(idx, 1)
}

async function runAnalyze() {
  stepError.value = ''
  if (wizardState.images.length === 0) {
    stepError.value = '请先拍照或从相册上传 1~3 张招聘需求图片'
    return
  }
  busy.value = true
  try {
    const res = await apiFetch('/api/wizard/analyze', {
      method: 'POST',
      body: JSON.stringify({
        images: wizardState.images,
        job_hint: wizardState.jobHint,
      }),
    })
    wizardState.company = res.company || ''
    wizardState.salary = res.salary || ''
    wizardState.candidateJobs = res.candidate_jobs || []
    wizardState.selectedJob = res.is_job_clear && wizardState.jobHint.trim()
      ? wizardState.jobHint.trim()
      : (res.recommended_job || wizardState.candidateJobs[0] || '')
    wizardState.requirements = res.requirements || []
    wizardState.jdSummary = res.jd_summary || ''
    ensureResumeCode(true)
    wizardState.step = 2
    showToast('已识别招聘需求与候选岗位')
  } catch (err) {
    stepError.value = err.message || '招聘图片识别失败'
  } finally {
    busy.value = false
  }
}

async function enterManualFromKb() {
  stepError.value = ''
  busy.value = true
  try {
    const data = await apiFetch('/api/wizard/baseline')
    wizardState.personalInfo = { ...wizardState.personalInfo, ...(data.personal_info || {}) }
    wizardState.photo = data.photo || ''
    if (!wizardState.selectedJob) {
      wizardState.selectedJob = wizardState.jobHint.trim() || '数据分析工程师'
    }
    for (const k of sectionKeys) {
      const raw = (data.raw_sections && data.raw_sections[k]) || ''
      wizardState.sections[k].orig = raw
      if (!wizardState.sections[k].ai) {
        wizardState.sections[k].ai = raw
      }
      if (!wizardState.sections[k].manual) {
        wizardState.sections[k].manual = raw
      }
    }
    wizardState.autoFitPending = true
    wizardState.step = 4
    showToast('已载入知识库原文，可直接人工修改或一键优化')
  } catch (err) {
    stepError.value = err.message || '读取知识库失败'
  } finally {
    busy.value = false
  }
}

async function runMatch() {
  stepError.value = ''
  if (!wizardState.selectedJob.trim()) {
    stepError.value = '请先点选或输入投递岗位'
    return
  }
  busy.value = true
  try {
    const res = await apiFetch('/api/wizard/match', {
      method: 'POST',
      body: JSON.stringify({
        job_title: wizardState.selectedJob,
        requirements: wizardState.requirements,
      }),
    })
    wizardState.matches = (res.matches || []).map((m) => ({
      ...m,
      decision: m.matched ? 'matched' : 'pending',
    }))
    wizardState.step = 3
    showToast('已完成知识库匹配')
  } catch (err) {
    stepError.value = err.message || '知识库匹配失败'
  } finally {
    busy.value = false
  }
}

function markSkip(item) {
  item.decision = 'skip'
  item.evidence = '已确认没有此经验，后续生成简历时将严格排除'
}

async function openGapModal(item) {
  gapModal.item = item
  gapModal.req = item.req
  gapModal.evidence = item.evidence || ''
  gapModal.question = item.question || ''
  gapModal.userReply = ''
  gapModal.markdown = ''
  gapModal.error = ''
  gapModal.previewReady = false
  gapModal.alreadyCovered = false
  gapModal.noExperience = false
  gapModal.reason = ''
  try {
    const docs = await apiFetch('/api/kb/docs')
    if (docs.length) {
      kbDocNames.value = docs.map((d) => d.name)
    }
  } catch {
    // 保持默认列表
  }
  gapModal.targetDoc = kbDocNames.value.find((n) => n.includes('技能')) || kbDocNames.value[0] || '__custom__'
  gapModal.open = true
}

async function runGapConvert() {
  gapModal.error = ''
  if (!gapModal.userReply.trim()) {
    gapModal.error = '请先输入你的相关经验描述'
    return
  }
  gapModal.converting = true
  gapModal.previewReady = false
  gapModal.alreadyCovered = false
  gapModal.noExperience = false
  gapModal.reason = ''
  try {
    const res = await apiFetch('/api/wizard/gap-to-kb', {
      method: 'POST',
      body: JSON.stringify({
        requirement: gapModal.req,
        user_reply: gapModal.userReply,
        context: [gapModal.evidence, gapModal.question].filter(Boolean).join('；'),
      }),
    })
    if (kbDocNames.value.includes(res.target_doc)) {
      gapModal.targetDoc = res.target_doc
    } else {
      gapModal.targetDoc = '__custom__'
      gapModal.customDoc = res.target_doc || '补充技能.md'
    }
    if (res.already_covered) {
      gapModal.alreadyCovered = true
      gapModal.reason = res.reason || '当前知识库已有该程度的正向描述，无需重复写入。'
      return
    }
    if (res.no_experience) {
      gapModal.noExperience = true
      gapModal.reason = res.reason || '暂无该项经验，建议直接标记为「没有」跳过。'
      return
    }
    gapModal.markdown = res.markdown || ''
    gapModal.previewReady = true
  } catch (err) {
    gapModal.error = err.message || '生成 Markdown 失败'
  } finally {
    gapModal.converting = false
  }
}

function switchToManualGapPreview() {
  gapModal.alreadyCovered = false
  gapModal.noExperience = false
  gapModal.markdown = ''
  gapModal.previewReady = true
}

function confirmAlreadyCovered() {
  if (gapModal.item) {
    gapModal.item.matched = true
    gapModal.item.status = 'matched'
    gapModal.item.decision = 'matched'
    gapModal.item.evidence = gapModal.reason || gapModal.item.evidence
    gapModal.item.question = ''
  }
  gapModal.open = false
  showToast('已按知识库现有程度标为已确认')
}

function skipFromGapModal() {
  if (gapModal.item) {
    markSkip(gapModal.item)
  }
  gapModal.open = false
  showToast('已标记为没有，后续生成简历将严格排除')
}

async function confirmGapWrite() {
  gapModal.error = ''
  const docName = gapModal.targetDoc === '__custom__' ? gapModal.customDoc.trim() : gapModal.targetDoc
  if (!docName) {
    gapModal.error = '请指定要写入的文档名'
    return
  }
  if (!gapModal.markdown.trim()) {
    gapModal.error = '待写入内容不能为空'
    return
  }
  gapModal.writing = true
  try {
    const saved = await apiFetch('/api/kb/docs', {
      method: 'POST',
      body: JSON.stringify({
        name: docName,
        content: gapModal.markdown,
        append: true,
      }),
    })
    if (gapModal.item) {
      gapModal.item.matched = true
      gapModal.item.decision = 'supplemented'
      gapModal.item.evidence = `已补充并写入知识库「${saved.name}」`
    }
    gapModal.open = false
    showToast(`已写入知识库「${saved.name}」`)
  } catch (err) {
    gapModal.error = err.message || '写入知识库失败'
  } finally {
    gapModal.writing = false
  }
}

async function runOptimize() {
  stepError.value = ''
  busy.value = true
  try {
    const skipped = wizardState.matches
      .filter((m) => m.decision === 'skip')
      .map((m) => m.req)

    const res = await apiFetch('/api/wizard/optimize', {
      method: 'POST',
      body: JSON.stringify({
        job_title: wizardState.selectedJob,
        requirements: wizardState.requirements,
        skipped_requirements: skipped,
      }),
    })
    wizardState.personalInfo = { ...wizardState.personalInfo, ...(res.personal_info || {}) }
    wizardState.photo = res.photo || ''
    for (const k of sectionKeys) {
      const s = res.sections && res.sections[k]
      if (s) {
        wizardState.sections[k].orig = s.orig || ''
        wizardState.sections[k].ai = s.ai || ''
        wizardState.sections[k].mode = 'ai'
      }
    }
    wizardState.autoFitPending = true
    wizardState.step = 4
    showToast('已生成 5 大板块优化方案')
  } catch (err) {
    stepError.value = err.message || '生成优化建议失败'
  } finally {
    busy.value = false
  }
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
    showToast('证件照已上传并保存')
  } catch (err) {
    showToast(err.message || '证件照上传失败')
  } finally {
    ev.target.value = ''
  }
}

function openEditModal(secKey) {
  editModal.secKey = secKey
  editModal.title = wizardState.sections[secKey].title
  editModal.text = getActiveSectionText(secKey)
  editModal.error = ''
  editModal.open = true
}

async function runOneClickPolish(mode) {
  editModal.error = ''
  if (!editModal.text.trim()) {
    editModal.error = '请先输入内容再进行优化'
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
    showToast(mode === 'shorten' ? '已精简内容，请确认后保存' : '✨ 已完成一键优化，请确认后保存')
  } catch (err) {
    editModal.error = err.message || '一键优化失败'
  } finally {
    editModal.polishing = false
  }
}

function saveEditModal() {
  const k = editModal.secKey
  if (wizardState.sections[k]) {
    wizardState.sections[k].manual = editModal.text
    wizardState.sections[k].mode = 'manual'
  }
  editModal.open = false
  showToast('已保存板块修改')
}

function goPreview() {
  router.push('/preview')
}

onMounted(() => {
  loadWizardProgress(authState.role)
  loadBaselineFromServer()
})
</script>

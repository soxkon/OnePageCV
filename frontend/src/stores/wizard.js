import { reactive, watch } from 'vue'
import { authState } from './auth'

function defaultState() {
  return {
    step: 1,
    images: [],
    jobHint: '',
    company: '',
    salary: '',
    selectedJob: '',
    candidateJobs: [],
    requirements: [],
    jdSummary: '',
    matches: [],
    personalInfo: {
      name: '',
      origin: '',
      birth: '',
      school: '',
      phone: '',
      email: '',
    },
    photo: '',
    sections: {
      work: { title: '工作经历', orig: '', ai: '', manual: '', mode: 'ai' },
      skill: { title: '核心技能', orig: '', ai: '', manual: '', mode: 'ai' },
      project: { title: '项目经历', orig: '', ai: '', manual: '', mode: 'ai' },
      edu: { title: '教育背景', orig: '', ai: '', manual: '', mode: 'ai' },
    },
    resumeCode: '',
    autoFitPending: false,
  }
}

export const wizardState = reactive(defaultState())

let loadedRole = ''

function storageKey(role) {
  return `onepagecv_wizard_${role || 'owner'}`
}

export function loadWizardProgress(role) {
  const targetRole = role || authState.role || 'owner'
  if (loadedRole === targetRole) return
  loadedRole = targetRole

  const fresh = defaultState()
  try {
    const raw = localStorage.getItem(storageKey(targetRole))
    if (raw) {
      const parsed = JSON.parse(raw)
      Object.assign(fresh, parsed)
      if (parsed.personalInfo) {
        fresh.personalInfo = { ...defaultState().personalInfo, ...parsed.personalInfo }
      }
      if (parsed.sections) {
        const baseSecs = defaultState().sections
        for (const k of Object.keys(baseSecs)) {
          fresh.sections[k] = { ...baseSecs[k], ...(parsed.sections[k] || {}) }
        }
      }
    }
  } catch {
    // 忽略损坏的本地缓存
  }
  Object.assign(wizardState, fresh)
}

export function saveWizardProgress() {
  const role = loadedRole || authState.role || 'owner'
  const key = storageKey(role)
  try {
    localStorage.setItem(key, JSON.stringify(wizardState))
  } catch {
    // 若图片较大导致配额超限，先剥离原图保留全部文本与步骤进度
    try {
      const slim = { ...wizardState, images: [] }
      localStorage.setItem(key, JSON.stringify(slim))
    } catch {
      // ignore
    }
  }
}

export function resetWizardProgress() {
  const role = loadedRole || authState.role || 'owner'
  Object.assign(wizardState, defaultState())
  localStorage.removeItem(storageKey(role))
}

export function ensureResumeCode(forceNew = false) {
  if (!forceNew && wizardState.resumeCode && /^[2-9A-HJ-NP-Z]{4}$/.test(wizardState.resumeCode)) {
    return wizardState.resumeCode
  }
  const alphabet = '23456789ABCDEFGHJKLMNPQRSTUVWXYZ'
  let code = ''
  for (let i = 0; i < 4; i++) {
    code += alphabet[Math.floor(Math.random() * alphabet.length)]
  }
  wizardState.resumeCode = code
  return code
}

export function restoreFromRecord(rec) {
  if (!rec) return
  wizardState.resumeCode = rec.code || ensureResumeCode(true)
  wizardState.autoFitPending = false
  wizardState.company = rec.company === '未填写公司' ? '' : (rec.company || '')
  wizardState.salary = rec.salary || ''
  wizardState.selectedJob = rec.job_title || ''
  if (rec.personal_info) {
    wizardState.personalInfo = { ...defaultState().personalInfo, ...rec.personal_info }
  }
  if (rec.photo !== undefined) {
    wizardState.photo = rec.photo || ''
  }
  const secSnapshot = rec.sections || {}
  for (const k of Object.keys(wizardState.sections)) {
    if (secSnapshot[k] !== undefined) {
      wizardState.sections[k].mode = 'manual'
      wizardState.sections[k].manual = secSnapshot[k]
    }
  }
  saveWizardProgress()
}

export function getActiveSectionText(secKey) {
  const sec = wizardState.sections[secKey]
  if (!sec) return ''
  if (sec.mode === 'orig') return sec.orig || ''
  if (sec.mode === 'manual') return sec.manual || ''
  return sec.ai || sec.orig || ''
}

export function compressImageFile(file, maxSide = 1280, quality = 0.8) {
  return new Promise((resolve, reject) => {
    const reader = new FileReader()
    reader.onerror = () => reject(new Error('读取图片失败'))
    reader.onload = () => {
      const img = new Image()
      img.onerror = () => resolve(String(reader.result))
      img.onload = () => {
        let { width, height } = img
        if (width > maxSide || height > maxSide) {
          if (width >= height) {
            height = Math.round((height * maxSide) / width)
            width = maxSide
          } else {
            width = Math.round((width * maxSide) / height)
            height = maxSide
          }
        }
        const canvas = document.createElement('canvas')
        canvas.width = width
        canvas.height = height
        const ctx = canvas.getContext('2d')
        ctx.drawImage(img, 0, 0, width, height)
        resolve(canvas.toDataURL('image/jpeg', quality))
      }
      img.src = String(reader.result)
    }
    reader.readAsDataURL(file)
  })
}

watch(
  wizardState,
  () => {
    if (loadedRole) {
      saveWizardProgress()
    }
  },
  { deep: true }
)

watch(
  () => authState.role,
  (newRole) => {
    if (authState.loggedIn && newRole) {
      loadedRole = ''
      loadWizardProgress(newRole)
    }
  }
)

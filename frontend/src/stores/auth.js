import { reactive } from 'vue'

const STORAGE_KEY = 'onepagecv_key'

export const authState = reactive({
  ready: false,
  loggedIn: false,
  accessKey: '',
  role: 'owner',
  kbLabel: '我的知识库',
  siteUrl: '',
  githubUrl: '',
  demoKey: '',
  llmConfigured: false,
  toastMsg: '',
  toastVisible: false,
})

let toastTimer = null

export function showToast(msg) {
  authState.toastMsg = msg
  authState.toastVisible = true
  clearTimeout(toastTimer)
  toastTimer = setTimeout(() => {
    authState.toastVisible = false
  }, 2600)
}

export async function verifyAndLogin(key, saveToStorage = true) {
  const trimmed = (key || '').trim()
  if (!trimmed) {
    throw new Error('密钥无效')
  }
  const resp = await fetch('/api/auth/verify', {
    method: 'GET',
    headers: { 'X-Access-Key': trimmed },
  })
  const data = await resp.json().catch(() => ({}))
  if (!resp.ok) {
    throw new Error(data.detail || '密钥无效')
  }

  authState.accessKey = trimmed
  authState.role = data.role
  authState.kbLabel = data.kb_label
  authState.siteUrl = data.site_url
  authState.githubUrl = data.github_url
  authState.demoKey = data.demo_key
  authState.llmConfigured = Boolean(data.llm_configured)
  authState.loggedIn = true

  if (saveToStorage) {
    localStorage.setItem(STORAGE_KEY, trimmed)
  }
  return data
}

export async function bootstrapAuth() {
  const params = new URLSearchParams(window.location.search)
  const urlKey = params.get('key')

  if (urlKey) {
    try {
      await verifyAndLogin(urlKey, true)
    } catch {
      localStorage.removeItem(STORAGE_KEY)
      authState.loggedIn = false
    }
    authState.ready = true
    return
  }

  const savedKey = localStorage.getItem(STORAGE_KEY)
  if (savedKey) {
    try {
      await verifyAndLogin(savedKey, false)
    } catch {
      localStorage.removeItem(STORAGE_KEY)
      authState.loggedIn = false
    }
  }
  authState.ready = true
}

export function logout() {
  localStorage.removeItem(STORAGE_KEY)
  authState.loggedIn = false
  authState.accessKey = ''
  authState.role = 'owner'
  authState.kbLabel = '我的知识库'
  // 清理地址栏中的 ?key=... 以免退出后被守卫或刷新再次带入
  if (window.location.search) {
    window.history.replaceState({}, '', window.location.pathname)
  }
}

import { authState } from '../stores/auth'

export async function apiFetch(path, options = {}) {
  const headers = {
    'X-Access-Key': authState.accessKey || '',
    ...(options.headers || {}),
  }
  if (options.body && !(options.body instanceof FormData) && !headers['Content-Type']) {
    headers['Content-Type'] = 'application/json'
  }
  const resp = await fetch(path, { ...options, headers })
  const text = await resp.text()
  let data = {}
  if (text) {
    try {
      data = JSON.parse(text)
    } catch {
      data = { detail: text }
    }
  }
  if (!resp.ok) {
    const err = new Error(data.detail || `请求失败 (${resp.status})`)
    err.status = resp.status
    throw err
  }
  return data
}

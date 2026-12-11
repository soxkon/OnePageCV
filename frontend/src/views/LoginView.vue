<template>
  <section class="hm-page">
    <div class="page-narrow" style="padding-top: 44px">
      <div style="text-align: center; margin-bottom: 26px">
        <div
          class="hm-logo"
          style="width: 62px; height: 62px; border-radius: 18px; font-size: 22px; margin: 0 auto 14px"
        >
          CV
        </div>
        <h1 style="font-size: 26px; font-weight: 700; letter-spacing: -0.4px">OnePageCV</h1>
        <p class="hm-sub" style="margin-top: 4px">线下招聘会 · 一页针对性简历智能生成</p>
      </div>

      <div class="hm-card" style="padding: 24px">
        <div class="hm-card-title" style="margin-bottom: 6px">输入访问密钥</div>
        <p class="hm-sub" style="margin-bottom: 14px">
          密钥将自动保存在本机浏览器；扫简历二维码进入无需手动输入。
        </p>

        <div style="position: relative">
          <input
            v-model="keyInput"
            :type="showKey ? 'text' : 'password'"
            class="hm-input"
            style="padding-right: 60px"
            placeholder="请输入访问密钥"
            @keyup.enter="submit"
          />
          <button
            type="button"
            class="btn btn-neutral btn-sm"
            style="position: absolute; right: 6px; top: 50%; transform: translateY(-50%)"
            @click="showKey = !showKey"
          >
            {{ showKey ? '隐藏' : '显示' }}
          </button>
        </div>

        <p v-if="errMsg" style="color: var(--hm-red); font-size: 13px; margin-top: 8px; font-weight: 500">
          {{ errMsg }}
        </p>

        <button
          class="btn btn-primary btn-block"
          style="margin-top: 16px"
          :disabled="loading"
          @click="submit"
        >
          {{ loading ? '验证中...' : '进入系统' }}
        </button>
      </div>
    </div>
  </section>
</template>

<script setup>
import { ref } from 'vue'
import { useRouter } from 'vue-router'
import { showToast, verifyAndLogin } from '../stores/auth'

const router = useRouter()
const keyInput = ref('')
const showKey = ref(false)
const errMsg = ref('')
const loading = ref(false)

async function submit() {
  errMsg.value = ''
  loading.value = true
  try {
    const data = await verifyAndLogin(keyInput.value, true)
    showToast(`已进入${data.kb_label}`)
    router.replace('/')
  } catch (err) {
    errMsg.value = err.message || '密钥无效'
  } finally {
    loading.value = false
  }
}
</script>

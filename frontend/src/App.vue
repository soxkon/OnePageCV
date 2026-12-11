<template>
  <div class="app-shell">
    <header v-if="authState.loggedIn" class="hm-header">
      <div class="hm-brand">
        <div class="hm-logo">CV</div>
        <div class="hm-title">OnePageCV</div>
        <span class="hm-role-pill" :class="{ demo: authState.role === 'demo' }">
          {{ authState.kbLabel }}
        </span>
      </div>
      <button class="btn btn-neutral btn-sm" @click="handleLogout">退出</button>
    </header>

    <router-view />

    <nav v-if="authState.loggedIn" class="hm-tabbar">
      <router-link class="hm-tab" :class="{ on: route.path === '/' }" to="/">
        <svg viewBox="0 0 24 24">
          <path d="M12 3l2.2 4.8L19 10l-4.8 2.2L12 17l-2.2-4.8L5 10l4.8-2.2z" />
          <path d="M19 16l1 2 2 1-2 1-1 2-1-2-2-1 2-1z" />
        </svg>
        <span>生成简历</span>
      </router-link>

      <router-link class="hm-tab" :class="{ on: route.path === '/preview' }" to="/preview">
        <svg viewBox="0 0 24 24">
          <path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z" />
          <polyline points="14 2 14 8 20 8" />
          <line x1="8" y1="13" x2="16" y2="13" />
          <line x1="8" y1="17" x2="13" y2="17" />
        </svg>
        <span>简历预览</span>
      </router-link>

      <router-link class="hm-tab" :class="{ on: route.path === '/kb' }" to="/kb">
        <svg viewBox="0 0 24 24">
          <path d="M4 19.5A2.5 2.5 0 0 1 6.5 17H20" />
          <path d="M6.5 2H20v20H6.5A2.5 2.5 0 0 1 4 19.5v-15A2.5 2.5 0 0 1 6.5 2z" />
        </svg>
        <span>知识库</span>
      </router-link>

      <router-link
        v-if="authState.role === 'owner'"
        class="hm-tab"
        :class="{ on: route.path === '/records' }"
        to="/records"
      >
        <svg viewBox="0 0 24 24">
          <rect x="3" y="4" width="18" height="16" rx="3" />
          <line x1="7" y1="9" x2="17" y2="9" />
          <line x1="7" y1="13" x2="14" y2="13" />
        </svg>
        <span>投递记录</span>
      </router-link>
    </nav>

    <div class="hm-toast" :class="{ on: authState.toastVisible }">
      {{ authState.toastMsg }}
    </div>
  </div>
</template>

<script setup>
import { useRoute, useRouter } from 'vue-router'
import { authState, logout, showToast } from './stores/auth'

const route = useRoute()
const router = useRouter()

function handleLogout() {
  logout()
  showToast('已退出，可切换其他密钥')
  router.replace('/login')
}
</script>

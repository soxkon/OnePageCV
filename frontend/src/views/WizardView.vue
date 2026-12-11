<template>
  <section class="hm-page">
    <div class="page-narrow">
      <div class="hm-card">
        <div class="hm-card-hd">
          <div>
            <div class="hm-card-title">生成针对性一页简历</div>
            <div class="hm-sub">阶段 1 已上线密钥认证与知识库管理，本向导页将在阶段 2 接入完整 AI 识别与匹配</div>
          </div>
        </div>
        <p class="hm-sub" style="line-height: 1.7">
          当前已进入「<b>{{ authState.kbLabel }}</b>」。你可以先前往「知识库」查看、增删或使用 AI 录入你的 Markdown 简历素材。
        </p>
        <div class="row" style="margin-top: 16px">
          <button class="btn btn-primary" @click="router.push('/kb')">前往知识库管理</button>
        </div>
      </div>
    </div>
  </section>
</template>

<script setup>
import { useRouter } from 'vue-router'
import { authState } from '../stores/auth'

const router = useRouter()
</script>

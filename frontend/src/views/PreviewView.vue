<template>
  <section class="hm-page">
    <div class="page-narrow">
      <div class="hm-card">
        <div class="hm-card-title">一页 A4 简历预览</div>
        <p class="hm-sub" style="margin-top: 8px; line-height: 1.7">
          将在完成阶段 2（生成向导）后的阶段 3 接入：1:1 还原简历模板、点击板块/纸面直改、一页自动排满、二维码与 PDF 导出。
        </p>
        <div class="row" style="margin-top: 16px">
          <button class="btn btn-soft" @click="router.push('/kb')">先去整理知识库</button>
        </div>
      </div>
    </div>
  </section>
</template>

<script setup>
import { useRouter } from 'vue-router'

const router = useRouter()
</script>

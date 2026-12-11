<template>
  <section class="hm-page">
    <div class="page-narrow">
      <div v-if="authState.role !== 'owner' || forbidden" class="hm-card" style="text-align: center; padding: 48px 20px">
        <div style="font-size: 40px; margin-bottom: 10px">🔒</div>
        <div class="hm-card-title">无权限访问</div>
        <p class="hm-sub" style="margin-top: 6px">演示密钥无法查看投递记录与公司对照表。</p>
        <button class="btn btn-soft" style="margin-top: 16px" @click="router.push('/')">返回生成简历</button>
      </div>

      <div v-else class="hm-card">
        <div class="hm-card-hd">
          <div>
            <div class="hm-card-title">投递记录对照表</div>
            <div class="hm-sub">仅本人密钥可见 · 通过页脚编号反查投递公司</div>
          </div>
        </div>
        <div v-if="records.length === 0" class="hm-muted" style="text-align: center; padding: 28px">
          暂无投递记录，生成并导出简历后会自动记录编号与公司对应关系（将在后续阶段完整接入）。
        </div>
      </div>
    </div>
  </section>
</template>

<script setup>
import { onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import { apiFetch } from '../api/http'
import { authState } from '../stores/auth'

const router = useRouter()
const records = ref([])
const forbidden = ref(false)

onMounted(async () => {
  if (authState.role !== 'owner') {
    forbidden.value = true
    return
  }
  try {
    records.value = await apiFetch('/api/records')
  } catch (err) {
    if (err.status === 403) {
      forbidden.value = true
    }
  }
})
</script>

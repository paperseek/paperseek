<script setup lang="ts">
import { computed } from 'vue'
import { useData, withBase } from 'vitepress'

defineProps<{ kind: string }>()
const { lang, isDark } = useData()
const zh = computed(() => lang.value.startsWith('zh'))
const colors = ['#8ec5ff', '#2b7fff', '#155dfc', '#1447e6', '#193cb8']
</script>

<template>
  <div class="samples">
    <img v-if="kind === 'brand'" :src="withBase(isDark ? '/paperseek-lockup-dark.svg' : '/paperseek-lockup.svg')" alt="PaperSeek" height="22" />
    <template v-else-if="kind === 'charts'">
      <span v-for="(color, i) in colors" :key="color" class="chip">
        <i :style="{background: color}" />--chart-{{ i + 1 }}
      </span>
    </template>
    <div v-else-if="kind === 'type'" class="type">
      <strong>{{ zh ? '新建检索' : 'New search' }}</strong>
      <b>{{ zh ? '开源社区的协作网络' : 'Collaboration in open source communities' }}</b>
      <span>{{ zh ? '研究问题' : 'Research question' }}</span>
      <small>2025 · 18,240 · 00:32</small>
    </div>
    <template v-else-if="kind === 'radii'">
      <span v-for="r in [6, 8, 10, 14]" :key="r" class="box" :style="{ borderRadius: r + 'px' }">{{ r }}px</span>
    </template>
    <template v-else-if="kind === 'actions'">
      <span class="action ghost">{{ zh ? '恢复默认' : 'Reset to defaults' }}</span>
      <span class="action outline">{{ zh ? '上传参考附件' : 'Upload reference' }}</span>
      <span class="action primary">{{ zh ? '开始检索' : 'Start search' }}</span>
    </template>
  </div>
</template>

<style scoped>
.samples { display: flex; flex-wrap: wrap; align-items: center; gap: 12px; padding: 20px; margin: 18px 0;
  border-radius: 10px; background: var(--vp-c-bg); border: 1px solid var(--vp-c-divider);
  font: 400 14px/20px var(--vp-font-family-base); color: #000; }
.dark .samples { color: #fafafa; }
.samples img { height: 22px; }
.chip { flex: 1; font: 12px/16px var(--vp-font-family-mono); white-space: nowrap; }
.chip i { display: block; height: 36px; border-radius: 6px; margin-bottom: 6px; }
.type { display: grid; gap: 8px; }
.type strong { font-size: 20px; line-height: 28px; }
.type b { font-size: 16px; line-height: 22px; }
.type small { font-size: 12px; line-height: 16px; font-variant-numeric: tabular-nums; }
.box, .action { padding: 0 16px; line-height: 36px; font-weight: 500; border-radius: 8px; }
.box, .outline { border: 1px solid var(--vp-c-divider); line-height: 34px; }
.box { background: var(--vp-c-bg-soft); line-height: 52px; }
.primary { background: #000; color: #fafafa; }
.dark .primary { background: #fafafa; color: #171717; }
</style>

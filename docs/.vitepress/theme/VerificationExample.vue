<script setup lang="ts">
import { computed, ref } from 'vue'
import { useData } from 'vitepress'

const { lang } = useData()
const zh = computed(() => lang.value.startsWith('zh'))
const active = ref(-1)
const groups = computed(() => zh.value ? ['已核实', '需人工核对', '无法匹配'] : ['Verified', 'Needs review', 'No match'])
const examples = computed(() => zh.value
  ? ['正式卷期和页码一致', '作者缩写已确认', '只有起始页', '同一 DOI 的卷期记录冲突', '只找到二次引证', '引文切分待确认', '已查来源均无同篇记录']
  : ['Issue and pages agree', 'Author initials confirmed', 'Only the first page is known', 'Conflicting issues for one DOI', 'Secondary citation only', 'Check the parsed citation', 'No matching work in the sources checked'])
const states = [0, 0, 1, 1, 1, 1, 2]
const counts = groups.value.map((_, group) => states.filter(state => state === group).length)
</script>

<template>
  <section class="sample" :aria-label="zh ? '核验筛选示例' : 'Verification filter example'">
    <div class="head">
      <strong>{{ zh ? '已核验' : 'Checked' }} 7 / 7</strong>
      <span aria-live="polite">{{ zh ? '显示' : 'Showing' }} {{ counts[active] ?? 7 }} / 7</span>
    </div>
    <div class="bar" aria-hidden="true"><i v-for="(n, i) in counts" :key="i" :class="'tone-' + i" :style="{ flex: n }" /></div>
    <div class="keys">
      <button v-for="(label, i) in groups" :key="i" type="button" :aria-pressed="active === i" @click="active = active === i ? -1 : i">
        <i :class="'tone-' + i" />{{ label }} {{ counts[i] }}
      </button>
    </div>
    <div v-for="(title, i) in examples" v-show="active < 0 || states[i] === active" :key="i" class="example-row">
      <span>#{{ i + 1 }}</span>{{ title }}
    </div>
  </section>
</template>

<style scoped>
.sample { margin: 20px 0; padding: 18px; border: 1px solid var(--vp-c-divider); border-radius: 14px; font: inherit; font-size: 14px; line-height: 1.5; font-variant-numeric: tabular-nums; }
.head, .bar, .keys, .keys button, .example-row { display: flex; align-items: center; }
.head { justify-content: space-between; }
.head span, .example-row span { color: var(--vp-c-text-2); font-size: 13px; }
.bar { overflow: hidden; margin: 12px 0; border-radius: 999px; }
i { width: 8px; height: 8px; }
.tone-0 { background: #16a34a; }
.tone-1 { background: #eab308; }
.tone-2 { background: #dc2626; }
.keys { flex-wrap: wrap; gap: 6px; margin-bottom: 12px; }
.keys button { gap: 6px; border: 1px solid var(--vp-c-divider); border-radius: 999px; padding: 4px 10px; font-size: 13px; color: inherit; }
.keys i { border-radius: 50%; }
.keys button[aria-pressed=true], .keys button:hover { background: var(--vp-c-bg-soft); border-color: var(--vp-c-text-2); }
.keys button:focus-visible { outline: 2px solid var(--vp-c-brand-1); outline-offset: 2px; }
.example-row { gap: 12px; padding-block: 8px; border-top: 1px solid var(--vp-c-divider); }
</style>
